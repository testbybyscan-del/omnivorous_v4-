# @Bybyscan 2025
# squeezer.py
import re
import os


def clean_think_tags(content: str) -> str:
    """Удаляет содержимое между тегами <think> и </think>"""
    return re.sub(r'<think>.*?</think>', '', content, flags=re.DOTALL).strip()


def process_thoughts() -> None:
    """Основная функция обработки файла"""
    input_path = r'D:\audio\convert\tasks.txt'
    output_path = input_path  # Сохраняем в тот же файл

    try:
        # Проверка существования файла
        if not os.path.exists(input_path):
            raise FileNotFoundError(f"Файл не найден: {input_path}")

        # Чтение и обработка содержимого
        with open(input_path, 'r', encoding='utf-8') as f:
            original_content = f.read()

        new_content = clean_think_tags(original_content)

        # Сохранение результата
        with open(output_path, 'w', encoding='utf-8') as f:
            f.write(new_content)

        print(f"✓ Обработка завершена. Результат сохранён в: {output_path}")

    except Exception as e:
        print(f"✗ Ошибка обработки: {str(e)}")
        exit(1)


if __name__ == "__main__":
    process_thoughts()