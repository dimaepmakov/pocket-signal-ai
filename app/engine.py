from math import isnan

def ema(values, period):
    if len(values) < period: return None
    alpha = 2 / (period + 1)
    value = sum(values[:period]) / period
    for x in values[period:]:
        value = alpha * x + (1-alpha) * value
    return value

def rsi(values, period=14):
    if len(values) <= period: return None
    gains, losses = [], []
    for a,b in zip(values[-period-1:-1], values[-period:]):
        gains.append(max(b-a,0)); losses.append(max(a-b,0))
    avg_gain = sum(gains)/period
    avg_loss = sum(losses)/period
    if avg_loss == 0: return 100.0
    return 100 - (100/(1 + avg_gain/avg_loss))

def macd_hist(values):
    fast, slow = ema(values,12), ema(values,26)
    if fast is None or slow is None: return None
    # Signal-line approximation on MACD history
    macds=[]
    for i in range(26, len(values)+1):
        f=ema(values[:i],12); s=ema(values[:i],26)
        if f is not None and s is not None: macds.append(f-s)
    sig=ema(macds,9)
    return (fast-slow)-sig if sig is not None else None

def analyze(candles, min_score=68):
    if len(candles) < 60:
        return {"direction":"NO TRADE","score":0,"reasons":["Need at least 60 candles"],"metrics":{}}
    closes=[float(c["close"]) for c in candles]
    highs=[float(c["high"]) for c in candles]
    lows=[float(c["low"]) for c in candles]
    e20,e50,e200=ema(closes,20),ema(closes,50),ema(closes,200)
    rv=rsi(closes)
    mh=macd_hist(closes)
    recent_range=(max(highs[-14:])-min(lows[-14:])) or 1e-12
    avg_range=sum(h-l for h,l in zip(highs[-14:],lows[-14:]))/14
    last_range=highs[-1]-lows[-1]
    score_call=0; score_put=0; reasons=[]
    if e20 and e50 and e20>e50: score_call+=22; reasons.append("EMA20 above EMA50")
    elif e20 and e50 and e20<e50: score_put+=22; reasons.append("EMA20 below EMA50")
    if e50 and e200 and e50>e200: score_call+=18; reasons.append("Medium-term trend bullish")
    elif e50 and e200 and e50<e200: score_put+=18; reasons.append("Medium-term trend bearish")
    if rv is not None:
        if 52 <= rv <= 68: score_call+=14; reasons.append("RSI supports bullish momentum")
        elif 32 <= rv <= 48: score_put+=14; reasons.append("RSI supports bearish momentum")
        elif rv > 75 or rv < 25: reasons.append("RSI extreme: momentum entry filtered")
    if mh is not None:
        if mh>0: score_call+=18; reasons.append("MACD histogram positive")
        elif mh<0: score_put+=18; reasons.append("MACD histogram negative")
    if closes[-1]>closes[-2]: score_call+=10; reasons.append("Last close advanced")
    elif closes[-1]<closes[-2]: score_put+=10; reasons.append("Last close declined")
    if last_range > avg_range*2.2:
        score_call=max(0,score_call-15); score_put=max(0,score_put-15)
        reasons.append("Large candle: volatility spike filter")
    # Penalize conflicting directional evidence.
    direction="NO TRADE"; score=max(score_call,score_put)
    if abs(score_call-score_put)>=22 and score>=min_score:
        direction="CALL" if score_call>score_put else "PUT"
        score=min(95,score)
    else:
        reasons.append("Insufficient directional agreement")
    return {"direction":direction,"score":int(score),"reasons":reasons,
            "metrics":{"rsi":round(rv,2) if rv is not None else None,
                       "ema20":e20,"ema50":e50,"ema200":e200,"macd_hist":mh,
                       "last_close":closes[-1],"avg_range":avg_range,
                       "recent_range":recent_range}}
