import asyncio
import logging
import time
import os
from datetime import datetime
from typing import Dict, Optional

from aiogram import Bot, Dispatcher, types, F
from aiogram.filters import Command
from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton, CallbackQuery, FSInputFile
from aiogram.enums import ParseMode
from aiogram.client.default import DefaultBotProperties
from aiogram.exceptions import TelegramBadRequest, TelegramRetryAfter
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram.fsm.state import State, StatesGroup
from aiogram.fsm.context import FSMContext

# --- КОНФИГ ---
TOKEN = "8631725881:AAFW8uvcgs5gWxsnHNv-z_ybj3EN_GeKw1U"
CHANNEL_LINK = "https://t.me/themeloveee"
MANAGER_USERNAME = "elbukaevaa"
BOT_NAME = "CheatingVip"

# Настройка логирования
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

# --- Состояния FSM ---
class OrderStates(StatesGroup):
    choosing_platform = State()
    choosing_quantity = State()
    waiting_custom_quantity = State()

# --- Инициализация бота ---
storage = MemoryStorage()
bot = Bot(token=TOKEN, default=DefaultBotProperties(parse_mode=ParseMode.HTML))
dp = Dispatcher(storage=storage)

# --- Статистика бота ---
stats = {
    'total_users': 0,
    'total_orders': 0,
    'users_data': {}
}

# --- Функция обновления статистики ---
def update_stats(user_id: int, action: str):
    try:
        if user_id not in stats['users_data']:
            stats['total_users'] += 1
            stats['users_data'][user_id] = {
                'first_seen': datetime.now(),
                'orders': 0
            }
        
        if action == 'order':
            stats['total_orders'] += 1
            stats['users_data'][user_id]['orders'] += 1
        return True
    except:
        return False

# --- БЕЗОПАСНАЯ ОТПРАВКА ---
async def safe_send(chat_id: int, text: str = None, photo=None, caption: str = None, markup=None):
    try:
        if photo:
            return await bot.send_photo(chat_id, photo, caption=caption or text, reply_markup=markup)
        else:
            return await bot.send_message(chat_id, text, reply_markup=markup)
    except Exception as e:
        logger.error(f"Send error: {e}")
        return None

# --- БЕЗОПАСНОЕ РЕДАКТИРОВАНИЕ ---
async def safe_edit(msg, text: str, markup=None):
    try:
        await msg.edit_text(text, reply_markup=markup)
        return True
    except:
        return False

# --- АНИМАЦИЯ ЗАГРУЗКИ ---
async def show_loading(callback_query: CallbackQuery, action_type: str = None, platform: str = None, quantity: str = None):
    frames = [
        "🔥 <b>ЗАГРУЗКА</b> 🔥\n[          ] 0%",
        "🔥 <b>ЗАГРУЗКА</b> 🔥\n[█         ] 25%",
        "🔥 <b>ЗАГРУЗКА</b> 🔥\n[███       ] 50%",
        "🔥 <b>ЗАГРУЗКА</b> 🔥\n[██████    ] 75%",
        "🔥 <b>ЗАГРУЗКА</b> 🔥\n[██████████] 100%\n✅ <b>ГОТОВО!</b>"
    ]
    
    for frame in frames:
        try:
            await callback_query.message.edit_text(frame)
            await asyncio.sleep(0.3)
        except:
            pass
    
    if action_type == 'channel':
        text = "✅ <b>ГОТОВО!</b>\n\n👇 Нажми кнопку, чтобы перейти в канал:"
        markup = InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="📢 ПЕРЕЙТИ В КАНАЛ 📢", url=CHANNEL_LINK)],
            [InlineKeyboardButton(text="◀️ НАЗАД", callback_data="back_to_start")]
        ])
        await safe_edit(callback_query.message, text, markup)
    
    elif action_type == 'buy' and platform and quantity:
        update_stats(callback_query.from_user.id, 'order')
        
        copy_text = f"Вы выбрали {quantity} подписчиков для {platform.upper()}"
        text = f"✅ <b>ЗАКАЗ СФОРМИРОВАН!</b>\n\n📱 Платформа: <b>{platform.upper()}</b>\n👥 Количество: <b>{quantity}</b> подписчиков\n\n<b>👇 Скопируйте текст нажав на него:</b>\n<code>{copy_text}</code>\n\n👇 Затем нажмите кнопку:"
        
        markup = InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="💬 НАПИСАТЬ МЕНЕДЖЕРУ", url=f"https://t.me/{MANAGER_USERNAME}")],
            [InlineKeyboardButton(text="◀️ НАЗАД", callback_data="back_to_start")]
        ])
        
        await safe_edit(callback_query.message, text, markup)

# --- КЛАВИАТУРЫ ---
def main_menu():
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="🚀 ПЕРЕХОД В КАНАЛ 🚀", callback_data="channel")],
        [InlineKeyboardButton(text="💎 КУПИТЬ ПОДПИСЧИКОВ 💎", callback_data="buy")],
        [InlineKeyboardButton(text="📊 СТАТИСТИКА", callback_data="stats")],
        [InlineKeyboardButton(text="🛡️ ГАРАНТИЯ", callback_data="guarantee")],
        [InlineKeyboardButton(text="👨‍💼 МЕНЕДЖЕР", url=f"https://t.me/{MANAGER_USERNAME}")]
    ])

