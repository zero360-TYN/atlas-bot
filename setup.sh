#!/bin/bash
set -e

BOT_NAME="atlas-bot"
BOT_DIR=$(pwd)
CURRENT_USER=$(whoami)

echo "=== 1.install all the package==="
sudo apt-get update -y
sudo apt-get install -y python3 python3-pip python3-venv ffmpeg git

echo "=== 2.create and run .venv ==="
if [ ! -d ".venv" ]; then
    python3 -m venv .venv
    echo "python venv created"
fi

echo "=== 3.intsall Python package(Requirement.txt)  ==="
./.venv/bin/pip install --upgrade pip
if [ -f "requirements.txt" ]; then
    ./.venv/bin/pip install -r requirements.txt
else
    echo "Error: requirements.txt not found,skip"
fi

echo "=== 4.check .env configuration file ==="
if [ ! -f ".env" ]; then
    echo "info: No .env file was found,an empty template has been generated for you. Please fill in later."
    echo "DISCORD_TOKEN=your_token_here" > .env
    echo "IS_DEV=FALSE" > .env
    echo "PROXY_URL="IP_ADDRESS" > .env
fi

echo "=== 5.Configuring a systemd Background Daemon (Automatic Restart on Crash + Startup) ==="
SERVICE_FILE="/etc/systemd/system/${BOT_NAME}.service"

sudo bash -c "cat > $SERVICE_FILE" <<EOF
[Unit]
Description=Atlas Discord Music Bot
After=network.target

[Service]
Type=simple
User=$CURRENT_USER
WorkingDirectory=$BOT_DIR
ExecStart=$BOT_DIR/.venv/bin/python bot.py
Restart=always
RestartSec=5
Environment=PYTHONUNBUFFERED=1

[Install]
WantedBy=multi-user.target
EOF

sudo systemctl daemon-reload
sudo systemctl enable $BOT_NAME

echo "=========================================="
echo "Setup complete！"
echo "1.Please type your DISCORD Token and env setting: nano .env"
echo "2.Start: sudo systemctl start $BOT_NAME"
echo "3.Check Run status: sudo systemctl status $BOT_NAME"
echo "4.Show log info: journalctl -u $BOT_NAME -f"
echo "5.Stop the bot: sudo systemctl stop $BOT_NAME"
echo "6.Disable auto run when server start: sudo systemctl disable $BOT_NAME"
echo "=========================================="