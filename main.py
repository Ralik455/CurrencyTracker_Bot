import asyncio
import logging

import aiohttp

from aiogram import Bot, Dispatcher, F
from aiogram.filters import Command
from aiogram.types import (
    Message,
    InlineKeyboardMarkup,
    InlineKeyboardButton,
    CallbackQuery
)

from config import BOT_TOKEN, API_URL, CHECK_INTERVAL
import database

logging.basicConfig(level=logging.INFO)

bot = Bot(token=BOT_TOKEN)
dp = Dispatcher()

rates = {}


# keyboard
def main_keyboard():
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="💰 Курсы валют", callback_data="rates")],
            [InlineKeyboardButton(text="🔄 Конвертер", callback_data="convert_help")],
            [InlineKeyboardButton(text="🔔 Уведомления", callback_data="alerts")],
            [InlineKeyboardButton(text="📖 Помощь", callback_data="help")],
        ]
    )


# api
async def update_rates():
    global rates
    timeout = aiohttp.ClientTimeout(total=15)
    async with aiohttp.ClientSession(timeout=timeout) as session:
        async with session.get(API_URL) as response:
            response.raise_for_status()
            data = await response.json()
            if data.get("result") != "success":
                raise ValueError("Currency API returned an error")
            rates = data["rates"]
            logging.info("Currency rates updated")


def get_rate(currency):
    currency = currency.upper()
    if currency not in rates:
        raise ValueError("Unsupported currency")
    if currency == "USD":
        return 1.0
    return rates[currency]


def convert(amount, from_currency, to_currency):
    from_rate = get_rate(from_currency)
    to_rate = get_rate(to_currency)
    return amount / from_rate * to_rate


# start
@dp.message(Command("start"))
async def start(message: Message):
    await database.add_user(message.from_user.id)
    await message.answer(
        "💱 <b>CurrencyTracker</b>\n\n"
        "Добро пожаловать!\n\n"
        "Я помогу отслеживать курсы валют, "
        "конвертировать деньги и получать уведомления.\n\n"
        "Выберите действие:",
        reply_markup=main_keyboard(),
        parse_mode="HTML"
    )


# rates
@dp.message(Command("rates"))
async def rates_command(message: Message):
    await show_rates(message)


async def show_rates(message):
    if not rates:
        await message.answer("⏳ Курсы пока загружаются.")
        return
    usd = convert(1, "USD", "RUB")
    eur = convert(1, "EUR", "RUB")
    gbp = convert(1, "GBP", "RUB")
    await message.answer(
        "💰 <b>КУРСЫ ВАЛЮТ</b>\n\n"
        f"🇺🇸 USD: {usd:.2f} RUB\n"
        f"🇪🇺 EUR: {eur:.2f} RUB\n"
        f"🇬🇧 GBP: {gbp:.2f} RUB\n\n"
        "📡 Источник: ExchangeRate-API\n"
        "🕒 Время обновления: "
        f"{rates.get('time_last_update_utc', 'неизвестно')}",
        parse_mode="HTML"
    )


@dp.callback_query(F.data == "rates")
async def rates_callback(callback: CallbackQuery):
    await show_rates(callback.message)
    await callback.answer()


# converter
@dp.message(Command("convert"))
async def convert_command(message: Message):
    if not rates:
        await message.answer("⏳ Курсы ещё загружаются.")
        return
    try:
        parts = message.text.split()
        if len(parts) != 4:
            raise ValueError()
        amount = float(parts[1])
        from_currency = parts[2].upper()
        to_currency = parts[3].upper()
        if amount <= 0:
            raise ValueError()
        result = convert(amount, from_currency, to_currency)
        await message.answer(
            "🔄 <b>КОНВЕРТАЦИЯ</b>\n\n"
            f"{amount:g} {from_currency} = "
            f"{result:.2f} {to_currency}",
            parse_mode="HTML"
        )
    except ValueError:
        await message.answer(
            "❌ Неверный формат.\n\n"
            "Пример:\n"
            "<code>/convert 100 USD RUB</code>",
            parse_mode="HTML"
        )


@dp.callback_query(F.data == "convert_help")
async def convert_help(callback: CallbackQuery):
    await callback.message.answer(
        "🔄 <b>Конвертер валют</b>\n\n"
        "Используйте команду:\n\n"
        "<code>/convert 100 USD RUB</code>\n\n"
        "Доступные валюты:\n"
        "USD, EUR, GBP, RUB",
        parse_mode="HTML"
    )
    await callback.answer()


