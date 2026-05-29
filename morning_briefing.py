#!/usr/bin/env python3
"""
TradeWise Morning Briefing
Runs at 8:15 AM CT on weekdays
Sends account summary and today's targets via push notification
"""
import os, json, requests, logging
from datetime import datetime, timedelta, date
from pathlib import Path
from dotenv import load_dotenv

load_dotenv('/opt/tradewise/.env')
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

KEY     = os.getenv("ALPACA_API_KEY")
SECRET  = os.getenv("ALPACA_SECRET_KEY")
NTFY    = os.getenv("NTFY_TOPIC", "TradeWise")
NAME    = os.getenv("USER_NAME", "Trader")
HEADERS = {"APCA-API-KEY-ID": KEY, "APCA-API-SECRET-KEY": SECRET}
BROKER  = "https://api.alpaca.markets"
DATA    = "https://data.alpaca.markets"
STATE   = Path("/opt/tradewise/state/bot_state.json")


def push(title, msg, priority="default"):
    try:
        requests.post(f"https://ntfy.sh/{NTFY}",
            data=msg.encode("utf-8"),
            headers={"Title": title, "Priority": priority,
                     "Content-Type": "text/plain; charset=utf-8"},
            timeout=8)
    except Exception as e:
        logger.error(f"Push failed: {e}")


def get_account():
    try:
        r = requests.get(f"{BROKER}/v2/account", headers=HEADERS, timeout=10)
        if r.ok: return r.json()
    except: pass
    return {}


def get_tqqq_price():
    try:
        r = requests.get(f"{DATA}/v2/stocks/TQQQ/trades/latest",
                        headers=HEADERS, timeout=10)
        if r.ok: return float(r.json()["trade"]["p"])
    except: pass
    return 0.0


def get_atr_targets():
    try:
        end   = date.today().isoformat()
        start = (date.today() - timedelta(days=30)).isoformat()
        r = requests.get(f"{DATA}/v2/stocks/TQQQ/bars", headers=HEADERS,
            params={"timeframe": "1Day", "start": start+"T00:00:00Z",
                    "end": end+"T00:00:00Z", "feed": "iex", "limit": 20},
            timeout=15)
        if not r.ok: return {}
        bars = r.json().get("bars", [])
        if len(bars) < 2: return {}
        trs = []
        for i in range(1, len(bars)):
            h=float(bars[i]["h"]); l=float(bars[i]["l"]); pc=float(bars[i-1]["c"])
            trs.append(max(h-l, abs(h-pc), abs(l-pc)))
        atr14 = sum(trs[-14:]) / min(len(trs), 14)
        pc    = float(bars[-1]["c"])
        ph    = round(pc + atr14, 2)
        pl    = round(pc - atr14, 2)
        return {"prev_close": pc, "pred_high": ph, "pred_low": pl, "atr": atr14,
                "target": round(pl + (ph - pl) * 0.75, 2)}
    except: return {}


def get_bot_state():
    if STATE.exists():
        try: return json.loads(STATE.read_text())
        except: pass
    return {}


def main():
    today = datetime.now().strftime("%A %b %d")
    acct  = get_account()
    state = get_bot_state()
    tgts  = get_atr_targets()
    price = get_tqqq_price()

    equity  = float(acct.get("equity", 0))
    cash    = float(acct.get("cash", 0))
    mode    = state.get("mode", "IDLE")
    wins    = state.get("wins", 0)
    losses  = state.get("losses", 0)
    pnl     = state.get("realized_pnl", 0)
    win_rt  = wins / max(wins+losses, 1) * 100

    lines = [
        f"Good morning {NAME}! TradeWise Morning Brief",
        f"",
        f"ACCOUNT",
        f"  Equity:  ${equity:,.2f}",
        f"  Cash:    ${cash:,.2f}",
        f"  Bot:     {mode}",
        f"",
        f"PERFORMANCE",
        f"  Total P&L:  ${pnl:+,.2f}",
        f"  W/L:        {wins}/{losses} ({win_rt:.0f}% win rate)",
        f"",
        f"TODAY'S TARGETS (TQQQ)",
        f"  Current:    ${price:.2f}",
    ]
    if tgts:
        lines += [
            f"  Pred High:  ${tgts['pred_high']:.2f}",
            f"  Pred Low:   ${tgts['pred_low']:.2f}",
            f"  ATR:        ${tgts['atr']:.2f}",
            f"  Target:     ${tgts['target']:.2f}",
        ]
    lines += ["", "Bot enters at 9:32 AM ET if regime is BULLISH/BEARISH"]

    msg = "\n".join(lines)
    push(f"TradeWise Brief — {today}", msg)
    logger.info("Morning briefing sent")
    print(msg)


if __name__ == "__main__":
    main()
