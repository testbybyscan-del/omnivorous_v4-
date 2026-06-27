# @Bybyscan 2025
# omnivorous_v7  11.03.2025
# Декоратор для конвертации входного файла в WAV, если он не в формате WAV.
# Поддерживает форматы: mp4, webm, mp3, m4a, aac, ogg, flac, amr, 3gp.
# Полный цикл обработки аудио -> текст -> анализ
#
import os
import re
import subprocess
import wave
import json
import logging
import requests
import functools
from pathlib import Path
from vosk import Model, KaldiRecognizer

# Конфигурация системы
INPUT_FILE = r"D:\audio\audio.wav"
OUTPUT_DIR = r"D:\audio\convert"
MODEL_PATH = r"D:\INSTALL FILES\vosk-model-ru-0.42"
OUTPUT_TXT = Path(OUTPUT_DIR) / "000.txt"
LOG_FILE = Path(OUTPUT_DIR) / "processing.log"
TEMP_DIR = Path(OUTPUT_DIR) / "temp"
CHUNK_SIZE = 50 * 1024 * 1024  # 50MB
AI_API_URL = "http://localhost:11434/api/generate"


def convert_to_wav_decorator(func):
    """
    Декоратор для конвертации входного файла в WAV, если он не в формате WAV.
    Поддерживает форматы: mp4, webm, mp3, m4a, aac, ogg, flac, amr, 3gp.
    """
    @functools.wraps(func)
    def wrapper(self, *args, **kwargs):
        input_file = INPUT_FILE
        input_path = Path(input_file)

        # Список поддерживаемых форматов
        supported_formats = [".mp4", ".webm", ".mp3", ".m4a", ".aac", ".ogg", ".flac", ".amr", ".3gp"]

        if input_path.suffix.lower() in supported_formats:
            self.logger.info(f"Конвертация файла {input_file} в WAV...")
            output_wav = Path(TEMP_DIR) / "converted_audio.wav"
            cmd = [
                "ffmpeg",
                "-i", str(input_path),
                "-vn",  # Отключение видео
                "-acodec", "pcm_s16le",  # Кодек для WAV
                "-ar", "16000",  # Частота дискретизации
                "-ac", "1",  # Моно-аудио
                str(output_wav)
            ]
            try:
                subprocess.run(cmd, check=True, capture_output=True)
                self.logger.info(f"Файл успешно конвертирован: {output_wav}")
                global INPUT_FILE
                INPUT_FILE = str(output_wav)  # Обновляем INPUT_FILE на конвертированный файл
            except subprocess.CalledProcessError as e:
                error_msg = f"Ошибка конвертации: {e.stderr.decode()}"
                self.logger.error(error_msg)
                raise RuntimeError(error_msg) from e

        # Вызов оригинального метода
        return func(self, *args, **kwargs)
    return wrapper


