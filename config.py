import os
from dotenv import load_dotenv
load_dotenv()

BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN", "").strip()
PUBLIC_BASE_URL = os.getenv("PUBLIC_BASE_URL", "http://127.0.0.1:8000").rstrip("/")
INGEST_API_KEY = os.getenv("INGEST_API_KEY", "change-me")
DATABASE_PATH = os.getenv("DATABASE_PATH", "./pocket_signal.db")
MIN_SIGNAL_SCORE = int(os.getenv("MIN_SIGNAL_SCORE", "68"))