def platforms_menu():
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="📷 INSTAGRAM", callback_data="plat_instagram")],
        [InlineKeyboardButton(text="🎵 TIKTOK", callback_data="plat_tiktok")],
        [InlineKeyboardButton(text="✈️ TELEGRAM", callback_data="plat_telegram")],
        [InlineKeyboardButton(text="▶️ YOUTUBE", callback_data="plat_youtube")],
        [InlineKeyboardButton(text="◀️ НАЗАД", callback_data="back_to_start")]
    ])

def quantity_menu(platform: str):
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="100 👥", callback_data=f"qty_{platform}_100"),
         InlineKeyboardButton(text="500 👥", callback_data=f"qty_{platform}_500")],
        [InlineKeyboardButton(text="1000 👥", callback_data=f"qty_{platform}_1000"),
         InlineKeyboardButton(text="2500 👥", callback_data=f"qty_{platform}_2500")],
        [InlineKeyboardButton(text="5000 👥", callback_data=f"qty_{platform}_5000")],
        [InlineKeyboardButton(text="✏️ СВОЕ ЧИСЛО", callback_data=f"custom_{platform}")],
        [InlineKeyboardButton(text="◀️ НАЗАД", callback_data="back_to_platforms")]
    ])

# --- СТАРТ ---
@dp.message(Command("start"))
async def start(message: types.Message, state: FSMContext):
    await state.clear()
    update_stats(message.from_user.id, 'start')
    
    text = (
        f"🔥<b>добро пожаловать в {BOT_NAME}</b>🔥\n\n"
        f"————————————————\n"
        f"|— 🚀быстрая накрутка\n"
        f"|— 🌐быстрый менеджер\n"
        f"|— 🔥быстрый старт\n"
        f"|— 🛍️дешёвые цены\n"
        f"————————————————\n"
        f"👇<b>выбери свое</b>👇"
    )
    
    if os.path.exists("Start.jpg"):
        photo = FSInputFile("Start.jpg")
        await safe_send(message.chat.id, photo=photo, caption=text, markup=main_menu())
    else:
        await safe_send(message.chat.id, text=text, markup=main_menu())

# --- ГАРАНТИЯ ---
@dp.callback_query(F.data == "guarantee")
async def guarantee(call: CallbackQuery, state: FSMContext):
    await state.clear()
    
    text = "🙍‍♂️<b>за подписчиков не отвечаем</b>🙍‍♂️\n\n🛍️ <b>дешево</b>\n🌐 <b>быстро</b>\n💬 <b>четко</b>"
    
    markup = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="◀️ НАЗАД", callback_data="back_to_start")]
    ])
    
    if os.path.exists("garant.jpg"):
        photo = FSInputFile("garant.jpg")
        await call.message.delete()
        await safe_send(call.message.chat.id, photo=photo, caption=text, markup=markup)
    else:
        await safe_edit(call.message, text, markup)
    
    await call.answer()

# --- СТАТИСТИКА ---
@dp.callback_query(F.data == "stats")
async def statistics(call: CallbackQuery, state: FSMContext):
    await state.clear()
    
    text = (
        f"📊 <b>СТАТИСТИКА {BOT_NAME}</b> 📊\n\n"
        f"👥 <b>Пользователей:</b> {stats['total_users']}\n"
        f"💰 <b>Заказов:</b> {stats['total_orders']}\n"
        f"⭐ <b>Статус:</b> Активен\n\n"
        f"🔥 <i>Бот работает отлично!</i>"
    )
    
    markup = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="◀️ НАЗАД", callback_data="back_to_start")]
    ])
    
    await safe_edit(call.message, text, markup)
    await call.answer()

# --- КАНАЛ С ЗАГРУЗКОЙ ---
@dp.callback_query(F.data == "channel")
async def channel(call: CallbackQuery, state: FSMContext):
    await state.clear()
    asyncio.create_task(show_loading(call, 'channel'))
    await call.answer()

# --- ПОКУПКА (ВЫБОР ПЛАТФОРМЫ) ---
@dp.callback_query(F.data == "buy")
async def buy(call: CallbackQuery, state: FSMContext):
    await state.set_state(OrderStates.choosing_platform)
    
    text = "📌 <b>ВЫБЕРИ ПЛАТФОРМУ:</b>"
    
    if os.path.exists("kol.jpg"):
        photo = FSInputFile("kol.jpg")
        await call.message.delete()
        await safe_send(call.message.chat.id, photo=photo, caption=text, markup=platforms_menu())
    else:
        await safe_edit(call.message, text, platforms_menu())
    
    await call.answer()

