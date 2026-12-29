#!/bin/bash
set -e
cd "$(dirname "$0")"
if [ -z "$VNC_PASSWORD" ]; then echo "ERROR: VNC_PASSWORD env set koro (strong password)"; exit 1; fi
if [ -z "$BOT_TOKEN" ]; then echo "ERROR: BOT_TOKEN env set koro"; exit 1; fi
export DISPLAY=:99 HEADLESS=${HEADLESS:-0}
# PHONE_FIX: Railway env-e purono 430 thakleo phone size-i thakbe
export WINDOW_W=412 WINDOW_H=915
echo "SERVER_FIX: Xvfb screen 412x915x24 on :99"
Xvfb :99 -screen 0 412x915x24 -ac &
sleep 2
command -v xdpyinfo >/dev/null 2>&1 && xdpyinfo -display :99 2>/dev/null | grep -i dimensions || true
# VNC_FIX: fluxbox style fbsetbg diye wallpaper bosate giye "can't find
# an app to set background... Eterm" dialog screen-er samne atke thakto,
# Firefox pichone pore kalo desktop dekhato. fbsetbg-ke no-op shim diye
# dialog bondho, rootCommand-e xsetroot diye background.
mkdir -p "$HOME/.local/bin" "$HOME/.fluxbox"
printf '#!/bin/sh\nexit 0\n' > "$HOME/.local/bin/fbsetbg"
chmod +x "$HOME/.local/bin/fbsetbg"
export PATH="$HOME/.local/bin:$PATH"
printf 'session.screen0.rootCommand: xsetroot -solid "#2b2b2b"\n' > "$HOME/.fluxbox/init"
echo "VNC_FIX: fbsetbg dialog bondho (shim + rootCommand)"
fluxbox >/dev/null 2>&1 &
sleep 1
pkill -f fbsetbg >/dev/null 2>&1 || true
# BLACK_FIX: fluxbox pore root background kalo kore dito; tai fluxbox-er
# pore non-black background boshao, fluxbox na cholle abar chalu koro.
if ! pgrep -x fluxbox >/dev/null 2>&1; then
  echo "BLACK_FIX: fluxbox cholche na, abar chalu korchi"
  fluxbox >/dev/null 2>&1 &
  sleep 1
fi
pgrep -x fluxbox >/dev/null 2>&1 && echo "BLACK_FIX: fluxbox running" || echo "BLACK_FIX: fluxbox FAILED"
command -v xsetroot >/dev/null 2>&1 && xsetroot -display :99 -solid "#2b2b2b" 2>/dev/null || true
mkdir -p ~/.vnc
x11vnc -storepasswd "$VNC_PASSWORD" ~/.vnc/passwd >/dev/null
x11vnc -display :99 -rfbauth ~/.vnc/passwd -forever -shared -noxrandr -bg -o /tmp/x11vnc.log
websockify --web=/usr/share/novnc/ 0.0.0.0:${PORT:-6080} localhost:5900 &
echo "noVNC: http://SERVER_IP:${PORT:-6080}/vnc.html"
mkdir -p data; [ -e custom_plan.json ] || ln -sf data/custom_plan.json custom_plan.json || true
exec python3 run_bot.py
