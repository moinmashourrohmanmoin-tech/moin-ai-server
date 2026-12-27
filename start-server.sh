#!/bin/bash
set -e
cd "$(dirname "$0")"
if [ -z "$VNC_PASSWORD" ]; then echo "ERROR: VNC_PASSWORD env set koro (strong password)"; exit 1; fi
if [ -z "$BOT_TOKEN" ]; then echo "ERROR: BOT_TOKEN env set koro"; exit 1; fi
export DISPLAY=:99 HEADLESS=${HEADLESS:-0}
Xvfb :99 -screen 0 1280x900x24 &
sleep 2
fluxbox >/dev/null 2>&1 &
mkdir -p ~/.vnc
x11vnc -storepasswd "$VNC_PASSWORD" ~/.vnc/passwd >/dev/null
x11vnc -display :99 -rfbauth ~/.vnc/passwd -forever -shared -bg -o /tmp/x11vnc.log
websockify --web=/usr/share/novnc/ 0.0.0.0:${PORT:-6080} localhost:5900 &
echo "noVNC: http://SERVER_IP:${PORT:-6080}/vnc.html"
mkdir -p data; [ -e custom_plan.json ] || ln -sf data/custom_plan.json custom_plan.json || true
exec python3 run_bot.py
