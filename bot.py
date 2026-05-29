"""
TradeWise Bot v1.0
==================
BULLISH:   Buy TQQQ at open → sell at 75% of ATR predicted high → hold cash overnight
BEARISH:   Buy SQQQ at open → sell at 75% of ATR predicted drop → hold cash overnight
UNCERTAIN: Bull put spread — 3-day expiry, 50% profit close → reopen
"""
import os, json, logging, requests
from datetime import datetime, timedelta, date
from pathlib import Path
from dataclasses import dataclass, field, asdict
from typing import Optional
from enum import Enum
from dotenv import load_dotenv

load_dotenv('/opt/tradewise/.env')
logger = logging.getLogger(__name__)

KEY     = os.getenv("ALPACA_API_KEY")
SECRET  = os.getenv("ALPACA_SECRET_KEY")
HEADERS = {"APCA-API-KEY-ID": KEY, "APCA-API-SECRET-KEY": SECRET}
BROKER  = "https://api.alpaca.markets"
DATA    = "https://data.alpaca.markets"
NTFY    = os.getenv("NTFY_TOPIC", "TradeWise")

TQQQ         = "TQQQ"
SQQQ         = "SQQQ"
CAPITAL_USE  = 0.95
TARGET_PCT   = 0.75
GAP_LIMIT    = 0.03
ATR_PERIOD   = 14
STATE_FILE   = Path("/opt/tradewise/state/bot_state.json")


class Mode(str, Enum):
    IDLE    = "IDLE"
    BULLISH = "BULLISH"
    BEARISH = "BEARISH"
    EXITING = "EXITING"


@dataclass
class BotState:
    mode:             Mode  = Mode.IDLE
    regime:           str   = "UNCERTAIN"
    symbol:           str   = ""
    shares:           int   = 0
    entry_price:      float = 0.0
    entry_date:       str   = ""
    target_price:     float = 0.0
    pred_high:        float = 0.0
    pred_low:         float = 0.0
    atr:              float = 0.0
    realized_pnl:     float = 0.0
    cycle_count:      int   = 0
    wins:             int   = 0
    losses:           int   = 0
    last_action:      str   = ""
    last_action_time: str   = ""
    last_error:       str   = ""
    history:          list  = field(default_factory=list)

    def log(self, action: str):
        self.last_action      = action
        self.last_action_time = datetime.now().isoformat()
        self.history.append({"time": self.last_action_time, "mode": self.mode, "action": action})
        self.history = self.history[-30:]
        logger.info(f"[{self.mode}] {action}")

    def save(self):
        d = asdict(self)
        d["mode"] = self.mode.value
        STATE_FILE.write_text(json.dumps(d, indent=2))

    @classmethod
    def load(cls) -> "BotState":
        if STATE_FILE.exists():
            try:
                d = json.loads(STATE_FILE.read_text())
                d["mode"] = Mode(d.get("mode", "IDLE"))
                return cls(**d)
            except Exception as e:
                logger.error(f"State load: {e}")
        return cls()


def push(title: str, msg: str, priority: str = "default"):
    try:
        requests.post(f"https://ntfy.sh/{NTFY}",
            data=msg.encode("utf-8"),
            headers={"Title": title.encode("ascii","ignore").decode(),
                     "Priority": priority,
                     "Content-Type": "text/plain; charset=utf-8"},
            timeout=8)
    except Exception as e:
        logger.error(f"Push failed: {e}")


def get_account() -> dict:
    r = requests.get(f"{BROKER}/v2/account", headers=HEADERS, timeout=15)
    r.raise_for_status()
    return r.json()


def get_price(symbol: str) -> float:
    try:
        r = requests.get(f"{DATA}/v2/stocks/{symbol}/trades/latest",
                        headers=HEADERS, timeout=10)
        if r.ok:
            return float(r.json()["trade"]["p"])
    except:
        pass
    return 0.0