# --- ВЫБОР ПЛАТФОРМЫ ---
@dp.callback_query(OrderStates.choosing_platform, F.data.startswith("plat_"))
async def choose_platform(call: CallbackQuery, state: FSMContext):
    platform = call.data.replace("plat_", "")
    
    await state.update_data(platform=platform)
    await state.set_state(OrderStates.choosing_quantity)
    
    text = f"✅ ВЫБРАНО: <b>{platform.upper()}</b>\n\n📊 <b>ВЫБЕРИ КОЛИЧЕСТВО ПОДПИСЧИКОВ:</b>"
    
    await safe_edit(call.message, text, quantity_menu(platform))
    await call.answer()

# --- ВЫБОР КОЛИЧЕСТВА (ГОТОВЫЕ КНОПКИ) ---
@dp.callback_query(OrderStates.choosing_quantity, F.data.startswith("qty_"))
async def choose_quantity(call: CallbackQuery, state: FSMContext):
    data = call.data.replace("qty_", "")
    parts = data.split("_")
    platform = parts[0]
    quantity = parts[1]
    
    await state.clear()
    asyncio.create_task(show_loading(call, 'buy', platform, quantity))
    await call.answer()

# --- СВОЕ КОЛИЧЕСТВО ---
@dp.callback_query(OrderStates.choosing_quantity, F.data.startswith("custom_"))
async def custom_quantity(call: CallbackQuery, state: FSMContext):
    platform = call.data.replace("custom_", "")
    
    await state.update_data(platform=platform)
    await state.set_state(OrderStates.waiting_custom_quantity)
    
    text = f"✅ ВЫБРАНО: <b>{platform.upper()}</b>\n\n✏️ <b>НАПИШИ СВОЕ КОЛИЧЕСТВО</b>\n\nДоступно: от 100 до 1,000,000\n\n💡 Просто напиши число в чат:"
    
    markup = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="◀️ НАЗАД", callback_data="back_to_platforms")]
    ])
    
    await safe_edit(call.message, text, markup)
    await call.answer()

# --- РУЧНОЙ ВВОД КОЛИЧЕСТВА ---
@dp.message(OrderStates.waiting_custom_quantity)
async def handle_custom_quantity(message: types.Message, state: FSMContext):
    data = await state.get_data()
    platform = data.get('platform')
    text = message.text.strip()
    
    try:
        quantity = int(text)
        if quantity < 100:
            msg = await message.reply("❌ Минимум 100 подписчиков!\nНапиши другое число:")
            await asyncio.sleep(2)
            await msg.delete()
            await message.delete()
            return
        if quantity > 1000000:
            msg = await message.reply("❌ Максимум 1,000,000 подписчиков!\nНапиши другое число:")
            await asyncio.sleep(2)
            await msg.delete()
            await message.delete()
            return
    except:
        msg = await message.reply("❌ Напиши ЧИСЛО!\nПример: 1000")
        await asyncio.sleep(2)
        await msg.delete()
        await message.delete()
        return
    
    await message.delete()
    
    class Fake:
        def __init__(self, msg):
            self.message = msg
            self.from_user = msg.from_user
    
    fake = Fake(message)
    await state.clear()
    asyncio.create_task(show_loading(fake, 'buy', platform, quantity))

# --- НАЗАД К ПЛАТФОРМАМ ---
@dp.callback_query(F.data == "back_to_platforms")
async def back_to_platforms(call: CallbackQuery, state: FSMContext):
    await state.set_state(OrderStates.choosing_platform)
    
    text = "📌 <b>ВЫБЕРИ ПЛАТФОРМУ:</b>"
    
    if os.path.exists("kol.jpg"):
        photo = FSInputFile("kol.jpg")
        await call.message.delete()
        await safe_send(call.message.chat.id, photo=photo, caption=text, markup=platforms_menu())
    else:
        await safe_edit(call.message, text, platforms_menu())
    
    await call.answer()

# --- НАЗАД В ГЛАВНОЕ МЕНЮ ---
@dp.callback_query(F.data == "back_to_start")
async def back_to_start(call: CallbackQuery, state: FSMContext):
    await state.clear()
    
    text = (
        f"🔥<b>добро пожаловать в {BOT_NAME}</b>🔥\n\n"
        f"————————————————\n"
        f"|— 🚀быстрая накрутка\n"
        f"|— 🌐быстрый менеджер\n"
        f"|— 🔥быстрый старт\n"
        f"|— 🛍️дешёвые цены\n"
        f"————————————————\n"
        f"👇<b>выбери свое</b>👇"
    )
    
    if os.path.exists("Start.jpg"):
        photo = FSInputFile("Start.jpg")
        await call.message.delete()
        await safe_send(call.message.chat.id, photo=photo, caption=text, markup=main_menu())
    else:
        await safe_edit(call.message, text, main_menu())
    
    await call.answer()

# --- ГЛОБАЛЬНЫЙ ОБРАБОТЧИК ОШИБОК ---
@dp.errors()
async def errors_handler(update: types.Update, exception: Exception):
    logger.error(f"Error: {exception}")
    return True

# --- ЗАПУСК ---
async def main():
    print(f"🔥 {BOT_NAME} ЗАПУЩЕН! 🔥")
    print(f"📢 Канал: {CHANNEL_LINK}")
    print(f"👨‍💼 Менеджер: @{MANAGER_USERNAME}")
    print("⚡ Бот работает!\n")
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())