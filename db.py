import sqlite3
from contextlib import contextmanager
from .config import DATABASE_PATH

@contextmanager
def conn():
    db = sqlite3.connect(DATABASE_PATH)
    db.row_factory = sqlite3.Row
    try:
        yield db
        db.commit()
    finally:
        db.close()

def init_db():
    with conn() as db:
        db.execute('''CREATE TABLE IF NOT EXISTS candles (
            market_type TEXT NOT NULL, symbol TEXT NOT NULL, timeframe TEXT NOT NULL,
            ts INTEGER NOT NULL, open REAL NOT NULL, high REAL NOT NULL,
            low REAL NOT NULL, close REAL NOT NULL, volume REAL DEFAULT 0,
            PRIMARY KEY (market_type, symbol, timeframe, ts)
        )''')
        db.execute('''CREATE TABLE IF NOT EXISTS signals (
            id INTEGER PRIMARY KEY AUTOINCREMENT, created_at INTEGER NOT NULL,
            market_type TEXT NOT NULL, symbol TEXT NOT NULL, timeframe TEXT NOT NULL,
            expiry_minutes INTEGER NOT NULL, direction TEXT NOT NULL,
            score INTEGER NOT NULL, reasons TEXT NOT NULL, status TEXT DEFAULT 'PENDING',
            entry_price REAL, exit_price REAL, outcome TEXT
        )''')

def save_candles(market, symbol, timeframe, candles):
    with conn() as db:
        db.executemany('''INSERT OR REPLACE INTO candles
            (market_type,symbol,timeframe,ts,open,high,low,close,volume)
            VALUES (?,?,?,?,?,?,?,?,?)''',
            [(market,symbol,timeframe,c["ts"],c["open"],c["high"],c["low"],c["close"],c.get("volume",0))
             for c in candles])

def get_candles(market, symbol, timeframe, limit=500):
    with conn() as db:
        rows = db.execute('''SELECT * FROM candles WHERE market_type=? AND symbol=? AND timeframe=?
            ORDER BY ts DESC LIMIT ?''', (market,symbol,timeframe,limit)).fetchall()
    return [dict(r) for r in reversed(rows)]

def add_signal(s):
    with conn() as db:
        cur = db.execute('''INSERT INTO signals
        (created_at,market_type,symbol,timeframe,expiry_minutes,direction,score,reasons,entry_price)
        VALUES (?,?,?,?,?,?,?,?,?)''',
        (s["created_at"],s["market_type"],s["symbol"],s["timeframe"],s["expiry_minutes"],
         s["direction"],s["score"],s["reasons"],s["entry_price"]))
        return cur.lastrowid

def recent_signals(limit=30):
    with conn() as db:
        rows = db.execute("SELECT * FROM signals ORDER BY id DESC LIMIT ?", (limit,)).fetchall()
    return [dict(r) for r in rows]
