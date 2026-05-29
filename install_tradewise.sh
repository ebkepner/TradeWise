#!/bin/bash
# ============================================================
#  TradeWise v1.0 — One-Click Installer
#  For DigitalOcean Ubuntu 24.04 droplets only
#
#  Usage:
#  curl -o install_tradewise.sh https://raw.githubusercontent.com/YOUR_USERNAME/tradewise/main/install_tradewise.sh
#  bash install_tradewise.sh
# ============================================================

set -e
GITHUB_RAW="https://raw.githubusercontent.com/YOUR_USERNAME/tradewise/main"
RED='\033[0;31m'; GREEN='\033[0;32m'; YELLOW='\033[1;33m'
CYAN='\033[0;36m'; WHITE='\033[1;37m'; NC='\033[0m'

clear
echo ""
echo -e "${CYAN}╔══════════════════════════════════════════════════════════╗${NC}"
echo -e "${CYAN}║   ${WHITE}TradeWise v1.0${CYAN} — Intelligent Daily Trading System      ║${NC}"
echo -e "${CYAN}╚══════════════════════════════════════════════════════════╝${NC}"
echo ""

# ── Disclaimer ────────────────────────────────────────────────────────────────
echo -e "${RED}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"
echo -e "${WHITE}DISCLAIMER — Read carefully before proceeding:${NC}"
echo ""
echo "  1. TradeWise is algorithmic trading software, NOT financial advice."
echo "  2. Trading stocks involves substantial risk. You CAN lose money."
echo "  3. Past performance does not guarantee future results."
echo "  4. You are solely responsible for all trading decisions."
echo "  5. Start only with money you can afford to lose."
echo "  6. The developer accepts no liability for any losses."
echo "  7. This software is free and provided for educational purposes."
echo "  8. Consult a licensed financial advisor before investing."
echo ""
echo -e "${RED}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"
echo ""
read -p "Type YES to accept these terms and continue: " ACCEPT
if [ "$ACCEPT" != "YES" ]; then
    echo -e "${RED}Installation cancelled.${NC}"
    exit 1
fi
echo "$(date): Disclaimer accepted (IP: $(curl -s ifconfig.me 2>/dev/null))" >> /root/tradewise_acceptance.log
echo -e "${GREEN}✓ Agreement recorded${NC}"
echo ""

# ── System checks ──────────────────────────────────────────────────────────────
echo -e "${CYAN}[1/6] Checking system...${NC}"
[ "$EUID" -ne 0 ] && echo -e "${RED}Run as root${NC}" && exit 1
echo -e "${GREEN}✓ Running as root${NC}"

# ── User config ───────────────────────────────────────────────────────────────
echo ""
echo -e "${CYAN}[2/6] Configuration${NC}"
echo ""
echo "You need your Alpaca API keys from app.alpaca.markets → API → Generate Keys"
echo ""
read -p "Alpaca API Key:        " ALPACA_KEY
read -p "Alpaca Secret Key:     " ALPACA_SECRET
read -p "Your name:             " USER_NAME
read -p "Your email:            " USER_EMAIL
read -p "Starting capital ($):  " STARTING_CAPITAL
echo ""
echo "For phone notifications, download the 'ntfy' app and enter a topic name."
echo "Example: TradingAlerts_$(echo $USER_NAME | tr '[:upper:]' '[:lower:]')"
read -p "ntfy topic name:       " NTFY_TOPIC
[ -z "$NTFY_TOPIC" ] && NTFY_TOPIC="TradeWise_$(openssl rand -hex 4)"

echo ""
echo -e "${CYAN}Summary:${NC}"
echo "  Name:    $USER_NAME"
echo "  Capital: \$$STARTING_CAPITAL"
echo "  ntfy:    $NTFY_TOPIC"
echo ""
read -p "Confirm and install? (yes/no): " CONFIRM
[ "$CONFIRM" != "yes" ] && echo "Cancelled." && exit 1

# ── Install packages ──────────────────────────────────────────────────────────
echo ""
echo -e "${CYAN}[3/6] Installing dependencies...${NC}"
apt-get update -qq
apt-get install -y -qq python3 python3-pip python3-venv nginx curl cron 2>/dev/null
pip3 install -q --break-system-packages \
    fastapi uvicorn requests python-dotenv apscheduler yfinance 2>/dev/null
echo -e "${GREEN}✓ Dependencies installed${NC}"

# ── Directory structure ───────────────────────────────────────────────────────
echo ""
echo -e "${CYAN}[4/6] Setting up TradeWise...${NC}"
mkdir -p /opt/tradewise/{backend,frontend,state,scripts,logs}

# Config
cat > /opt/tradewise/.env << EOF
ALPACA_API_KEY=$ALPACA_KEY
ALPACA_SECRET_KEY=$ALPACA_SECRET
ALPACA_BASE_URL=https://api.alpaca.markets
USER_NAME=$USER_NAME
USER_EMAIL=$USER_EMAIL
STARTING_CAPITAL=$STARTING_CAPITAL
NTFY_TOPIC=$NTFY_TOPIC
EOF
chmod 600 /opt/tradewise/.env

# Download files from GitHub
echo "Downloading TradeWise files..."
curl -s "$GITHUB_RAW/backend/bot.py"                  -o /opt/tradewise/backend/bot.py
curl -s "$GITHUB_RAW/backend/server.py"               -o /opt/tradewise/backend/server.py
curl -s "$GITHUB_RAW/frontend/index.html"             -o /opt/tradewise/frontend/index.html
curl -s "$GITHUB_RAW/scripts/morning_briefing.py"     -o /opt/tradewise/scripts/morning_briefing.py
curl -s "$GITHUB_RAW/scripts/overnight_monitor.py"    -o /opt/tradewise/scripts/overnight_monitor.py
echo -e "${GREEN}✓ Files downloaded${NC}"

