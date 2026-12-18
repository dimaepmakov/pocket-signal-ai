# Pocket Signal AI — MVP v1.0

Research-only Telegram bot + Mini App for technical analysis of FX candles.
It does **not** place trades and does not promise profitable or accurate signals.

## Included
- FastAPI backend with SQLite storage
- Multi-indicator scoring: EMA trend, RSI, MACD, candle momentum, volatility filter
- CALL / PUT / NO TRADE decisions for 1m, 3m, 5m horizons
- Telegram bot commands: `/start`, `/signals`, `/help`
- Mini App dashboard (dark UI)
- Candle ingestion API for a licensed/authorized data adapter
- OTC kept separate and disabled until a genuine OTC feed is configured

## Important data limitation
Pocket Option OTC prices are platform-specific. Do not substitute ordinary FX prices for OTC.
This MVP intentionally refuses to analyze OTC unless candles are explicitly ingested with
`market_type="otc"` from a source you are authorized to use. It does not scrape Pocket Option
or bypass platform controls. Check the platform's terms and applicable laws before connecting
any data source.

## Run locally
1. Install Python 3.11+
2. `python -m venv .venv`
3. Activate the environment
4. `pip install -r requirements.txt`
5. Copy `.env.example` to `.env` and set `TELEGRAM_BOT_TOKEN` if you want Telegram.
6. `uvicorn app.main:app --reload`
7. Open `http://127.0.0.1:8000`

## Ingest candles
POST `/api/candles` with an `X-API-Key` matching `INGEST_API_KEY`.

Example:
```bash
curl -X POST http://127.0.0.1:8000/api/candles \
  -H 'Content-Type: application/json' \
  -H 'X-API-Key: change-me' \
  -d '{
    "symbol":"EURUSD",
    "market_type":"forex",
    "timeframe":"1m",
    "candles":[
      {"ts":1734500000,"open":1.0500,"high":1.0508,"low":1.0498,"close":1.0506,"volume":100},
      {"ts":1734500060,"open":1.0506,"high":1.0510,"low":1.0502,"close":1.0509,"volume":120}
    ]
  }'
```
Send at least 60 sequential candles for meaningful indicator values. Timestamps are Unix seconds.
The endpoint upserts candles by market, symbol, timeframe and timestamp.

## Telegram Mini App
Set `PUBLIC_BASE_URL` to your publicly reachable HTTPS URL, then set the same URL as the bot's
Menu Button / Web App URL with BotFather. The app is served at `/`.

## Telegram bot
Set `TELEGRAM_BOT_TOKEN` and `PUBLIC_BASE_URL`, then run:
`python -m app.telegram_bot`

## MVP limitations / next steps
- The bundled app does not include a market-data vendor. You must connect an authorized feed.
- OTC ingestion is a separate dataset; no OTC signal appears until it exists.
- Signal score is a heuristic confidence score, **not** a calibrated probability.
- No live performance claim. Run walk-forward testing and paper-trading before relying on output.
- Add a proper user system, rate limits, production database, monitoring, and feed health checks before public deployment.
