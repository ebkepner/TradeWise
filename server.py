"""TradeWise API Server v1.0"""
import os, logging
from datetime import datetime
from typing import Optional
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from dotenv import load_dotenv

load_dotenv('/opt/tradewise/.env')
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)
scheduler = AsyncIOScheduler()
cached_regime = "BULLISH"


def detect_regime() -> str:
    try:
        import yfinance as yf
        vix   = yf.Ticker("^VIX").fast_info.get("lastPrice", 20)
        qqq   = yf.Ticker("QQQ")
        hist  = qqq.history(period="30d")
        if len(hist) < 20:
            return "UNCERTAIN"
        close = hist["Close"]
        sma20 = close.rolling(20).mean().iloc[-1]
        price = close.iloc[-1]
        delta = close.diff()
        gain  = delta.clip(lower=0).rolling(14).mean().iloc[-1]
        loss  = (-delta.clip(upper=0)).rolling(14).mean().iloc[-1]
        rsi   = 100 - (100 / (1 + gain/loss)) if loss != 0 else 50
        if vix < 18 and price > sma20 and rsi > 52:
            return "BULLISH"
        elif vix > 22 and price < sma20 and rsi < 40:
            return "BEARISH"
        else:
            return "UNCERTAIN"
    except Exception as e:
        logger.error(f"Regime error: {e}")
        return "UNCERTAIN"


async def regime_check():
    global cached_regime
    cached_regime = detect_regime()
    logger.info(f"Regime: {cached_regime}")


async def bot_scheduler():
    try:
        from bot import run_cycle
        result = run_cycle(cached_regime)
        if result.get("last_action"):
            logger.info(f"Bot: {result['last_action']}")
    except Exception as e:
        logger.error(f"Bot error: {e}")


@asynccontextmanager
async def lifespan(app: FastAPI):
    scheduler.add_job(regime_check,  "interval", minutes=15, id="regime")
    scheduler.add_job(bot_scheduler, "interval", minutes=2,  id="bot")
    scheduler.start()
    await regime_check()
    yield
    scheduler.shutdown()


app = FastAPI(title="TradeWise v1.0", lifespan=lifespan)
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])


@app.get("/api/status")
async def status():
    from bot import get_status
    s = get_status()
    s["regime"] = cached_regime
    return s


@app.get("/api/regime")
async def regime():
    return {"regime": cached_regime}


@app.post("/api/regime/refresh")
async def refresh_regime():
    global cached_regime
    cached_regime = detect_regime()
    return {"regime": cached_regime}


@app.get("/api/health")
async def health():
    return {"status": "ok", "time": datetime.now().isoformat(), "regime": cached_regime}


app.mount("/static", StaticFiles(directory="/opt/tradewise/frontend"), name="static")


@app.get("/")
async def serve_frontend():
    return FileResponse("/opt/tradewise/frontend/index.html")
