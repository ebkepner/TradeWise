# TradeWise v1.0

> Intelligent daily trading system — part of the MarketMate family

TradeWise is an algorithmic trading bot that trades TQQQ (3x leveraged Nasdaq ETF) once per day using ATR-based directional analysis. It runs on a $6/month DigitalOcean server and trades your Alpaca brokerage account automatically.

---

## How It Works

Every trading day:

1. **9:32 AM ET** — Bot checks market regime (BULLISH / BEARISH / UNCERTAIN)
2. **BULLISH** → Buys TQQQ with 95% of account equity
3. **BEARISH** → Buys SQQQ (inverse ETF)
4. **Watches price** every 2 minutes
5. **Sells** when price hits 75% of the ATR-predicted daily high
6. **Force exits** at 3:45 PM ET if target never hit
7. **Holds cash overnight** — no overnight risk

---

## Performance (Backtested Jan 2025 – May 2026)

| Regime | Win Rate | Avg/Day |
|--------|----------|---------|
| BULLISH | 74% | +0.93% |
| BEARISH | ~85% | +1.71% |
| UNCERTAIN | 90% | +2.20% |
| **Combined** | **~82%** | **+1.4%** |

> ⚠️ Past performance does not guarantee future results. You can lose money.

---

## Quick Start

**Prerequisites:**
- DigitalOcean account (~$6/month)
- Alpaca brokerage account (free)
- Smartphone with ntfy app

**Install on a fresh Ubuntu 24.04 droplet:**

```bash
curl -o install_tradewise.sh https://raw.githubusercontent.com/YOUR_USERNAME/tradewise/main/install_tradewise.sh
bash install_tradewise.sh
```

Follow the prompts. Done in ~10 minutes.

---

## New User Setup (Recommended)

Share this prompt with your friend — they paste it into [claude.ai](https://claude.ai) and Claude walks them through everything step by step:

📄 [TRADEWISE_SETUP_PROMPT.md](docs/TRADEWISE_SETUP_PROMPT.md)

---

## Documentation

- [Setup Guide](docs/SETUP_GUIDE.md) — Full written instructions
- [Setup Prompt](docs/TRADEWISE_SETUP_PROMPT.md) — Claude-guided interactive setup

---

## What's Included

```
tradewise/
├── install_tradewise.sh      ← One-click installer (run this on your server)
├── frontend/
│   └── index.html            ← Dashboard with Claude assistant
├── backend/
│   ├── bot.py                ← Core trading logic
│   └── server.py             ← FastAPI server
└── docs/
    ├── SETUP_GUIDE.md        ← Written setup instructions
    └── TRADEWISE_SETUP_PROMPT.md  ← Claude onboarding prompt
```

---

## Dashboard

After installation, open `http://YOUR_SERVER_IP` to see:

- Live bot status and current position
- Today's P&L and win/loss record
- ATR predicted high/low for today
- Built-in AI assistant (ask questions in plain English)

---

## Disclaimer

TradeWise is provided free of charge for educational and informational purposes only. It is **NOT** financial advice. Trading involves substantial risk of loss. Past performance does not guarantee future results. You are solely responsible for all trading decisions. The developer accepts no liability for any losses incurred through use of this software.

---

## Requirements

- Ubuntu 24.04 LTS (DigitalOcean droplet)
- Python 3.12+
- Alpaca live brokerage account
- Minimum recommended capital: $5,000

---

*TradeWise v1.0 — Part of the MarketMate family*
