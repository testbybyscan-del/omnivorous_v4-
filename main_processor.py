# @Bybyscan 2025
# main_processor.py
# omnivorous
#
#
import subprocess
import sys
from pathlib import Path


def run_script(script_path: str) -> bool:
    """Запускает Python-скрипт и возвращает статус выполнения"""
    try:
        result = subprocess.run(
            [sys.executable, script_path],
            check=True,
            stdout=sys.stdout,
            stderr=sys.stderr,
            text=True
        )
        return result.returncode == 0
    except subprocess.CalledProcessError as e:
        print(f"Ошибка выполнения {script_path}: {str(e)}")
        return False
    except Exception as e:
        print(f"Неожиданная ошибка: {str(e)}")
        return False


def main():
    # Пути к скриптам
    scripts = [
        "omnivorous_v4.py",
        "text_processor_v3.py",
        "squeezer.py"
    ]

    # Проверка существования файлов
    for script in scripts:
        if not Path(script).exists():
            print(f"Файл {script} не найден!")
            return

    # Последовательный запуск скриптов
    for script in scripts:
        print(f"\n{'=' * 40}")
        print(f"Запуск {script}...")
        print(f"{'=' * 40}\n")

        if not run_script(script):
            print(f"\n{'!' * 40}")
            print(f"Скрипт {script} завершился с ошибкой! Прерывание выполнения.")
            print(f"{'!' * 40}")
            return

    print("\nВсе задачи успешно выполнены!")


if __name__ == "__main__":
    main()