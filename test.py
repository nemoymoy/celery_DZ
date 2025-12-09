import os
import subprocess
import requests
import time


def test():
    BASE_URL = 'http://localhost:5000'
    TEST_IMAGE = 'files/lama_300px.png'

    print("🚀 Запуск теста API...\n")

    try:
        print("1. 📤 POST /upscale/ - Загружаем изображение...")
        response = requests.post(
            f'{BASE_URL}/upscale/',
            files={'image': open(TEST_IMAGE, 'rb')}
        )

        print(f"   Status: {response.status_code}")
        print(f"   Response: {response.json()}")

        task_id = response.json()['task_id']
        print(f"   ✅ Task ID: {task_id}\n")


        print("2. 🔄 Ожидаем завершения задачи...")
        for i in range(30):
            status_response = requests.get(f'{BASE_URL}/tasks/{task_id}')
            status_data = status_response.json()

            print(f"   {i + 1}. Статус: {status_data['status']}")


            if status_data['status'] == 'SUCCESS':
                print("   ✅ Задача завершена!")
                break
            elif status_data['status'] == 'FAILURE':
                print(f"   ❌ Задача завершилась ошибкой: {status_data}")
                return

            time.sleep(2)
        else:
            print("   ⏰ Задача не завершилась за отведенное время")
            return


        print("\n3. 📥 GET /processed/{task_id} - Скачиваем файл...")
        download_response = requests.get(f'{BASE_URL}/processed/{task_id}')
        print(f"   Status: {download_response.status_code}")
        print(f"   Content-Type: {download_response.headers.get('content-type')}")
        print(f"   Content-Length: {len(download_response.content)} bytes")

        upscale_file = 'lame_600px.png'
        with open(f'files/{upscale_file}', 'wb') as f:
            f.write(download_response.content)
        print(f"   ✅ Файл сохранен как '{upscale_file}'")

        if os.name == 'nt':
            os.startfile(upscale_file)
        elif os.name == 'posix':
            subprocess.run(['open', upscale_file])

        print("\n🎉 Все три запроса выполнены успешно!")

    except Exception as e:
        print(f"❌ Ошибка: {e}")


if __name__ == "__main__":
    test()