import os
from dotenv import load_dotenv

load_dotenv()

BOT_TOKEN = os.getenv("BOT_TOKEN")

if not BOT_TOKEN:
    raise ValueError("BOT_TOKEN is missing in .env")

API_URL =  "https://open.er-api.com/v6/latest/USD"

CHECK_INTERVAL = 60