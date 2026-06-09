import asyncio
import logging
from datetime import datetime, timedelta

from aiogram import Bot, Dispatcher, types
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup

from config import BOT_TOKEN, CHANNEL_ID
from scheduler_file import scheduler

# Налаштування логування, щоб бачити помилки та статус у консолі PyCharm
logging.basicConfig(level=logging.INFO)

# Ініціалізація бота та диспетчера
bot = Bot(token=BOT_TOKEN)
dp = Dispatcher()


# Визначення станів для FSM , щоб бот крок за кроком збирав дані
class NoteStates(StatesGroup):
    waiting_for_text = State()
    waiting_for_delay = State()


# Функція, яку викликатиме планувальник (APScheduler) для відправки повідомлення
async def send_scheduled_note(chat_id: int, text: str):
    try:
        # 1. Надсилаємо в канал
        await bot.send_message(chat_id=CHANNEL_ID, text=f"📢 **Нотатка в каналі:**\n\n{text}", parse_mode="Markdown")
        # 2. Сповіщаємо користувача, що все пройшло успішно
        await bot.send_message(chat_id=chat_id, text="✅ Вашу нотатку успішно надіслано в канал за розкладом!")
    except Exception as e:
        logging.error(f"Помилка відправки: {e}")
        await bot.send_message(chat_id=chat_id, text="❌ Не вдалося надіслати нотатку в канал. Перевірте права бота.")


# Хендлер на команду /start
@dp.message(Command("start"))
async def cmd_start(message: types.Message):
    await message.answer(
        "Привіт! Я бот для створення нотаток.\n"
        "Напиши /create_note, щоб створити нотатку та запланувати її відправку в канал."
    )


# Початок процесу створення нотатки
@dp.message(Command("create_note"))
async def cmd_create_note(message: types.Message, state: FSMContext):
    await message.answer("Введіть текст нотатки, яку ви хочете надіслати в канал:")
    # Переводимо користувача у стан очікування тексту
    await state.set_state(NoteStates.waiting_for_text)


# Текст нотатки
@dp.message(NoteStates.waiting_for_text)
async def process_note_text(message: types.Message, state: FSMContext):
    # Зберігаємо текст нотатки у тимчасове сховище FSM
    await state.update_data(note_text=message.text)

    await message.answer(
        "Через скільки секунд надіслати цю нотатку в канал?\n"
        "(Введіть ціле число, наприклад: 10)"
    )
    # Переводимо у стан очікування часу
    await state.set_state(NoteStates.waiting_for_delay)


# Ловимо час та реєструємо відкладене завдання
@dp.message(NoteStates.waiting_for_delay)
async def process_note_delay(message: types.Message, state: FSMContext):
    # Перевіряємо, чи ввів користувач число
    if not message.text.isdigit():
        await message.answer("Будь ласка, введіть коректне число секунд (наприклад, 15):")
        return

    seconds = int(message.text)

    # Отримуємо збережений раніше текст нотатки
    user_data = await state.get_data()
    note_text = user_data.get("note_text")

    # Вираховуємо точний час запуску завдання (поточний час + N секунд)
    run_time = datetime.now() + timedelta(seconds=seconds)

    # Додаємо завдання в APScheduler
    scheduler.add_job(
        send_scheduled_note,
        trigger="date",
        run_date=run_time,
        kwargs={"chat_id": message.chat.id, "text": note_text}
    )

    await message.answer(
        f"⏳ Нотатку збережено! Вона буде опублікована в каналі через {seconds} сек. ({run_time.strftime('%H:%M:%S')})")

    # Скидаємо стан (очищуємо FSM)
    await state.clear()


# Головна функція запуску
async def main():
    # Запускаємо планувальник
    scheduler.start()

    # Запускаємо бота в режимі очікування повідомлень
    print("Бот запущений і готовий до роботи...")
    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())