def get_atr_and_targets() -> dict:
    try:
        end   = date.today().isoformat()
        start = (date.today() - timedelta(days=30)).isoformat()
        r = requests.get(f"{DATA}/v2/stocks/TQQQ/bars", headers=HEADERS,
            params={"timeframe": "1Day", "start": start + "T00:00:00Z",
                    "end": end + "T00:00:00Z", "feed": "iex", "limit": 20},
            timeout=15)
        if not r.ok:
            return {}
        bars = r.json().get("bars", [])
        if len(bars) < 2:
            return {}
        trs = []
        for i in range(1, len(bars)):
            h = float(bars[i]["h"])
            l = float(bars[i]["l"])
            pc = float(bars[i-1]["c"])
            trs.append(max(h-l, abs(h-pc), abs(l-pc)))
        atr14      = sum(trs[-ATR_PERIOD:]) / min(len(trs), ATR_PERIOD)
        prev_close = float(bars[-1]["c"])
        pred_high  = round(prev_close + atr14, 2)
        pred_low   = round(prev_close - atr14, 2)
        target_long  = round(pred_low + (pred_high - pred_low) * TARGET_PCT, 2)
        target_short = round(pred_high - (pred_high - pred_low) * TARGET_PCT, 2)
        return {"atr": atr14, "prev_close": prev_close,
                "pred_high": pred_high, "pred_low": pred_low,
                "target_long": target_long, "target_short": target_short}
    except Exception as e:
        logger.error(f"ATR error: {e}")
        return {}


def place_order(symbol: str, qty: int, side: str) -> Optional[dict]:
    body = {"symbol": symbol, "qty": str(qty), "side": side,
            "type": "market", "time_in_force": "day"}
    try:
        r = requests.post(f"{BROKER}/v2/orders", headers=HEADERS, json=body, timeout=15)
        if r.status_code in (200, 201):
            return r.json()
        logger.error(f"Order failed: {r.status_code} {r.text[:150]}")
    except Exception as e:
        logger.error(f"Order error: {e}")
    return None


def close_position(symbol: str) -> bool:
    try:
        r = requests.delete(f"{BROKER}/v2/positions/{symbol}", headers=HEADERS, timeout=15)
        return r.status_code in (200, 201, 204)
    except:
        return False


def get_position_qty(symbol: str) -> int:
    try:
        r = requests.get(f"{BROKER}/v2/positions/{symbol}", headers=HEADERS, timeout=10)
        if r.ok:
            return int(float(r.json()["qty"]))
    except:
        pass
    return 0


def market_minutes_et() -> int:
    now_et = datetime.utcnow() - timedelta(hours=4)
    return now_et.hour * 60 + now_et.minute


def is_market_hours() -> bool:
    m = market_minutes_et()
    return 9*60+30 <= m <= 15*60+55


def is_past_entry_time() -> bool:
    return market_minutes_et() >= 9*60+32


def is_eod() -> bool:
    return market_minutes_et() >= 15*60+45


def is_weekend() -> bool:
    return date.today().weekday() >= 5


def enter_trade(state: BotState, regime: str) -> BotState:
    symbol  = TQQQ if regime == "BULLISH" else SQQQ
    targets = get_atr_and_targets()
    if not targets:
        state.last_error = "Cannot calculate ATR targets"
        return state

    price      = get_price(symbol)
    tqqq_price = get_price(TQQQ) if symbol == SQQQ else price

    if price == 0 or tqqq_price == 0:
        state.last_error = "Cannot get price"
        return state

    # Gap down protection
    gap_pct = (tqqq_price - targets["prev_close"]) / targets["prev_close"]
    if regime == "BULLISH" and gap_pct < -GAP_LIMIT:
        msg = f"Gap down {gap_pct:.1%} — skipping today"
        push("Skipping Today", msg, "high")
        state.last_error = msg
        return state

    target = targets["target_long"] if regime == "BULLISH" else targets["target_short"]

    # Recalculate target if price already above it
    if regime == "BULLISH" and tqqq_price >= target:
        pred_high = targets["pred_high"]
        if tqqq_price < pred_high:
            target = round(tqqq_price + (pred_high - tqqq_price) * TARGET_PCT, 2)
        else:
            state.last_error = "Price above pred high — skipping today"
            return state

    acct   = get_account()
    equity = float(acct.get("equity", 0))
    shares = max(1, int(equity * CAPITAL_USE / price))

    order = place_order(symbol, shares, "buy")
    if not order:
        state.last_error = "Buy order failed"
        return state

    state.mode         = Mode.BULLISH if regime == "BULLISH" else Mode.BEARISH
    state.symbol       = symbol
    state.shares       = shares
    state.entry_price  = price
    state.entry_date   = date.today().isoformat()
    state.target_price = target
    state.pred_high    = targets["pred_high"]
    state.pred_low     = targets["pred_low"]
    state.atr          = targets["atr"]
    state.last_error   = ""

    action = f"Bought {shares}x {symbol} @ ${price:.2f} | Target=${target:.2f}"
    state.log(action)
    push(f"{regime}: Bought {symbol} @ ${price:.2f}",
         f"{action}\nPred High: ${targets['pred_high']:.2f}\nATR: ${targets['atr']:.2f}")
    return state


