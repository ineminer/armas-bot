import asyncio
from aiogram import Bot, Dispatcher, types, F
from aiogram.filters import Command
from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton, FSInputFile
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram.enums import ParseMode

TOKEN = "8731506521:AAHPeDdcHuLQ8DC6Zuo_YVD94AmcHV28ulU"
STAFF_BOT_TOKEN = "8920885573:AAFWCqTvtin6wD-W2JrDvT8ceSTZVcaipTw"
GROUP_ID = -1003715445803

bot = Bot(token=TOKEN)
staff_bot = Bot(token=STAFF_BOT_TOKEN)
storage = MemoryStorage()
dp = Dispatcher(storage=storage)

class OrderForm(StatesGroup):
    waiting_fio = State()
    waiting_address = State()

shop = {
    "tshirt_yar": {
        "name": 'T-SHIRT "ЯR"',
        "price": 2300,
        "photos": ["tshirt_yar_1.jpg", "tshirt_yar_2.jpg"],
        "sizes": ["S", "M", "L", "XL"]
    },
}

cart = {}

# --- ГЛАВНОЕ МЕНЮ ---
@dp.message(Command("start"))
async def start(message: types.Message):
    buttons = [
        [InlineKeyboardButton(text="🛍 Каталог", callback_data="catalog")],
        [InlineKeyboardButton(text="🛒 Корзина", callback_data="cart")],
        [InlineKeyboardButton(text="📞 Контакты", callback_data="contacts")],
        [InlineKeyboardButton(text="🔧 Техническая поддержка", url="https://t.me/bjrus")],
    ]
    keyboard = InlineKeyboardMarkup(inline_keyboard=buttons)
    await message.answer(
        f"Привет, {message.from_user.first_name}!\n"
        "Добро пожаловать в магазин!\n\n"
        "По техническим вопросам: @bjrus",
        reply_markup=keyboard
    )

# --- КОНТАКТЫ ---
@dp.callback_query(F.data == "contacts")
async def show_contacts(callback: types.CallbackQuery):
    buttons = [
        [InlineKeyboardButton(text="📖 Политика магазина", url="https://telegra.ph/ARMAS-STORE-07-17")],
        [InlineKeyboardButton(text="👤 Продавец", url="https://t.me/armas_foreverrr")],
        [InlineKeyboardButton(text="🔙 Назад", callback_data="back")],
    ]
    keyboard = InlineKeyboardMarkup(inline_keyboard=buttons)
    await callback.message.edit_text(
        "📞 Контакты и информация:\n\n"
        "📖 Политика конфиденциальности и условия работы магазина\n"
        "👤 Продавец: @armas_foreverrr\n\n"
        "По техническим вопросам бота: @bjrus",
        reply_markup=keyboard
    )

# --- КАТАЛОГ ---
@dp.callback_query(F.data == "catalog")
async def show_catalog(callback: types.CallbackQuery):
    size_chart = FSInputFile("size_chart.jpg")
    await callback.message.answer_photo(
        photo=size_chart,
        caption="📏 Размерная сетка"
    )
    
    buttons = []
    for key, item in shop.items():
        buttons.append([
            InlineKeyboardButton(
                text=f"{item['name']} — {item['price']}₽",
                callback_data=f"product_{key}"
            )
        ])
    buttons.append([InlineKeyboardButton(text="🔙 Назад", callback_data="back")])
    keyboard = InlineKeyboardMarkup(inline_keyboard=buttons)
    await callback.message.answer("🛍 Каталог товаров:", reply_markup=keyboard)

