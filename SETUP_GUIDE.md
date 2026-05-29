# TradeWise v1.0 — Setup Guide

Welcome to TradeWise. This guide walks you through everything you need to get your trading bot running on your own server.

**Time required:** About 30 minutes  
**Technical level:** Beginner-friendly  
**Cost:** ~$6/month (DigitalOcean server)

---

## What TradeWise Does

TradeWise is an algorithmic trading bot that trades TQQQ (a 3x leveraged Nasdaq ETF) once per day:

1. Every morning at 9:32 AM ET, it buys shares using most of your account balance
2. It watches the price and sells when it hits a calculated target (usually within 1-4 hours)
3. It holds cash overnight and repeats the next day

On bullish market days it buys TQQQ. On bearish days it buys SQQQ (the inverse). On uncertain days it uses options spreads to collect premium.

**Important:** This is not financial advice. Trading involves risk. You can lose money. Start with an amount you can afford to lose.

---

## Step 1 — Create a DigitalOcean Account

1. Go to **digitalocean.com**
2. Sign up for an account
3. Add a payment method (credit card)
4. You get $200 in free credits when you sign up with most referral links

---

## Step 2 — Create a Droplet

A "droplet" is a small server in the cloud that runs your bot 24/7.

1. Click **Create → Droplets**
2. Choose these settings:
   - **Region:** New York (closest to US markets)
   - **OS:** Ubuntu 24.04 LTS
   - **Size:** Basic → Regular → **$6/month** (1GB RAM, 1 CPU)
   - **Authentication:** Password (choose a strong password)
3. Click **Create Droplet**
4. Wait 30 seconds, then copy your droplet's IP address

---

## Step 3 — Create an Alpaca Account

Alpaca is the brokerage that TradeWise uses to trade.

1. Go to **alpaca.markets**
2. Click **Sign Up**
3. Complete the application (takes 5-10 minutes)
4. Fund your account via bank transfer
   - Minimum recommended: **$5,000**
   - More capital = more potential return
5. Once funded, go to **API → Generate Keys**
6. Copy your **API Key** and **Secret Key** — you'll need these during setup

---

## Step 4 — Set Up Phone Notifications (Recommended)

TradeWise sends alerts to your phone when it buys or sells.

1. Download the **ntfy** app on your iPhone or Android
2. You'll create a custom topic name during installation
3. Subscribe to that topic in the app
4. You'll get push notifications for every trade

---

## Step 5 — Install TradeWise

1. Open **Terminal** on your Mac, or **PowerShell** on Windows
2. Connect to your server:
   ```
   ssh root@YOUR_SERVER_IP
   ```
   Enter your password when prompted.

3. Run the installer:
   ```
   bash install_tradewise.sh
   ```

4. Answer the questions:
   - Your Alpaca API key and secret
   - Your email address
   - Your name
   - Your starting capital amount
   - Your ntfy topic name

5. Wait 5-10 minutes for installation to complete

6. Open your browser and go to: `http://YOUR_SERVER_IP`

---

## Step 6 — Verify Everything Works

After installation, check:

1. **Dashboard loads** at `http://YOUR_SERVER_IP`
2. **Bot status** shows "IDLE" (it will trade tomorrow morning)
3. **ntfy notifications** — the installer sends a test notification

If anything looks wrong, the TradeWise Assistant in the dashboard can help you troubleshoot.

---

## What to Expect

**First trading day:**
- 9:32 AM ET — bot buys TQQQ (or SQQQ depending on market direction)
- You get a push notification: "BULLISH: Bought 52x TQQQ @ $84.50"
- Later that day — bot sells when target hits
- You get a push notification: "Exit: +1.2% (+$525)"

**Typical results (based on backtesting):**
- Win rate: ~75% of trading days
- Average gain on winning days: ~1.5-2%
- Average loss on losing days: ~0.5-1%
- The bot force-exits every day at 3:45 PM ET regardless

**Important notes:**
- The bot trades ONCE per day and holds cash overnight
- It will NOT make money every day
- Some weeks will be negative
- Do not judge results after just a few days

---

## Using the TradeWise Assistant

The dashboard has a built-in AI assistant (powered by Claude) that can answer your questions:

- "Why did the bot just sell?"
- "What does BULLISH regime mean?"
- "Is today a good day to trade?"
- "How do I know if the bot is working?"

Just type your question and press Enter.

---

## Managing Your Bot

**View logs:**
```
journalctl -u tradewise -f
```

**Restart the bot:**
```
systemctl restart tradewise
```

**Check status from command line:**
```
curl http://localhost:8080/api/status
```

**Stop the bot:**
```
systemctl stop tradewise
```

---

## Common Questions

**Q: The bot didn't trade today. Is something wrong?**  
A: Check the dashboard. If it says "Already traded today" or "Market closed" that's normal. The bot only trades once per day during market hours.

**Q: The bot is showing a loss. Should I stop it?**  
A: Losing days are normal. The strategy has a ~75% win rate which means roughly 1 in 4 days will be a loss. Judge performance over weeks, not individual days.

**Q: How much money should I start with?**  
A: The minimum meaningful amount is around $5,000. With $10,000 you'd expect $50-200 on a typical trading day. With $50,000 you'd expect $250-1,000 per day.

**Q: Is my money safe?**  
A: Your money is held at Alpaca, a regulated broker. The bot only has permission to trade — it cannot withdraw your money. Your funds are protected by SIPC up to $500,000.

**Q: Can I run this on multiple accounts?**  
A: The installer sets up one account. Running multiple accounts requires manual configuration.

---

## Disclaimer

TradeWise is provided free of charge for educational and informational purposes. It is NOT financial advice. Past performance does not guarantee future results. Trading involves substantial risk of loss. You are solely responsible for all trading decisions and outcomes. The developer accepts no liability for any losses incurred through the use of this software.

---

*TradeWise v1.0 — Part of the MarketMate family of trading tools*
