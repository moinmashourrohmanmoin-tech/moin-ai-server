# PANEL_FIX: video-style floating overlay panel (separate copy only).
# - In-page panel JS injected into the game page via selenium driver.
# - Local web panel (stdlib only) for phone browser: http://127.0.0.1:8899/
# - STOP TRADE writes panel_stop.flag; worker checks it before betting.
# All functions are fail-safe: panel errors must never break betting.
import json
import os
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
STATUS_FILE = os.path.join(BASE_DIR, "panel_status.json")
STOP_FLAG = os.path.join(BASE_DIR, "panel_stop.flag")
SHOT_FILE = os.path.join(BASE_DIR, "panel_shot.png")
PANEL_PORT = int(os.environ.get("PANEL_PORT", "8899") or 8899)

_last_write = 0.0
_server_started = False
_lock = threading.Lock()


def write_status(status, throttle=1.0):
    """PANEL_FIX: write panel_status.json (throttled, atomic-ish)."""
    global _last_write
    try:
        now = time.time()
        if now - _last_write < throttle:
            return False
        _last_write = now
        data = dict(status or {})
        data["updated_at"] = now
        tmp = STATUS_FILE + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False)
        os.replace(tmp, STATUS_FILE)
        return True
    except Exception:
        return False


def read_status():
    try:
        with open(STATUS_FILE, encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return {"status": "WAITING", "balance": 0, "target": 0,
                "bet": "--", "step": 1, "total_steps": "--",
                "signal": "SCAN", "remaining": "--"}


def save_shot(data):
    """PANEL_FIX: save latest game-page screenshot (bytes or base64 str),
    atomic temp+rename, fail-safe. Served at /shot.png under the panel."""
    try:
        if not data:
            return False
        if isinstance(data, str):
            import base64
            data = base64.b64decode(data)
        if len(data) < 100:
            return False
        tmp = SHOT_FILE + ".tmp"
        with open(tmp, "wb") as f:
            f.write(data)
        os.replace(tmp, SHOT_FILE)
        return True
    except Exception:
        return False


def read_shot():
    try:
        with open(SHOT_FILE, "rb") as f:
            return f.read()
    except Exception:
        return None


def request_stop():
    try:
        with open(STOP_FLAG, "w", encoding="utf-8") as f:
            f.write(str(time.time()))
        return True
    except Exception:
        return False


def stop_requested():
    try:
        return os.path.exists(STOP_FLAG)
    except Exception:
        return False


def clear_stop():
    try:
        if os.path.exists(STOP_FLAG):
            os.remove(STOP_FLAG)
    except Exception:
        pass


# PANEL_FIX: floating panel injected into the game page (video style).
PANEL_INIT_JS = r"""
(function(){
  window.__PANEL_STOP = window.__PANEL_STOP || false;
  let hud = document.getElementById('drx-prediction-hud');
  if (hud && document.getElementById('panel-stop-btn')) return 'PANEL_OK';
  if (!hud) {
    hud = document.createElement('div');
    hud.id = 'drx-prediction-hud';
    document.body.appendChild(hud);
  }
  hud.style.cssText = 'position:fixed;top:8px;right:8px;z-index:999999;'
    + 'background:rgba(5,5,5,0.94);border:2px solid #00c853;border-radius:10px;'
    + 'padding:10px;color:#fff;font-family:monospace;width:190px;'
    + 'box-shadow:0 4px 18px rgba(0,0,0,0.7);pointer-events:auto;';
  hud.innerHTML =
      '<div style="font-weight:bold;font-size:15px;text-align:center">WINZY WINGO</div>'
    + '<div style="border:1px solid #333;border-radius:6px;padding:6px;margin:7px 0;text-align:center">'
    +   '<div style="font-size:9px;color:#aaa">LIVE BAL / TARGET</div>'
    +   '<b id="panel-bal" style="font-size:18px">-- / --</b></div>'
    + '<div style="font-size:12px">BET: <b id="panel-bet" style="color:#ff9800">--</b>'
    +   ' &nbsp;STEP: <b id="panel-step">1/--</b></div>'
    + '<div style="font-size:12px">SIGNAL: <b id="panel-signal">SCAN</b>'
    +   ' &nbsp;<b id="hud-timer" style="color:#39d353">00:30</b></div>'
    + '<div style="font-size:11px;color:#00e5ff" id="panel-status">SCAN...</div>'
    + '<div style="font-size:10px;color:#8b949e" id="panel-wl">W:0 L:0</div>'
    + '<button id="panel-stop-btn" style="width:100%;margin-top:8px;padding:9px;'
    +   'background:#d32f2f;color:#fff;border:none;border-radius:7px;'
    +   'font-weight:bold;font-size:14px;cursor:pointer">STOP TRADE</button>';
  document.getElementById('panel-stop-btn').onclick = function(){
    window.__PANEL_STOP = true;
    this.innerText = 'STOPPING...';
    this.style.background = '#555';
  };
  if (!window.__PANEL_TIMER_INT) {
    window.__PANEL_TIMER_INT = setInterval(function(){
      const d = new Date();
      const bst = new Date(d.getTime() + d.getTimezoneOffset()*60000 + 3600000*6);
      const rem = 30 - (bst.getSeconds() % 30);
      const t = document.getElementById('hud-timer');
      if (t) t.innerText = '00:' + String(rem === 30 ? 0 : rem).padStart(2,'0');
    }, 1000);
  }
  return 'PANEL_INIT';
})();
"""

# PANEL_FIX: update panel fields; argument[0] = JSON string of status dict.
# Returns true if STOP TRADE was pressed in the page.
PANEL_UPDATE_JS = r"""
const s = JSON.parse(arguments[0] || '{}');
if (!document.getElementById('panel-stop-btn')) {
  // panel was wiped (e.g. screenshot overlay) -> caller re-injects init
  return {stop: !!window.__PANEL_STOP, need_init: true};
}
const set = (id, v) => { const e = document.getElementById(id); if (e) e.innerText = v; };
set('panel-bal', Number(s.balance||0).toFixed(2) + ' / ' + Number(s.target||0).toFixed(0));
set('panel-bet', s.bet);
set('panel-step', s.step + '/' + s.total_steps);
set('panel-signal', s.signal || 'SCAN');
set('panel-status', s.status || 'SCAN...');
set('panel-wl', 'W:' + (s.wins||0) + ' L:' + (s.losses||0)
    + (s.period ? ' | ' + String(s.period).slice(-6) : ''));
return {stop: !!window.__PANEL_STOP, need_init: false};
"""

# PANEL_FIX: combined video-like view: game screenshot full-screen with the
# WINZY WINGO panel floating top-right over it (like the user's video).
_PAGE = """<!doctype html><html><head><meta charset=utf-8>
<meta name=viewport content="width=device-width,initial-scale=1">
<title>WINZY WINGO</title></head>
<body style="background:#000;color:#fff;font-family:monospace;margin:0;padding:0">
<div id=wrap style="position:relative;max-width:480px;margin:0 auto;min-height:100vh;background:#111">
<img id=shot alt="" style="width:100%;display:none">
<div id=loading style="position:absolute;top:40%;width:100%;text-align:center;color:#aaa">
game page loading...<br><span style="font-size:12px">bot START hole ekhane game page dekhabe</span></div>
<div style="position:absolute;top:8px;right:8px;width:185px;background:rgba(5,5,5,0.94);
border:2px solid #00c853;border-radius:10px;padding:10px;box-shadow:0 4px 18px rgba(0,0,0,0.7)">
<div style="font-weight:bold;font-size:16px;text-align:center">WINZY WINGO</div>
<div style="border:1px solid #333;border-radius:6px;padding:6px;margin:7px 0;text-align:center">
<div style="font-size:9px;color:#aaa">LIVE BAL / TARGET</div>
<b id=bal style="font-size:19px">-- / --</b></div>
<div style="font-size:12px">BET: <b id=bet style="color:#ff9800">--</b>
&nbsp;STEP: <b id=step>1/--</b></div>
<div style="font-size:12px">SIGNAL: <b id=sig>SCAN</b>
&nbsp;<b id=rem style="color:#39d353">--</b></div>
<div id=st style="color:#00e5ff;font-size:11px;margin-top:4px">SCAN...</div>
<div id=wl style="color:#8b949e;font-size:10px">W:0 L:0</div>
<button id=stopbtn onclick="stopTrade()" style="width:100%;margin-top:8px;padding:10px;
background:#d32f2f;color:#fff;border:none;border-radius:7px;font-weight:bold;
font-size:15px;cursor:pointer">STOP TRADE</button>
</div></div>
<script>
const shot=document.getElementById('shot'),loading=document.getElementById('loading');
function refreshShot(){const i=new Image();
i.onload=function(){shot.src=i.src;shot.style.display='block';loading.style.display='none';};
i.onerror=function(){shot.style.display='none';loading.style.display='block';};
i.src='/shot.png?t='+Date.now();}
async function tick(){try{const s=await(await fetch('/status')).json();
bal.innerText=Number(s.balance||0).toFixed(2)+' / '+Number(s.target||0).toFixed(0);
bet.innerText=s.bet; step.innerText=s.step+'/'+s.total_steps;
sig.innerText=s.signal||'SCAN';
rem.innerText='00:'+String(Math.max(0,Number(s.remaining)||0)).padStart(2,'0');
st.innerText=s.status||'SCAN...';
wl.innerText='W:'+(s.wins||0)+' L:'+(s.losses||0)+(s.period?' | '+String(s.period).slice(-6):'');
}catch(e){st.innerText='bot cholche na / status nai';}}
async function stopTrade(){const b=document.getElementById('stopbtn');
b.innerText='STOPPING...';b.style.background='#555';
await fetch('/stop',{method:'POST'});st.innerText='STOP pathano hoyeche';}
tick(); setInterval(tick,1000);
refreshShot(); setInterval(refreshShot,2000);
</script></body></html>"""


class _Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def _send(self, body, ctype="application/json", code=200, no_cache=False):
        data = body.encode("utf-8") if isinstance(body, str) else body
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(data)))
        if no_cache:
            self.send_header("Cache-Control", "no-store, no-cache, must-revalidate")
            self.send_header("Pragma", "no-cache")
            self.send_header("Expires", "0")
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        if self.path.startswith("/shot.png"):
            # PANEL_FIX: latest game-page screenshot under the panel
            png = read_shot()
            if png:
                self._send(png, "image/png", no_cache=True)
            else:
                self._send('{"ok":false,"error":"no screenshot yet"}',
                           code=404, no_cache=True)
        elif self.path.startswith("/status"):
            self._send(json.dumps(read_status()))
        elif self.path.startswith("/panel.js"):
            self._send(PANEL_INIT_JS, "application/javascript")
        else:
            self._send(_PAGE, "text/html; charset=utf-8")

    def do_POST(self):
        if self.path.startswith("/stop"):
            request_stop()
            self._send('{"ok":true,"stop":true}')
        elif self.path.startswith("/clear"):
            clear_stop()
            self._send('{"ok":true,"stop":false}')
        else:
            self._send('{"ok":false}')


def start_panel_server(port=None):
    """PANEL_FIX: start local web panel once (daemon thread, fail-safe)."""
    global _server_started
    with _lock:
        if _server_started:
            return True
        try:
            srv = ThreadingHTTPServer(("127.0.0.1", port or PANEL_PORT), _Handler)
            threading.Thread(target=srv.serve_forever, daemon=True).start()
            _server_started = True
            print(f"[PANEL] web panel: http://127.0.0.1:{port or PANEL_PORT}/",
                  flush=True)
            return True
        except Exception as e:
            print(f"[PANEL] web panel start failed: {e}", flush=True)
            return False


if __name__ == "__main__":
    start_panel_server()
    print("Panel cholche. Bondho korte Ctrl+C")
    try:
        while True:
            time.sleep(5)
    except KeyboardInterrupt:
        pass