# --- КАРТОЧКА ТОВАРА ---
@dp.callback_query(F.data.startswith("product_"))
async def show_product(callback: types.CallbackQuery):
    product_key = callback.data.replace("product_", "")
    item = shop[product_key]
    
    if item["photos"]:
        photo1 = FSInputFile(item["photos"][0])
        await callback.message.answer_photo(photo=photo1)
        if len(item["photos"]) > 1:
            photo2 = FSInputFile(item["photos"][1])
            await callback.message.answer_photo(photo=photo2)
    
    buttons = [
        [InlineKeyboardButton(text=f"🛒 В корзину — {item['price']}₽", callback_data=f"add_{product_key}")],
        [InlineKeyboardButton(text="🔙 Назад в каталог", callback_data="catalog")],
    ]
    keyboard = InlineKeyboardMarkup(inline_keyboard=buttons)
    
    await callback.message.answer(
        f"📦 {item['name']}\n\n"
        f"💰 Цена: {item['price']}₽\n"
        f"📏 Размеры: {', '.join(item['sizes'])}",
        reply_markup=keyboard
    )

# --- ВЫБОР РАЗМЕРА ---
@dp.callback_query(F.data.startswith("add_"))
async def choose_size(callback: types.CallbackQuery):
    product_key = callback.data.replace("add_", "")
    item = shop[product_key]
    
    buttons = []
    for size in item["sizes"]:
        buttons.append([
            InlineKeyboardButton(
                text=f"📏 {size}",
                callback_data=f"size_{product_key}_{size}"
            )
        ])
    buttons.append([InlineKeyboardButton(text="🔙 Назад", callback_data=f"product_{product_key}")])
    keyboard = InlineKeyboardMarkup(inline_keyboard=buttons)
    
    await callback.message.answer(
        f"📏 Выбери размер для {item['name']}:",
        reply_markup=keyboard
    )

# --- ДОБАВЛЕНИЕ В КОРЗИНУ ---
@dp.callback_query(F.data.startswith("size_"))
async def add_to_cart_with_size(callback: types.CallbackQuery):
    data = callback.data[5:]
    last_underscore = data.rfind("_")
    product_key = data[:last_underscore]
    size = data[last_underscore+1:]
    
    item = shop[product_key]
    user_id = callback.from_user.id
    
    if user_id not in cart:
        cart[user_id] = []
    
    cart[user_id].append({
        "name": item["name"],
        "price": item["price"],
        "size": size
    })
    
    await callback.answer(f"✅ {item['name']} (размер {size}) добавлен в корзину!")
    await callback.message.delete()

# --- КОРЗИНА ---
@dp.callback_query(F.data == "cart")
async def show_cart(callback: types.CallbackQuery):
    user_id = callback.from_user.id
    items = cart.get(user_id, [])
    
    if not items:
        text = "🛒 Корзина пуста"
        buttons = [[InlineKeyboardButton(text="🔙 Назад", callback_data="back")]]
    else:
        text = "🛒 Ваша корзина:\n\n"
        total = 0
        for i, item in enumerate(items, 1):
            text += f"{i}. {item['name']} ({item['size']}) — {item['price']}₽\n"
            total += item['price']
        text += f"\n💰 Итого: {total}₽"
        
        buttons = [
            [InlineKeyboardButton(text="💳 Перейти к оплате", callback_data="checkout")],
            [InlineKeyboardButton(text="🔙 Назад", callback_data="back")],
        ]
    
    keyboard = InlineKeyboardMarkup(inline_keyboard=buttons)
    await callback.message.edit_text(text, reply_markup=keyboard)

# --- ПЕРЕХОД К ОПЛАТЕ (согласие) ---
@dp.callback_query(F.data == "checkout")
async def checkout(callback: types.CallbackQuery):
    buttons = [
        [InlineKeyboardButton(text="📖 Ознакомиться с условиями", url="https://telegra.ph/ARMAS-STORE-07-17")],
        [InlineKeyboardButton(text="✅ Согласен и продолжить", callback_data="confirm_payment")],
        [InlineKeyboardButton(text="❌ Отказаться", callback_data="cart")],
    ]
    keyboard = InlineKeyboardMarkup(inline_keyboard=buttons)
    
    await callback.message.edit_text(
        "⚠️ ВНИМАНИЕ!\n\n"
        "Перед оформлением заказа ознакомьтесь с условиями работы магазина.\n\n"
        "Продолжая, вы соглашаетесь с политикой конфиденциальности и условиями магазина.",
        reply_markup=keyboard
    )

