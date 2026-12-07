
import os
import asyncio
from urllib.parse import quote

import aiohttp
from aiohttp import web

from aiogram import Bot, Dispatcher
from aiogram.filters import Command
from aiogram.types import (
    Message,
    InlineKeyboardMarkup,
    InlineKeyboardButton,
    CallbackQuery,
)
from aiogram.webhook.aiohttp_server import (
    SimpleRequestHandler,
    setup_application,
)

BOT_TOKEN = os.getenv("BOT_TOKEN")
API_TOKEN = os.getenv("SUPERCELL_TOKEN")
CLAN_TAG = os.getenv("CLAN_TAG", "#2G09JG0YQ")
WEBHOOK_SECRET = os.getenv("WEBHOOK_SECRET")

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

    try:
        async with aiohttp.ClientSession() as session:
            async with session.get(
                url, headers=headers, timeout=15
            ) as response:
                if response.status != 200:
                    return None
                return await response.json()
    except Exception:
        return None


@dp.message(Command("start"))
async def start(message: Message):
    await message.answer(
        "👋 Привет! Я Чмоня!\n\n"
        "⚔️ Твой помощник Clash of Clans.\n"
        "Выбирай, что хочешь узнать:",
        reply_markup=menu
    )


async def show_clan(message):
    tag = quote(CLAN_TAG, safe="")
    data = await clash_request(f"clans/{tag}")

    if not data:
        await message.answer(
            "⚠️ Не удалось получить данные клана. "
            "Проверь ключ Supercell и настройки API."
        )
        return

    await message.answer(
        f"🏰 {data['name']}\n"
        f"🏷 Тег: {data['tag']}\n"
        f"⭐ Уровень: {data['clanLevel']}\n"
        f"👥 Участников: {data['members']}/50\n"
        f"🏆 Очки: {data['clanPoints']}"
    )


async def show_members(message):
    tag = quote(CLAN_TAG, safe="")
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


@dp.message(Command("clan"))
async def clan_command(message: Message):
    await show_clan(message)


@dp.message(Command("members"))
async def members_command(message: Message):
    await show_members(message)


@dp.callback_query()
async def buttons(callback: CallbackQuery):
    if callback.data == "clan":
        await show_clan(callback.message)
    elif callback.data == "members":
        await show_members(callback.message)
    elif callback.data == "war":
        await callback.message.answer(
            "⚔️ Информация о войне появится в следующем обновлении."
        )
    elif callback.data == "top":
        await callback.message.answer(
            "🏆 Таблица лучших игроков появится в следующем обновлении."
        )

    await callback.answer()


async def health(request):
    return web.Response(text="Chmonya is alive!")


async def on_startup(bot: Bot):
    base_url = os.getenv("RENDER_EXTERNAL_URL")

    if not base_url:
        raise RuntimeError("RENDER_EXTERNAL_URL не задан!")

    await bot.set_webhook(
        f"{base_url}/webhook",
        secret_token=WEBHOOK_SECRET
    )


async def main():
    if not BOT_TOKEN:
        raise RuntimeError("BOT_TOKEN не задан!")

    if not WEBHOOK_SECRET:
        raise RuntimeError("WEBHOOK_SECRET не задан!")

    bot = Bot(token=BOT_TOKEN)

    dp.startup.register(on_startup)

    app = web.Application()
    app.router.add_get("/", health)

    SimpleRequestHandler(
        dispatcher=dp,
        bot=bot,
        secret_token=WEBHOOK_SECRET
    ).register(app, path="/webhook")

    setup_application(app, dp, bot=bot)

    runner = web.AppRunner(app)
    await runner.setup()

    port = int(os.getenv("PORT", "10000"))
    site = web.TCPSite(runner, "0.0.0.0", port)
    await site.start()

    try:
        await asyncio.Event().wait()
    finally:
        await runner.cleanup()


if __name__ == "__main__":
    asyncio.run(main())
