import cv2
from cv2 import dnn_superres
import numpy as np
from flask import Flask
from flask import request
from flask.views import MethodView
from flask import jsonify
from celery import Celery
from celery.result import AsyncResult
from flask import send_file
import io


app_name = 'upscale'

app = Flask(app_name)

celery = Celery(
    app_name,
    backend='redis://redis:6379/3',
    broker='redis://redis:6379/4'
)

celery.conf.update(app.config)

class ContextTask(celery.Task):
    def __call__(self, *args, **kwargs):
        with app.app_context():
            return self.run(*args, **kwargs)

celery.Task = ContextTask

_scaler = None

def get_scaler(model_path='EDSR_x2.pb'):
    global _scaler
    if _scaler is None:
        _scaler = dnn_superres.DnnSuperResImpl_create()
        _scaler.readModel(model_path)
        _scaler.setModel("edsr", 2)
    return _scaler


@celery.task()
def upscale(input_bytes: bytes) -> bytes:
    scaler = get_scaler()
    image = cv2.imdecode(np.frombuffer(input_bytes, np.uint8), cv2.IMREAD_COLOR)
    result = scaler.upsample(image)
    _, output_bytes = cv2.imencode('.png', result)
    return output_bytes.tobytes()


class Upscaling(MethodView):

    def get(self, task_id):
        task = AsyncResult(task_id, app=celery)
        return jsonify({'status': task.status,
                        'result': task.id})


    def post(self):
        image = request.files.get('image')
        input_bytes = image.read()
        task = upscale.delay(input_bytes)
        return jsonify({'task_id': task.id})


class Download(MethodView):
    def get(self, task_id):
        task = AsyncResult(task_id, app=celery)

        if task.status != 'SUCCESS':
            return jsonify({'error': 'Task not completed or not found'}), 404

        image_bytes = io.BytesIO(task.result)

        return send_file(
            image_bytes,
            as_attachment=True,
            download_name=f'upscaled_{task_id}.png',
            mimetype='image/png'
        )


download_view = Download.as_view("download")
upscaling_view = Upscaling.as_view('upscaling')

app.add_url_rule('/tasks/<string:task_id>', view_func=upscaling_view, methods=['GET'])
app.add_url_rule('/upscale/', view_func=upscaling_view, methods=['POST'])
app.add_url_rule('/processed/<string:task_id>', view_func=download_view, methods=['GET'])

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000)