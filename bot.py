import logging
from aiogram import Bot, Dispatcher, types
from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton
from aiogram.utils import executor
from aiogram.contrib.fsm_storage.memory import MemoryStorage
from aiogram.dispatcher import FSMContext
from aiogram.dispatcher.filters.state import State, StatesGroup
import gspread
from oauth2client.service_account import ServiceAccountCredentials
from datetime import datetime

API_TOKEN = '7046601732:AAH3C_HzRjD0fk0O0cU_GQbRppUkE0Lpmoo'

logging.basicConfig(level=logging.INFO)

bot = Bot(token=API_TOKEN)
dp = Dispatcher(bot, storage=MemoryStorage())

# Google Sheets
scope = [
    "https://spreadsheets.google.com/feeds",
    "https://www.googleapis.com/auth/drive"
]
creds = ServiceAccountCredentials.from_json_keyfile_name("credentials.json", scope)
client = gspread.authorize(creds)
sheet = client.open_by_key("1m3uDBXC4g-j6r0cWkIVjKs4RnofC8JLvwS1WXbgAZHE").worksheet("Data")

# ---------- FSM ----------
class Form(StatesGroup):
    object = State()
    date = State()
    marka = State()
    konstruk = State()
    volume = State()
    custom_input = State()

# ---------- Главное меню ----------
@dp.message_handler(commands=['start'])
async def start(message: types.Message):
    kb = InlineKeyboardMarkup(row_width=1)
    kb.add(InlineKeyboardButton("📝 Внести данные", callback_data="input"))
    await message.answer("Выберите действие:", reply_markup=kb)

@dp.callback_query_handler(lambda c: c.data == "input")
async def input_data(call: types.CallbackQuery):
    kb = InlineKeyboardMarkup(row_width=2)
    objects = ["1-й Донской", "1-й Химкинский", "1-й Шереметьевский", "Другое"]
    for obj in objects:
        kb.insert(InlineKeyboardButton(obj, callback_data=f"obj_{obj}"))
    await Form.object.set()
    await call.message.answer("Выберите объект:", reply_markup=kb)
    await call.answer()

@dp.callback_query_handler(lambda c: c.data.startswith("obj_"), state=Form.object)
async def set_object(call: types.CallbackQuery, state: FSMContext):
    obj = call.data.replace("obj_", "")
    if obj == "Другое":
        await Form.custom_input.set()
        await state.update_data(field="object")
        await call.message.answer("Введите объект вручную:")
    else:
        await state.update_data(object=obj)
        await Form.date.set()
        await call.message.answer("Введите дату (дд.мм.гггг):")
    await call.answer()

@dp.message_handler(state=Form.custom_input)
async def custom_input(message: types.Message, state: FSMContext):
    data = await state.get_data()
    field = data["field"]
    await state.update_data(**{field: message.text})
    
    if field == "object":
        await Form.date.set()
        await message.answer("Введите дату (дд.мм.гггг):")
    elif field == "marka":
        await Form.volume.set()
        await message.answer("Введите объем:")
    elif field == "konstruk":
        await Form.volume.set()
        await message.answer("Введите объем:")

@dp.message_handler(state=Form.date)
async def set_date(message: types.Message, state: FSMContext):
    await state.update_data(date=message.text)
    await Form.marka.set()
    await message.answer("Введите марку (В25, В30, В35, Молоко):")

@dp.message_handler(state=Form.marka)
async def set_mark(message: types.Message, state: FSMContext):
    await state.update_data(marka=message.text)
    await Form.konstruk.set()
    await message.answer("Введите конструкцию (ВК, ПП, ЛЛУ, МПЛ):")

@dp.message_handler(state=Form.konstruk)
async def set_konstruk(message: types.Message, state: FSMContext):
    await state.update_data(konstruk=message.text)
    await Form.volume.set()
    await message.answer("Введите объем:")

@dp.message_handler(state=Form.volume)
async def set_volume(message: types.Message, state: FSMContext):
    volume = message.text.strip()
    try:
        volume = volume.replace(",", ".")
        float(volume)
    except ValueError:
        await message.answer("❌ Ошибка! Введите число:")
        return
    
    await state.update_data(volume=volume)
    data = await state.get_data()
    
    try:
        row = [
            data.get("object", ""),
            data.get("date", ""),
            data.get("marka", ""),
            data.get("konstruk", ""),
            data.get("volume", ""),
            datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        ]
        sheet.append_row(row)
        await message.answer("✅ Данные сохранены!")
    except Exception as e:
        await message.answer(f"❌ Ошибка: {e}")
    
    await state.finish()

if __name__ == "__main__":
    executor.start_polling(dp, skip_updates=True)