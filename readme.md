# 💱 CurrencyTracker Bot

A Telegram bot for tracking currency exchange rates.

## Features

- Live exchange rates
- Currency converter
- USD, EUR, GBP, RUB support
- Custom exchange rate alerts
- SQLite database
- Automatic rate monitoring
- Async architecture

## Technologies

- Python
- Aiogram 3
- aiohttp
- SQLite
- aiosqlite

## Installation

Clone repository:

git clone YOUR_REPOSITORY_URL

Install dependencies:

pip install -r requirements.txt

Create .env file:

BOT_TOKEN=YOUR_TELEGRAM_BOT_TOKEN

Run:

python main.py

## Commands

/start - Start bot
/rates - Show exchange rates
/convert - Convert currencies
/alert - Create exchange alert
/myalerts - Show alerts
/delalert - Delete alert