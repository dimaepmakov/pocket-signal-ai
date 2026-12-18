import json, time
from fastapi import FastAPI, HTTPException, Header
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field
from typing import Literal
from .config import INGEST_API_KEY, MIN_SIGNAL_SCORE
from .db import init_db, save_candles, get_candles, add_signal, recent_signals
from .engine import analyze

app=FastAPI(title="Pocket Signal AI", version="1.0.0")
app.mount("/static", StaticFiles(directory="app/static"), name="static")

class Candle(BaseModel):
    ts:int
    open:float
    high:float
    low:float
    close:float
    volume:float=0

class CandleBatch(BaseModel):
    symbol:str=Field(min_length=3,max_length=20)
    market_type:Literal["forex","otc"]
    timeframe:Literal["1m","3m","5m"]
    candles:list[Candle]

@app.on_event("startup")
def startup(): init_db()

@app.get("/", response_class=HTMLResponse)
def home():
    with open("app/static/index.html",encoding="utf-8") as f: return f.read()

@app.get("/api/status")
def status():
    return {"name":"Pocket Signal AI","version":"1.0.0","mode":"paper/research",
            "markets":{"forex":"awaiting authorized feed","otc":"separate feed required"},
            "expiries":[1,3,5],"execution":"disabled"}

@app.post("/api/candles")
def ingest(batch:CandleBatch, x_api_key:str=Header(default="")):
    if x_api_key != INGEST_API_KEY: raise HTTPException(401,"Invalid API key")
    if len(batch.candles)>2000: raise HTTPException(413,"Maximum 2000 candles per batch")
    for c in batch.candles:
        if c.high < max(c.open,c.close,c.low) or c.low > min(c.open,c.close,c.high):
            raise HTTPException(400,"Invalid OHLC candle")
    save_candles(batch.market_type,batch.symbol.upper(),batch.timeframe,[c.model_dump() for c in batch.candles])
    return {"saved":len(batch.candles),"market_type":batch.market_type,"symbol":batch.symbol.upper()}

@app.get("/api/analyze")
def run_analysis(symbol:str="EURUSD",market_type:Literal["forex","otc"]="forex",timeframe:Literal["1m","3m","5m"]="1m",expiry:int=1):
    if expiry not in (1,3,5): raise HTTPException(400,"Expiry must be 1, 3 or 5 minutes")
    candles=get_candles(market_type,symbol.upper(),timeframe,500)
    if not candles: return {"direction":"NO TRADE","score":0,"reasons":["No candles received for this market/symbol/timeframe"],"candle_count":0}
    result=analyze(candles,MIN_SIGNAL_SCORE)
    result.update({"symbol":symbol.upper(),"market_type":market_type,"timeframe":timeframe,
                   "expiry_minutes":expiry,"candle_count":len(candles),"created_at":int(time.time())})
    if result["direction"]!="NO TRADE":
        result["id"]=add_signal({"created_at":result["created_at"],"market_type":market_type,
          "symbol":symbol.upper(),"timeframe":timeframe,"expiry_minutes":expiry,
          "direction":result["direction"],"score":result["score"],
          "reasons":"; ".join(result["reasons"]),"entry_price":result["metrics"]["last_close"]})
    return result

@app.get("/api/signals")
def signals(limit:int=30): return recent_signals(max(1,min(limit,100)))

@app.get("/api/summary")
def summary():
    rows=recent_signals(1000)
    settled=[r for r in rows if r["outcome"] in ("WIN","LOSS","DRAW")]
    wins=sum(r["outcome"]=="WIN" for r in settled)
    return {"total_signals":len(rows),"settled":len(settled),"wins":wins,
            "losses":sum(r["outcome"]=="LOSS" for r in settled),
            "win_rate":round(100*wins/len(settled),1) if settled else None,
            "note":"No performance claim until outcomes are independently settled."}