# --- СОГЛАСЕН → ЗАПРОС ФИО ---
@dp.callback_query(F.data == "confirm_payment")
async def ask_fio(callback: types.CallbackQuery, state: FSMContext):
    await callback.message.edit_text(
        "📝 Введите ваше ФИО (полностью):\n\n"
        "Пример: Иванов Иван Иванович"
    )
    await state.set_state(OrderForm.waiting_fio)

# --- ПОЛУЧИЛИ ФИО → ЗАПРОС ПУНКТА ВЫДАЧИ СДЭК ---
@dp.message(OrderForm.waiting_fio)
async def get_fio(message: types.Message, state: FSMContext):
    await state.update_data(fio=message.text)
    await message.answer(
        "📍 Введите пункт выдачи СДЭК:\n\n"
        "Укажите город и адрес пункта выдачи\n\n"
        "📦 Все посылки отправляются из г. Ярославля"
    )
    await state.set_state(OrderForm.waiting_address)

# --- ПОЛУЧИЛИ ПУНКТ СДЭК → ФИНАЛ ---
@dp.message(OrderForm.waiting_address)
async def get_address(message: types.Message, state: FSMContext):
    await state.update_data(address=message.text)
    data = await state.get_data()
    
    user = message.from_user
    user_id = user.id
    items = cart.get(user_id, [])
    total = sum(item["price"] for item in items)
    
    text = "✅ Заказ оформлен!\n\n"
    text += f"👤 ФИО: {data['fio']}\n"
    text += f"📍 Пункт выдачи СДЭК: {data['address']}\n\n"
    text += "📦 Заказ:\n"
    for i, item in enumerate(items, 1):
        text += f"{i}. {item['name']} ({item['size']}) — {item['price']}₽\n"
    text += f"\n💰 Сумма к оплате: {total}₽\n\n"
    text += "📞 По поводу оплаты с вами свяжется продавец:\n"
    text += "👤 @armas_foreverrr"
    
    buttons = [[InlineKeyboardButton(text="🔙 В главное меню", callback_data="back")]]
    keyboard = InlineKeyboardMarkup(inline_keyboard=buttons)
    
    # Отправка в группу персонала
    staff_text = (
        "🆕 **НОВАЯ ЗАЯВКА!**\n\n"
        f"👤 **Клиент:** {data['fio']}\n"
        f"📎 **Username:** @{user.username if user.username else 'нет'}\n"
        f"🆔 **ID:** `{user.id}`\n"
        f"📍 **Пункт выдачи СДЭК:** {data['address']}\n\n"
        "📦 **Заказ:**\n"
    )
    for i, item in enumerate(items, 1):
        staff_text += f"{i}. {item['name']} ({item['size']}) — {item['price']}₽\n"
    staff_text += f"\n💰 **Сумма:** {total}₽"
    
    await staff_bot.send_message(GROUP_ID, staff_text, parse_mode=ParseMode.MARKDOWN)
    
    cart[user_id] = []
    await state.clear()
    
    await message.answer(text, reply_markup=keyboard)

# --- НАЗАД ---
@dp.callback_query(F.data == "back")
async def back_to_menu(callback: types.CallbackQuery):
    buttons = [
        [InlineKeyboardButton(text="🛍 Каталог", callback_data="catalog")],
        [InlineKeyboardButton(text="🛒 Корзина", callback_data="cart")],
        [InlineKeyboardButton(text="📞 Контакты", callback_data="contacts")],
        [InlineKeyboardButton(text="🔧 Техническая поддержка", url="https://t.me/bjrus")],
    ]
    keyboard = InlineKeyboardMarkup(inline_keyboard=buttons)
    await callback.message.edit_text(
        "Главное меню:\n\n"
        "По техническим вопросам: @bjrus",
        reply_markup=keyboard
    )

# --- ЗАПУСК ---
async def main():
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())