# alerts
@dp.message(Command("alert"))
async def create_alert(message: Message):
    try:
        parts = message.text.split()
        if len(parts) != 3:
            raise ValueError()
        currency = parts[1].upper()
        target = float(parts[2])
        if currency not in ["USD", "EUR", "GBP"]:
            raise ValueError()
        if target <= 0:
            raise ValueError()
        await database.add_alert(message.from_user.id, currency, target)
        await message.answer(
            "🔔 <b>Уведомление создано!</b>\n\n"
            f"Валюта: {currency}\n"
            f"Целевой курс: {target:.2f} RUB\n\n"
            "Я сообщу, когда курс достигнет "
            "этого значения.",
            parse_mode="HTML"
        )
    except ValueError:
        await message.answer(
            "❌ Неверный формат.\n\n"
            "Пример:\n"
            "<code>/alert USD 100</code>",
            parse_mode="HTML"
        )


# show alerts
@dp.message(Command("myalerts"))
async def my_alerts(message: Message):
    alerts = await database.get_user_alerts(message.from_user.id)
    if not alerts:
        await message.answer("У вас пока нет уведомлений.")
        return
    text = "🔔 <b>ВАШИ УВЕДОМЛЕНИЯ</b>\n\n"
    for alert_id, currency, target in alerts:
        text += (
            f"ID: {alert_id}\n"
            f"{currency} >= {target:.2f} RUB\n\n"
        )
    await message.answer(text, parse_mode="HTML")


# delete alert
@dp.message(Command("delalert"))
async def delete_alert_command(message: Message):
    try:
        alert_id = int(message.text.split()[1])
        deleted = await database.delete_alert(alert_id, message.from_user.id)
        if deleted:
            await message.answer("✅ Уведомление удалено.")
        else:
            await message.answer("❌ Уведомление не найдено.")
    except (ValueError, IndexError):
        await message.answer(
            "Использование:\n"
            "<code>/delalert 1</code>",
            parse_mode="HTML"
        )


@dp.callback_query(F.data == "alerts")
async def alerts_callback(callback: CallbackQuery):
    await callback.message.answer(
        "🔔 <b>Уведомления</b>\n\n"
        "Создать уведомление:\n"
        "<code>/alert USD 100</code>\n\n"
        "Посмотреть уведомления:\n"
        "/myalerts\n\n"
        "Удалить уведомление:\n"
        "<code>/delalert ID</code>",
        parse_mode="HTML"
    )
    await callback.answer()


# help
@dp.callback_query(F.data == "help")
async def help_callback(callback: CallbackQuery):
    await callback.message.answer(
        "📖 <b>КОМАНДЫ БОТА</b>\n\n"
        "/start — главное меню\n"
        "/rates — курсы валют\n"
        "/convert 100 USD RUB — конвертация\n"
        "/alert USD 100 — создать уведомление\n"
        "/myalerts — мои уведомления\n"
        "/delalert 1 — удалить уведомление",
        parse_mode="HTML"
    )
    await callback.answer()


# alert monitor
async def monitor_alerts():
    while True:
        try:
            if not rates:
                await asyncio.sleep(CHECK_INTERVAL)
                continue
            alerts = await database.get_alerts()
            for alert_id, user_id, currency, target in alerts:
                current_rate = convert(1, currency, "RUB")
                if current_rate >= target:
                    await bot.send_message(
                        user_id,
                        "🔔 <b>КУРС ДОСТИГНУТ!</b>\n\n"
                        f"Валюта: {currency}\n"
                        f"Текущий курс: {current_rate:.2f} RUB\n"
                        f"Ваш порог: {target:.2f} RUB",
                        parse_mode="HTML"
                    )
                    await database.mark_alert_triggered(alert_id)
        except Exception:
            logging.exception("Alert monitor error")
        await asyncio.sleep(CHECK_INTERVAL)


# rate updater
async def rate_updater():
    while True:
        try:
            await update_rates()
        except Exception:
            logging.exception("Currency update error")
        await asyncio.sleep(3600)


# main
async def main():
    await database.init_db()
    try:
        await update_rates()
    except Exception:
        logging.exception("Initial currency update failed")
    asyncio.create_task(rate_updater())
    asyncio.create_task(monitor_alerts())
    logging.info("CurrencyTracker started")
    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())