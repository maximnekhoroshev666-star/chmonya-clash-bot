
import os
import asyncio
import aiohttp

from aiogram import Bot, Dispatcher
from aiogram.filters import Command
from aiogram.types import Message, InlineKeyboardMarkup, InlineKeyboardButton, CallbackQuery

BOT_TOKEN = os.getenv("BOT_TOKEN")
API_TOKEN = os.getenv("SUPERCELL_TOKEN")
CLAN_TAG = os.getenv("CLAN_TAG", "#2G09JG0YQ")

bot = Bot(token=BOT_TOKEN)
dp = Dispatcher()

menu = InlineKeyboardMarkup(inline_keyboard=[
    [InlineKeyboardButton(text="🏰 Мой клан", callback_data="clan")],
    [InlineKeyboardButton(text="👥 Участники", callback_data="members")],
    [InlineKeyboardButton(text="⚔️ Война кланов", callback_data="war")],
    [InlineKeyboardButton(text="🏆 Топ игроков", callback_data="top")]
])

async def clash_request(path):
    if not API_TOKEN:
        return None

    headers = {"Authorization": f"Bearer {API_TOKEN}"}
    url = "https://api.clashofclans.com/v1/" + path

    async with aiohttp.ClientSession() as session:
        async with session.get(url, headers=headers) as response:
            if response.status != 200:
                return None
            return await response.json()

@dp.message(Command("start"))
async def start(message: Message):
    await message.answer(
        "👋 Привет! Я Чмоня!\n\n"
        "⚔️ Твой персональный помощник Clash of Clans.\n"
        "Выбирай, что хочешь узнать:",
        reply_markup=menu
    )

@dp.message(Command("clan"))
async def clan(message: Message):
    await show_clan(message)

async def show_clan(message):
    tag = CLAN_TAG.replace("#", "%23")
    data = await clash_request(f"clans/{tag}")

    if not data:
        await message.answer(
            "⚠️ Данные пока недоступны. "
            "Проверь API-ключ Supercell."
        )
        return

    await message.answer(
        f"🏰 {data['name']}\n"
        f"🏷 Тег: {data['tag']}\n"
        f"⭐ Уровень: {data['clanLevel']}\n"
        f"👥 Участников: {data['members']}/50\n"
        f"🏆 Очки: {data['clanPoints']}"
    )

@dp.message(Command("members"))
async def members(message: Message):
    tag = CLAN_TAG.replace("#", "%23")
    data = await clash_request(f"clans/{tag}/members")

    if not data:
        await message.answer("⚠️ Не удалось получить участников.")
        return

    text = "👥 Участники клана:\n\n"
    for player in data["items"]:
        text += (
            f"⚔️ {player['name']}\n"
            f"🏆 Кубки: {player['trophies']}\n"
            f"📊 Роль: {player['role']}\n\n"
        )

    await message.answer(text[:4000])

@dp.callback_query()
async def buttons(callback: CallbackQuery):
    if callback.data == "clan":
        await show_clan(callback.message)
    elif callback.data == "members":
        await members(callback.message)
    else:
        await callback.message.answer(
            "🚧 Эта функция появится в следующем обновлении!"
        )

    await callback.answer()

async def main():
    if not BOT_TOKEN:
        raise RuntimeError("BOT_TOKEN не задан!")

    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())
