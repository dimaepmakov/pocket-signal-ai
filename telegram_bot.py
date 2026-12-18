import asyncio
from telegram import Update, WebAppInfo, MenuButtonWebApp
from telegram.ext import Application, CommandHandler, ContextTypes
from .config import BOT_TOKEN, PUBLIC_BASE_URL
from .db import recent_signals, get_candles, add_signal
from .engine import analyze
from .config import MIN_SIGNAL_SCORE
import time

async def start(update:Update, context:ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "Pocket Signal AI is running in research mode. Signals are analytical estimates, not guarantees.",
        reply_markup=None)
    try:
        await context.bot.set_chat_menu_button(chat_id=update.effective_chat.id,
            menu_button=MenuButtonWebApp("Open dashboard",WebAppInfo(url=PUBLIC_BASE_URL)))
    except Exception:
        pass

async def signals(update:Update, context:ContextTypes.DEFAULT_TYPE):
    rows=recent_signals(10)
    if not rows:
        await update.message.reply_text("No signals yet. Connect a candle feed first.")
        return
    lines=[]
    for r in rows:
        lines.append(f'{r["symbol"]} {r["market_type"].upper()} · {r["timeframe"]} · {r["expiry_minutes"]}m\n'
                     f'{r["direction"]} · score {r["score"]}/100 · {r["status"]}')
    await update.message.reply_text("\n\n".join(lines))

async def scan(update:Update, context:ContextTypes.DEFAULT_TYPE):
    # /scan EURUSD forex 1m 1
    args=context.args or []
    symbol=(args[0] if len(args)>0 else "EURUSD").upper()
    market=(args[1].lower() if len(args)>1 else "forex")
    timeframe=(args[2].lower() if len(args)>2 else "1m")
    expiry=int(args[3]) if len(args)>3 and args[3].isdigit() else 1
    if market not in ("forex","otc") or timeframe not in ("1m","3m","5m") or expiry not in (1,3,5):
        await update.message.reply_text("Usage: /scan EURUSD forex 1m 1\nMarkets: forex/otc; timeframe: 1m/3m/5m; expiry: 1/3/5")
        return
    candles=get_candles(market,symbol,timeframe,500)
    result=analyze(candles,MIN_SIGNAL_SCORE)
    if result["direction"]!="NO TRADE":
        add_signal({"created_at":int(time.time()),"market_type":market,"symbol":symbol,"timeframe":timeframe,
                    "expiry_minutes":expiry,"direction":result["direction"],"score":result["score"],
                    "reasons":"; ".join(result["reasons"]),"entry_price":result["metrics"]["last_close"]})
    reasons="\n".join("• "+x for x in result["reasons"])
    await update.message.reply_text(f"{symbol} {market.upper()} · {timeframe} · expiry {expiry}m\n"
        f"Decision: {result['direction']}\nAgreement score: {result['score']}/100\n\n{reasons}\n\n"
        "Score is not a calibrated win probability. Research/paper mode only.")

async def help_cmd(update:Update, context:ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text("/start — open dashboard\n/signals — recent signals\n/scan EURUSD forex 1m 1 — analyze\n/help — help")

def main():
    if not BOT_TOKEN:
        raise SystemExit("Set TELEGRAM_BOT_TOKEN in .env")
    app=Application.builder().token(BOT_TOKEN).build()
    app.add_handler(CommandHandler("start",start))
    app.add_handler(CommandHandler("signals",signals))
    app.add_handler(CommandHandler("scan",scan))
    app.add_handler(CommandHandler("help",help_cmd))
    app.run_polling()

if __name__=="__main__": main()
