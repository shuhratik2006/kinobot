import logging
import sqlite3
import asyncio
from aiogram import Bot, Dispatcher, types, F
from aiogram.filters import Command
from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton, Message, CallbackQuery

# --- ASOSIY SOZLAMALAR ---
API_TOKEN = '8492225421:AAFBLHMTnezmkHDQlQlrGIvHum-0ewHM-6k' # BotFather bergan token
ADMIN_ID = 7868761814 # @userinfobot bergan ID

logging.basicConfig(level=logging.INFO)
bot = Bot(token=API_TOKEN)
dp = Dispatcher()

# --- MA'LUMOTLAR BAZASI ---
db = sqlite3.connect("kino_pro.db")
cursor = db.cursor()
cursor.execute("CREATE TABLE IF NOT EXISTS kinolar (kod TEXT, file_id TEXT)")
cursor.execute("CREATE TABLE IF NOT EXISTS channels (id TEXT UNIQUE, link TEXT, name TEXT)")
cursor.execute("CREATE TABLE IF NOT EXISTS users (user_id INTEGER UNIQUE)")
db.commit()

async def check_subscription(user_id):
    cursor.execute("SELECT id FROM channels")
    channels = cursor.fetchall()
    for ch in channels:
        try:
            # Kanal ID sini tozalab olamiz (bo'sh joylar bo'lsa)
            channel_id = ch[0].strip()
            member = await bot.get_chat_member(chat_id=channel_id, user_id=user_id)
            if member.status in ['left', 'kicked']:
                return False
        except Exception as e:
            # Xatoni terminalda ko'rish uchun (masalan: Chat not found)
            logging.error(f"Tekshiruvda xato: {channel_id} - {e}")
            return False # Agar tekshirib bo'lmasa, obuna bo'lmagan deb hisoblaymiz
    return True

async def check_subscription(user_id):
    cursor.execute("SELECT id FROM channels")
    channels = cursor.fetchall()
    for ch in channels:
        try:
            member = await bot.get_chat_member(chat_id=ch[0], user_id=user_id)
            if member.status in ['left', 'kicked']:
                return False
        except Exception:
            continue 
    return True

@dp.message(Command("start"))
async def start_cmd(message: Message):
    try:
        cursor.execute("INSERT OR IGNORE INTO users VALUES (?)", (message.from_user.id,))
        db.commit()
    except: pass

    if await check_subscription(message.from_user.id):
        await message.answer("✅ Xush kelibsiz! Kino kodini yuboring:")
    else:
        cursor.execute("SELECT name, link FROM channels")
        channels = cursor.fetchall()
        keyboard = []
        for name, link in channels:
            keyboard.append([InlineKeyboardButton(text=name, url=link)])
        keyboard.append([InlineKeyboardButton(text="✅ Tasdiqlash", callback_data="check_sub")])
        markup = InlineKeyboardMarkup(inline_keyboard=keyboard)
        await message.answer("❌ Botdan foydalanish uchun quyidagi kanallarga a'zo bo'ling:", reply_markup=markup)

@dp.callback_query(F.data == "check_sub")
async def check_callback(call: CallbackQuery):
    if await check_subscription(call.from_user.id):
        await call.message.delete()
        await call.message.answer("✅ Rahmat! Obuna tasdiqlandi. Kino kodini yuboring:")
    else:
        await call.answer("❗️ Hali hamma kanallarga a'zo bo'lmadingiz!", show_alert=True)

@dp.message(Command("stat"), F.from_user.id == ADMIN_ID)
async def get_stat(message: Message):
    cursor.execute("SELECT COUNT(*) FROM users")
    count = cursor.fetchone()[0]
    await message.answer(f"📊 Bot foydalanuvchilari soni: {count} ta")

@dp.message(Command("add_channel"), F.from_user.id == ADMIN_ID)
async def add_channel(message: Message):
    args = message.text.split(maxsplit=3)
    if len(args) == 4:
        _, ch_id, link, name = args
        cursor.execute("INSERT OR REPLACE INTO channels VALUES (?, ?, ?)", (ch_id, link, name))
        db.commit()
        await message.answer(f"✅ Kanal qo'shildi: {name}")
    else:
        await message.answer("❌ Format: `/add_channel @username link Nomi`", parse_mode="Markdown")

@dp.message(Command("del_channel"), F.from_user.id == ADMIN_ID)
async def delete_channel(message: Message):
    args = message.text.split()
    if len(args) == 2:
        ch_id = args[1]
        cursor.execute("DELETE FROM channels WHERE id=?", (ch_id,))
        db.commit()
        await message.answer(f"🗑 Kanal o'chirildi: {ch_id}")

@dp.message(Command("channels"), F.from_user.id == ADMIN_ID)
async def list_channels(message: Message):
    cursor.execute("SELECT id, name FROM channels")
    res = cursor.fetchall()
    text = "📢 Kanallar:\n"
    for i, ch in enumerate(res):
        text += f"{i+1}. {ch[1]} ({ch[0]})\n"
    await message.answer(text)

@dp.message(F.video, F.from_user.id == ADMIN_ID)
async def ask_video_code(message: Message):
    v_id = message.video.file_id
    await message.answer(f"🎥 Video qabul qilindi. Kod yuboring:")
    
    @dp.message(F.text, F.from_user.id == ADMIN_ID)
    async def save_video_code(msg: Message):
        if msg.text.startswith('/'): return
        cursor.execute("INSERT INTO kinolar VALUES (?,?)", (msg.text, v_id))
        db.commit()
        await msg.answer(f"✅ Saqlandi! Kod: {msg.text}")

@dp.message(F.text)
async def search_movie(message: Message):
    if await check_subscription(message.from_user.id):
        cursor.execute("SELECT file_id FROM kinolar WHERE kod=?", (message.text,))
        res = cursor.fetchone()
        if res:
            await bot.send_video(message.chat.id, res[0], caption=f"🎬 Kod: {message.text}")
        else:
            if not message.text.startswith('/'):
                await message.answer("😔 Kod topilmadi.")
    else:
        await start_cmd(message)

async def main():
    await dp.start_polling(bot)

if __name__ == '__main__':
    asyncio.run(main())