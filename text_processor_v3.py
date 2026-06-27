# @bybyscan 2025
# Обработка текстового файла `D:\audio\convert\` полученного `omnivorous v1.py`

# text_processor.py
# pip install requests python-dotenv
import json
import requests
from pathlib import Path
from typing import Dict


class TextAnalyzer:
    def __init__(self):
        self.api_url = "http://localhost:11434/api/generate"
        self.source_file = Path(r"D:\audio\convert\000.txt")
        self.MAX_CONTEXT_LENGTH = 5000

#       self.prompts = {
#           "theses": "Создай основные тезисы на основе следующего текста. Ответ выдай в формате маркированного списка только на русском языке. Текст: {text}",
#           "tasks": "Создай список поручений на основе следующего текста. Ответ выдай в формате нумерованного списка только на русском языке. Текст: {text}"
#       }

        self.prompts = {
            "theses": """ Создай основные тезисы на основе следующего текста.
                            Ответ выдай в виде маркированного списка только на русском языке.
                            Для имен личных и топонимов иностранного происхождения применяй транслитерацию.
                            Текст: {text}""",
            "tasks": """ Создай список поручений на основе следующего текста.
                          Ответ выдай в виде нумерованного списка только на русском языке.
                          Для имен личных и топонимов иностранного происхождения применяй транслитерацию.
                          Текст: {text}"""
        }
        self._validate_paths()
        self._validate_prompts()

    def _validate_paths(self):
        """Проверка существования исходного файла"""
        if not self.source_file.exists():
            raise FileNotFoundError(f"Файл не найден: {self.source_file}")

    def _validate_prompts(self):
        """Проверка корректности промптов"""
        required_keys = {"theses", "tasks"}
        if not all(key in self.prompts for key in required_keys):
            missing = required_keys - self.prompts.keys()
            raise ValueError(f"Отсутствуют обязательные промпты: {missing}")

    def _read_source_text(self) -> str:
        """Чтение исходного текстового файла"""
        with open(self.source_file, 'r', encoding='utf-8') as f:
            return f.read().strip()

    def _query_ai(self, prompt: str) -> str:
        """Запрос к локальной AI модели"""
        payload = {
            "model": "deepseek-r1:14b",
            "prompt": prompt,
            "stream": False,
            "options": {
                "temperature": 0.7,
                "max_tokens": 2000
            }
        }

        try:
            response = requests.post(
                self.api_url,
                json=payload,
                timeout=1000
            )
            response.raise_for_status()
            return response.json().get("response", "")
        except requests.exceptions.RequestException as e:
            raise RuntimeError(f"Ошибка HTTP запроса: {str(e)}")
        except json.JSONDecodeError:
            raise RuntimeError("Ошибка декодирования JSON ответа")

    def generate_result(self, prompt_type: str) -> str:
        """Универсальный метод генерации"""
        if prompt_type not in self.prompts:
            raise ValueError(f"Неизвестный тип промпта: {prompt_type}")

        text = self._read_source_text()[:self.MAX_CONTEXT_LENGTH]
        prompt = self.prompts[prompt_type].format(text=text)

        try:
            return self._query_ai(prompt)
        except Exception as e:
            raise RuntimeError(f"Ошибка генерации {prompt_type}: {str(e)}")

    def save_results(self, results: Dict[str, str], output_dir: Path) -> None:
        """Сохранение результатов в файлы"""
        output_dir.mkdir(parents=True, exist_ok=True)

        for key, text in results.items():
            file_path = output_dir / f"{key}.txt"
            with open(file_path, 'w', encoding='utf-8') as f:
                f.write(text)
            print(f"Результаты сохранены в: {file_path}")


if __name__ == "__main__":
    try:
        processor = TextAnalyzer()

        # Генерация результатов
        results = {
            "основные_тезисы": processor.generate_result("summary"),
            "список_поручений": processor.generate_result("tasks")
        }

        # Сохранение результатов
        output_dir = processor.source_file.parent
        processor.save_results(results, output_dir)

        print("\nРезультаты генерации:")
        for key, value in results.items():
            print(f"\n{key.upper()}:\n{'-' * 40}\n{value}\n")

    except Exception as e:
        print(f"\nКритическая ошибка: {str(e)}")
        exit(1)