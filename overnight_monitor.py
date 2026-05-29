#!/usr/bin/env python3
"""
TradeWise Overnight Monitor
Runs every 30 minutes after market close
Watches TQQQ after-hours and sends alerts if significant moves detected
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
HEADERS = {"APCA-API-KEY-ID": KEY, "APCA-API-SECRET-KEY": SECRET}
DATA    = "https://data.alpaca.markets"
STATE   = Path("/opt/tradewise/state/overnight_state.json")

MOVE_THRESHOLD = 0.02  # Alert if TQQQ moves >2% after hours


def push(title, msg, priority="default"):
    try:
        requests.post(f"https://ntfy.sh/{NTFY}",
            data=msg.encode("utf-8"),
            headers={"Title": title, "Priority": priority,
                     "Content-Type": "text/plain; charset=utf-8"},
            timeout=8)
    except: pass


def get_tqqq_price():
    try:
        r = requests.get(f"{DATA}/v2/stocks/TQQQ/trades/latest",
                        headers=HEADERS, timeout=10)
        if r.ok: return float(r.json()["trade"]["p"])
    except: pass
    return 0.0


def get_daily_close():
    try:
        today = date.today().isoformat()
        yest  = (date.today() - timedelta(days=1)).isoformat()
        r = requests.get(f"{DATA}/v2/stocks/TQQQ/bars", headers=HEADERS,
            params={"timeframe":"1Day","start":yest+"T00:00:00Z",
                    "end":today+"T23:59:59Z","feed":"iex","limit":2},
            timeout=10)
        if r.ok:
            bars = r.json().get("bars",[])
            if bars: return float(bars[-1]["c"])
    except: pass
    return 0.0


def load_state():
    if STATE.exists():
        try: return json.loads(STATE.read_text())
        except: pass
    return {"last_close": 0.0, "last_alert_price": 0.0, "alerts_sent": 0}


def save_state(s):
    STATE.write_text(json.dumps(s, indent=2))


def main():
    now = datetime.now()
    # Only run after market close (4 PM ET) and before 11 PM
    hour_et = (now - timedelta(hours=4)).hour
    if not (16 <= hour_et <= 23):
        logger.info("Outside overnight monitor hours — skipping")
        return

    state = load_state()
    price = get_tqqq_price()
    close = get_daily_close() or state.get("last_close", 0)

    if close == 0 or price == 0:
        logger.warning("Could not get price data")
        return

    state["last_close"] = close
    move_pct = (price - close) / close

    logger.info(f"TQQQ after-hours: ${price:.2f} ({move_pct:+.1%} from close ${close:.2f})")

    if abs(move_pct) >= MOVE_THRESHOLD:
        last_alert = state.get("last_alert_price", 0)
        if abs(price - last_alert) / max(price, 0.01) > 0.005:  # Don't repeat same alert
            direction = "UP" if move_pct > 0 else "DOWN"
            msg = (f"TQQQ after-hours move: {move_pct:+.1%}\n"
                   f"Close: ${close:.2f} → Now: ${price:.2f}\n\n"
                   f"{'Tomorrow looks BULLISH — bot will buy TQQQ at open' if move_pct > 0 else 'Tomorrow may be BEARISH — bot may buy SQQQ at open'}\n"
                   f"Check dashboard for latest regime signal.")
            push(f"⚡ TQQQ After-Hours {direction} {move_pct:+.1%}", msg,
                 "high" if abs(move_pct) > 0.04 else "default")
            state["last_alert_price"] = price
            state["alerts_sent"] = state.get("alerts_sent", 0) + 1
            logger.info(f"Alert sent: TQQQ {move_pct:+.1%}")

    save_state(state)


if __name__ == "__main__":
    main()
