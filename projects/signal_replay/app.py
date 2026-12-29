from collections import deque
from datetime import datetime, timedelta, timezone
from lab.core import InputError, positive, timestamp, words

TITLE = "Signal Replay"
SUMMARY = "Replay a moving-average signal over historical bars with next-bar exposure and explicit transaction costs."
FIELDS = ("symbol", "timestamp", "close_micros")
HELP = "backtest SYMBOL lookback fee_bps"
DEMO = ["backtest COPPER 3 5"]


def ingest(db,row):
    vals = (row["symbol"].upper(),timestamp(row["timestamp"]),positive(row["close_micros"], 10**12-1))
    old = db.execute("SELECT close_micros FROM bars WHERE symbol=? AND ts=?", vals[:2]).fetchone()
    if old and old[0] != vals[2]:
        raise InputError("Conflicting price at the same timestamp")
    return bool(db.execute("INSERT OR IGNORE INTO bars VALUES(?,?,?)", vals).rowcount)


def seed(db):
    start = datetime(2026,1,1,tzinfo=timezone.utc)
    for i,p in enumerate((10,10,10,12,11,9,10,12,9)):
        ingest(db, dict(zip(FIELDS,("COPPER",(start+timedelta(days=i)).isoformat(),p*1000000))))


def replay(prices, window, fee_bps):
    history = deque()
    total = trades = count = position = 0
    equity = peak = 1.0
    drawdown = 0.0
    prior = None
    cost = fee_bps/10000
    for price in prices:
        if prior is not None and position:
            equity *= price/prior
        history.append(price)
        total += price
        if len(history) > window:
            total -= history.popleft()
        target = int(len(history) == window and price * window > total)
        if position != target:
            trades += 1
            equity *= 1-cost
            position = target
        peak = max(peak,equity)
        drawdown = max(drawdown,1-equity/peak)
        prior = price
        count += 1
    return count, trades, equity, drawdown


def report(db,text):
    match words(text):
        case ["backtest",symbol,window,fee]:
            n = positive(window,10000)
            fee = 0 if fee == "0" else positive(fee,1000)
            rows = db.execute("SELECT close_micros FROM bars WHERE symbol=? ORDER BY ts",(symbol.upper(),))
            bars, trades, equity, dd = replay((r[0] for r in rows),n,fee)
            if bars < n:
                return f"Insufficient history: {bars} bars for lookback {n}."
            return f"Bars={bars} Trades={trades} Equity={equity:.6f} MaxDrawdown={dd:.4%}"
        case _:
            return HELP
