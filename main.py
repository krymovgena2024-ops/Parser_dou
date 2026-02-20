import subprocess
import os
import time

def clean_old_logs(days):
    # Удаляет файлы .log старше указанного количества дней
    now = time.time()
    seconds = days * 24 * 60 * 60

    # Проверяем файлы в текущей директории
    for file in os.listdir("."):
        if file.endswith(".log"):
            file_path = os.path.join(".", file)
            # Если файл старше заданного срока
            if now - os.path.getmtime(file_path) > seconds:
                try:
                    os.remove(file_path)
                    print(f"Удален старый лог: {file}")
                except Exception as e:
                    print(f"Не удалось удалить {file}: {e}")


# Сначала чистим логи
clean_old_logs(7)

# Затем запускаем цепочку парсинга
scripts = [
    "crawler.py",
    "multi_parser.py",
    "save_db.py"
]

for script in scripts:
    print(f"Запуск скрипта: {script}")
    try:
        subprocess.run(["python", script], check=True)
        print(f"Выполнение {script} завершено!")
    except subprocess.CalledProcessError as e:
        print(f"Ошибка в скрипте {script}. Дальнейшее выполнение прервано.")
        break # Останавливаем всё, если один скрипт упал