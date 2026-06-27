# @Bybyscan 2025
# omnivorous_bot
# v.4
# Добавлена выгрузка RAW = D:\audio\convert\000.txt
import os
import logging
from pathlib import Path
from telegram import Update
from telegram.ext import Application, MessageHandler, filters
import subprocess

# Конфигурация
TOKEN = "7696951192:AAGNlKi2P3jqxj2ZFZvSnIZComf2P67p1IU"
AUDIO_DIR = Path("D:/audio")
FIXED_AUDIO_PATH = AUDIO_DIR / "audio.wav"
SCRIPT_PATH = "main_processor.py"
RESULT_FILES = [
    Path("D:/audio/convert/tasks.txt"),
    Path("D:/audio/convert/theses.txt"),
    Path("D:/audio/convert/raw.txt")
]

# Настройка логирования
logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    level=logging.INFO
)
logger = logging.getLogger(__name__)


async def handle_audio(update: Update, context):
    """Обработка входящих аудиофайлов"""
    try:
        AUDIO_DIR.mkdir(parents=True, exist_ok=True)
        file = await get_file(update)

        if not file:
            await update.message.reply_text("❌ Не могу обработать этот тип файла")
            return

        temp_path = await download_file(file)
        convert_to_wav(temp_path, FIXED_AUDIO_PATH)

        await update.message.reply_text("✅ Файл успешно получен! Начинаю обработку...")

        if run_processing_script():
            # Отправка всех результатов
            await send_processing_results(update)
        else:
            await update.message.reply_text("❌ Ошибка во время обработки файла")

    except Exception as e:
        logger.error(f"Ошибка: {str(e)}", exc_info=True)
        await update.message.reply_text("⚠️ Произошла внутренняя ошибка")


async def send_processing_results(update: Update):
    """Отправка всех результатов обработки в чат"""
    try:
        for result_file in RESULT_FILES:
            if not result_file.exists():
                await update.message.reply_text(f"❌ Файл {result_file.name} не найден")
                continue

            with open(result_file, 'r', encoding='utf-8') as f:
                content = f.read().strip()

            if not content:
                await update.message.reply_text(f"⚠️ Файл {result_file.name} пуст")
                continue

            # Отправка в зависимости от размера
            if len(content) > 4000:
                await update.message.reply_document(
                    document=open(result_file, 'rb'),
                    caption=f"📄 {result_file.name}"
                )
            else:
                header = f"📝 {result_file.name.split('.')[0].upper()}:\n\n"
                await update.message.reply_text(header + content)

            logger.info(f"Отправлен файл: {result_file.name}")

    except Exception as e:
        await update.message.reply_text("⚠️ Ошибка при отправке результатов")
        logger.error(f"Ошибка отправки результатов: {str(e)}")


def convert_to_wav(input_path: Path, output_path: Path):
    """Конвертация в WAV с обработкой ошибок"""
    try:
        subprocess.run([
            "ffmpeg", "-i", str(input_path),
            "-ar", "16000", "-ac", "1",
            "-acodec", "pcm_s16le", "-y", str(output_path)
        ], check=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)

    except subprocess.CalledProcessError as e:
        logger.error(f"Ошибка конвертации: {e.output.decode()}")
        raise
    finally:
        if input_path.exists():
            input_path.unlink()


async def get_file(update: Update):
    """Получение файла из сообщения"""
    return (update.message.voice or
            update.message.audio or
            update.message.document)


async def download_file(file) -> Path:
    """Скачивание файла на диск"""
    file_obj = await file.get_file()
    temp_path = AUDIO_DIR / f"temp_{file.file_id}"
    await file_obj.download_to_drive(temp_path)
    return temp_path


def run_processing_script() -> bool:
    """Запуск основного скрипта обработки"""
    try:
        result = subprocess.run(
            ["python", SCRIPT_PATH],
            check=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            timeout=10000
        )
        logger.debug(f"Вывод скрипта: {result.stdout}")
        return True
    except subprocess.CalledProcessError as e:
        logger.error(f"Ошибка скрипта: {e.output}")
        return False
    except Exception as e:
        logger.error(f"Ошибка запуска: {str(e)}")
        return False


def main():
    app = Application.builder().token(TOKEN).build()
    app.add_handler(MessageHandler(
        filters.VOICE | filters.AUDIO | filters.Document.AUDIO,
        handle_audio
    ))
    app.run_polling()
    logger.info("Бот запущен")


if __name__ == "__main__":
    main()