class AudioProcessor:
    def __init__(self):
        self._init_directories()
        self.logger = self._setup_logger()
        self.model = self._load_model()

    def _init_directories(self):
        """Инициализация рабочих директорий"""
        Path(OUTPUT_DIR).mkdir(parents=True, exist_ok=True)
        Path(TEMP_DIR).mkdir(parents=True, exist_ok=True)

    def _setup_logger(self) -> logging.Logger:
        """Настройка системы логирования"""
        logger = logging.getLogger("AudioProcessor")
        logger.setLevel(logging.INFO)

        handler = logging.FileHandler(LOG_FILE)
        formatter = logging.Formatter('%(asctime)s - %(levelname)s - %(message)s')
        handler.setFormatter(formatter)

        logger.addHandler(handler)
        return logger

    def _load_model(self) -> Model:
        """Загрузка модели распознавания речи"""
        if not Path(MODEL_PATH).exists():
            error_msg = f"Модель не найдена: {MODEL_PATH}"
            self.logger.error(error_msg)
            raise FileNotFoundError(error_msg)
        return Model(MODEL_PATH)

    @convert_to_wav_decorator
    def full_processing(self) -> Path:
        """Полный цикл обработки аудио"""
        try:
            # Проверка входного файла
            if not Path(INPUT_FILE).exists():
                raise FileNotFoundError(f"Входной файл отсутствует: {INPUT_FILE}")

            # Обработка аудио
            text = self._process_audio(INPUT_FILE)

            # Генерация структурированных данных
            structured_data = self._generate_structured_data(text)

            # Сохранение результатов
            self._save_results(structured_data)

            return OUTPUT_TXT

        except Exception as e:
            self.logger.error(f"Ошибка обработки: {str(e)}", exc_info=True)
            raise

    def _process_audio(self, wav_path: str) -> str:
        """Обработка аудиофайла через Vosk"""
        chunks = self._split_if_needed(wav_path)
        results = []

        for chunk in chunks:
            self.logger.info(f"Обработка части: {chunk}")
            results.append(self._transcribe_chunk(chunk))

        raw_text = " ".join(filter(None, results))

        # Сохранение сырого текста
        raw_path = Path(OUTPUT_DIR) / "raw.txt"
        with open(raw_path, "w", encoding="utf-8") as f:
            f.write(raw_text)
        self.logger.info(f"Сырой текст сохранен в: {raw_path}")

        return raw_text

    def _split_if_needed(self, file_path: str) -> list:
        """Разделение файла при превышении размера"""
        if Path(file_path).stat().st_size > CHUNK_SIZE:
            return self._split_audio(file_path)
        return [file_path]

    def _split_audio(self, file_path: str) -> list:
        """Разделение аудио на части"""
        cmd = [
            "ffmpeg",
            "-i", file_path,
            "-f", "segment",
            "-segment_time", "300",
            "-c", "copy",
            Path(TEMP_DIR) / "chunk_%03d.wav"
        ]

        try:
            subprocess.run(cmd, check=True, capture_output=True)
            return sorted(Path(TEMP_DIR).glob("chunk_*.wav"))
        except subprocess.CalledProcessError as e:
            error_msg = f"Ошибка разделения: {e.stderr.decode()}"
            self.logger.error(error_msg)
            raise RuntimeError(error_msg) from e

    def _transcribe_chunk(self, wav_path: Path) -> str:
        """Транскрибация части аудио"""
        recognizer = KaldiRecognizer(self.model, 16000)
        recognizer.SetWords(True)

        with wave.open(str(wav_path), "rb") as wf:
            if wf.getframerate() != 16000:
                raise ValueError("Неверная частота дискретизации")

            results = []
            while True:
                data = wf.readframes(4000)
                if not data:
                    break
                if recognizer.AcceptWaveform(data):
                    result = json.loads(recognizer.Result())
                    results.append(result.get("text", ""))

            final = json.loads(recognizer.FinalResult())
            results.append(final.get("text", ""))

        return " ".join(filter(None, results))

    def _generate_structured_data(self, text: str) -> dict:
        """Генерация структурированных данных через AI"""
        prompts = {
            "transcribed": f"Ответь только на русском языке. Создай осмысленный текст. Формат: текст со знаками препинания и абзацами. Абзацы с заглавной буквы. Каждый пункт с заглавной буквы. Текст: {text[:5000]}",
            "theses": f"Ответь только на русском языке. Создай основные тезисы на основе текста. Формат: маркированный список. Абзацы с заглавной буквы. Каждый пункт с заглавной буквы. Текст: {text[:5000]}",
            "tasks": f"Ответь только на русском языке. Создай список поручений на основе текста. Формат: нумерованный список. Абзацы с заглавной буквы. Каждый пункт с заглавной буквы. Текст: {text[:5000]}"
        }

        results = {}
        for key, prompt in prompts.items():
            try:
                response = requests.post(
                    AI_API_URL,
                    json={
                        "model": "deepseek-r1:14b",
                        "prompt": prompt,
                        "stream": False,
                        "options": {"temperature": 0.7}
                    },
                    timeout=1000
                )
                response.raise_for_status()
                results[key] = response.json()["response"]
            except Exception as e:
                self.logger.error(f"Ошибка генерации {key}: {str(e)}")
                results[key] = ""

        return results

    def _save_results(self, data: dict) -> None:
        """Сохранение всех результатов"""
        # Добавление сырого текста в данные
        data.setdefault("raw", "")

        with open(OUTPUT_TXT, "w", encoding="utf-8") as f:
            f.write("\n\n".join([
                "=== Транскрибация аудио ===",
                data.get("transcribed", ""),
                "\n=== Tезисы ===",
                data.get("theses", ""),
                "\n=== Задачи ===",
                data.get("tasks", "")
            ]))

        # Дополнительные файлы
        for key in ["transcribed", "theses", "tasks"]:
            with open(Path(OUTPUT_DIR) / f"{key}.txt", "w", encoding="utf-8") as f:
                f.write(data.get(key, ""))

        # Очистка от тегов <think>
        self._clean_text_files()

    def _clean_text_files(self):
        """Очистка финальных файлов от тегов <think>"""
        for filename in ["transcribed.txt", "theses.txt", "tasks.txt"]:
            file_path = Path(OUTPUT_DIR) / filename
            try:
                if file_path.exists():
                    with open(file_path, 'r+', encoding='utf-8') as f:
                        content = f.read()
                        cleaned = self._remove_think_tags(content)
                        f.seek(0)
                        f.write(cleaned)
                        f.truncate()
                    self.logger.info(f"Файл очищен: {file_path}")
            except Exception as e:
                self.logger.error(f"Ошибка очистки файла {filename}: {str(e)}")
                raise

    @staticmethod
    def _remove_think_tags(text: str) -> str:
        """Удаляет теги <think> и их содержимое"""
        return re.sub(r'<think>.*?</think>', '', text, flags=re.DOTALL).strip()

    def cleanup(self):
        """Очистка временных данных"""
        for f in Path(TEMP_DIR).glob("*"):
            f.unlink()
        Path(TEMP_DIR).rmdir()
        self.logger.info("Временные файлы очищены")


if __name__ == "__main__":
    try:
        processor = AudioProcessor()
        result_file = processor.full_processing()

        print(f"\nРезультаты сохранены в: {result_file}")
        print("=" * 50)
        with open(result_file, "r", encoding="utf-8") as f:
            print(f.read())

        processor.cleanup()

    except Exception as e:
        print(f"\nКритическая ошибка: {str(e)}")
        exit(1)