# Initialize state
python3 -c "
import json
from pathlib import Path
state = {
    'mode':'IDLE','regime':'UNCERTAIN','symbol':'','shares':0,
    'entry_price':0.0,'entry_date':'','target_price':0.0,
    'pred_high':0.0,'pred_low':0.0,'atr':0.0,
    'realized_pnl':0.0,'cycle_count':0,'wins':0,'losses':0,
    'last_action':'TradeWise initialized','last_action_time':'',
    'last_error':'','history':[]
}
Path('/opt/tradewise/state/bot_state.json').write_text(json.dumps(state, indent=2))
Path('/opt/tradewise/state/overnight_state.json').write_text(json.dumps({'last_close':0.0,'last_alert_price':0.0,'alerts_sent':0}, indent=2))
print('State initialized')
"

# ── Systemd service ───────────────────────────────────────────────────────────
cat > /etc/systemd/system/tradewise.service << EOF
[Unit]
Description=TradeWise Trading Bot
After=network.target

[Service]
Type=simple
User=root
WorkingDirectory=/opt/tradewise/backend
ExecStart=/usr/bin/python3 -m uvicorn server:app --host 0.0.0.0 --port 8080
Restart=always
RestartSec=30
StandardOutput=journal
StandardError=journal

[Install]
WantedBy=multi-user.target
EOF

systemctl daemon-reload
systemctl enable tradewise.service

# ── Cron jobs ─────────────────────────────────────────────────────────────────
# Morning briefing at 8:15 AM CT (13:15 UTC)
# Overnight monitor every 30 min 4-11 PM ET
(crontab -l 2>/dev/null; echo "15 13 * * 1-5 python3 /opt/tradewise/scripts/morning_briefing.py >> /opt/tradewise/logs/morning.log 2>&1") | crontab -
(crontab -l 2>/dev/null; echo "*/30 20-23 * * 1-5 python3 /opt/tradewise/scripts/overnight_monitor.py >> /opt/tradewise/logs/overnight.log 2>&1") | crontab -
(crontab -l 2>/dev/null; echo "*/30 0-3 * * 2-6 python3 /opt/tradewise/scripts/overnight_monitor.py >> /opt/tradewise/logs/overnight.log 2>&1") | crontab -
echo -e "${GREEN}✓ Cron jobs configured${NC}"

# ── Nginx ─────────────────────────────────────────────────────────────────────
cat > /etc/nginx/sites-available/tradewise << 'NGINXEOF'
server {
    listen 80;
    server_name _;
    location / {
        proxy_pass http://127.0.0.1:8080;
        proxy_set_header Host $host;
        proxy_read_timeout 300;
    }
}
NGINXEOF
ln -sf /etc/nginx/sites-available/tradewise /etc/nginx/sites-enabled/tradewise
rm -f /etc/nginx/sites-enabled/default
nginx -t && systemctl restart nginx
echo -e "${GREEN}✓ Nginx configured${NC}"

# ── Start ─────────────────────────────────────────────────────────────────────
echo ""
echo -e "${CYAN}[5/6] Starting TradeWise...${NC}"
systemctl start tradewise.service
sleep 8

if systemctl is-active --quiet tradewise.service; then
    echo -e "${GREEN}✓ TradeWise is running${NC}"
else
    echo -e "${RED}Error: TradeWise failed to start${NC}"
    journalctl -u tradewise -n 15 --no-pager
    exit 1
fi

# ── Test notification ─────────────────────────────────────────────────────────
echo ""
echo -e "${CYAN}[6/6] Sending test notification...${NC}"
curl -s -d "TradeWise is installed! You'll receive trade alerts here. Bot starts trading at 9:32 AM ET on weekdays." \
  -H "Title: TradeWise Ready" \
  -H "Priority: default" \
  "https://ntfy.sh/$NTFY_TOPIC" > /dev/null
echo -e "${GREEN}✓ Test notification sent to ntfy topic: $NTFY_TOPIC${NC}"

# ── Summary ───────────────────────────────────────────────────────────────────
SERVER_IP=$(curl -s ifconfig.me 2>/dev/null || hostname -I | awk '{print $1}')
cat > /root/tradewise_install.txt << EOF
TradeWise v1.0 Installation Summary
=====================================
Date:      $(date)
Server IP: $SERVER_IP
User:      $USER_NAME ($USER_EMAIL)
ntfy:      $NTFY_TOPIC
Capital:   \$$STARTING_CAPITAL

Dashboard: http://$SERVER_IP
Logs:      journalctl -u tradewise -f
Restart:   systemctl restart tradewise
Update:    bash install_tradewise.sh
EOF

echo ""
echo -e "${GREEN}╔══════════════════════════════════════════════════════════╗${NC}"
echo -e "${GREEN}║   TradeWise v1.0 is installed and running!               ║${NC}"
echo -e "${GREEN}╚══════════════════════════════════════════════════════════╝${NC}"
echo ""
echo -e "  ${WHITE}Dashboard:${NC}   http://$SERVER_IP"
echo -e "  ${WHITE}ntfy topic:${NC}  $NTFY_TOPIC"
echo ""
echo -e "${YELLOW}What happens next:${NC}"
echo "  • Subscribe to '$NTFY_TOPIC' in the ntfy app on your phone"
echo "  • Morning briefing fires at 8:15 AM CT each weekday"
echo "  • Bot trades at 9:32 AM ET — you'll get a push notification"
echo "  • Dashboard updates every 30 seconds"
echo ""
echo "  Details saved to: /root/tradewise_install.txt"
echo ""