def check_exit(state: BotState) -> BotState:
    if state.mode not in (Mode.BULLISH, Mode.BEARISH):
        return state

    price      = get_price(state.symbol)
    tqqq_price = get_price(TQQQ) if state.mode == Mode.BEARISH else price
    if price == 0:
        return state

    target_hit  = False
    exit_reason = ""

    if state.mode == Mode.BULLISH and price >= state.target_price:
        target_hit  = True
        exit_reason = f"TARGET HIT: {price:.2f} >= {state.target_price:.2f}"
    elif state.mode == Mode.BEARISH and tqqq_price <= state.target_price:
        target_hit  = True
        exit_reason = f"TARGET HIT: TQQQ {tqqq_price:.2f} <= {state.target_price:.2f}"
    elif is_eod():
        exit_reason = f"EOD EXIT @ {price:.2f}"
        target_hit  = True

    if not target_hit:
        return state

    qty = get_position_qty(state.symbol)
    if qty > 0:
        if not close_position(state.symbol):
            place_order(state.symbol, qty, "sell")

    pnl_pct     = (price - state.entry_price) / state.entry_price * 100
    pnl_dollars = (price - state.entry_price) * state.shares
    state.realized_pnl += pnl_dollars
    state.cycle_count  += 1
    if pnl_dollars > 0:
        state.wins   += 1
    else:
        state.losses += 1

    action = f"Sold {state.shares}x {state.symbol} @ ${price:.2f} | P&L: {pnl_pct:+.2f}% (${pnl_dollars:+,.0f})"
    state.log(action)
    push(
        f"Exit: {pnl_pct:+.1f}% (${pnl_dollars:+,.0f})",
        f"{action}\nReason: {exit_reason}\nTotal P&L: ${state.realized_pnl:+,.0f}",
        "default" if pnl_dollars > 0 else "high"
    )

    state.mode         = Mode.IDLE
    state.symbol       = ""
    state.shares       = 0
    state.entry_price  = 0.0
    state.target_price = 0.0
    return state


def run_cycle(regime: str = "UNCERTAIN") -> dict:
    if is_weekend() or not is_market_hours():
        return {"status": "market_closed"}

    state = BotState.load()
    state.regime = regime

    try:
        if state.mode in (Mode.BULLISH, Mode.BEARISH):
            state = check_exit(state)

        if state.mode == Mode.IDLE and is_past_entry_time():
            if regime in ("BULLISH", "BEARISH"):
                if state.entry_date != date.today().isoformat():
                    state = enter_trade(state, regime)
    except Exception as e:
        logger.error(f"Cycle error: {e}")
        state.last_error = str(e)

    state.save()
    return {
        "status":       "ok",
        "mode":         state.mode,
        "regime":       regime,
        "symbol":       state.symbol,
        "shares":       state.shares,
        "entry_price":  state.entry_price,
        "target_price": state.target_price,
        "realized_pnl": state.realized_pnl,
        "wins":         state.wins,
        "losses":       state.losses,
        "last_action":  state.last_action,
        "last_error":   state.last_error,
    }


def get_status() -> dict:
    state   = BotState.load()
    price   = get_price(state.symbol) if state.symbol else get_price(TQQQ)
    targets = get_atr_and_targets()
    unrealized = (price - state.entry_price) * state.shares if state.shares > 0 else 0
    win_rate   = state.wins / max(state.wins + state.losses, 1) * 100
    return {
        "mode":             state.mode,
        "regime":           state.regime,
        "symbol":           state.symbol,
        "shares":           state.shares,
        "entry_price":      state.entry_price,
        "current_price":    price,
        "target_price":     state.target_price,
        "pred_high":        state.pred_high,
        "pred_low":         state.pred_low,
        "atr":              state.atr,
        "unrealized":       unrealized,
        "realized_pnl":     state.realized_pnl,
        "cycle_count":      state.cycle_count,
        "wins":             state.wins,
        "losses":           state.losses,
        "win_rate":         win_rate,
        "last_action":      state.last_action,
        "last_action_time": state.last_action_time,
        "last_error":       state.last_error,
        "history":          state.history[-15:],
        "targets":          targets,
    }
