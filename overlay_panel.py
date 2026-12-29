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
START_FLAG = os.path.join(BASE_DIR, "panel_start.flag")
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


def request_start():
    try:
        with open(START_FLAG, "w", encoding="utf-8") as f:
            f.write(str(time.time()))
        return True
    except Exception:
        return False


def start_requested():
    try:
        return os.path.exists(START_FLAG)
    except Exception:
        return False


def clear_start():
    try:
        if os.path.exists(START_FLAG):
            os.remove(START_FLAG)
    except Exception:
        pass


# PANEL_FIX: floating panel injected into the game page (video style).
PANEL_INIT_JS = r"""
(function(){
  window.__PANEL_STOP = window.__PANEL_STOP || false;
  window.__PANEL_START = window.__PANEL_START || false;
  // PANEL_FIX: stuck big 0 0 timer overlay lukao (shudhu remaining > 5 hole,
  // asol shesh 5s countdown lukabe na). Panel/button/input kokhono na.
  window.__PANEL_HIDE_STUCK = function(remaining){
    try {
      const rem = Number(remaining);
      if (!isFinite(rem)) return;
      if (rem <= 5) {
        document.querySelectorAll('[data-panel-hidden]').forEach(function(e){
          e.style.display = ''; e.removeAttribute('data-panel-hidden');
        });
        return;
      }
      const now = Date.now();
      if (now - (window.__PANEL_STUCK_LAST || 0) < 2000) return;
      window.__PANEL_STUCK_LAST = now;
      const pat = /^(00:00|0\s*0\s*:\s*0\s*0|0\s+0)$/;
      const hud = document.getElementById('drx-prediction-hud');
      document.querySelectorAll('body *').forEach(function(e){
        if (hud && (e === hud || hud.contains(e))) return;
        const tag = (e.tagName || '').toUpperCase();
        if (tag === 'BUTTON' || tag === 'INPUT' || tag === 'A' ||
            tag === 'SELECT' || tag === 'TEXTAREA') return;
        const txt = (e.innerText || '').trim();
        let target = null;
        if (e.children.length === 0 && pat.test(txt)) target = e;
        else if (e.children.length === 0 && txt === '0' && e.parentElement &&
                 pat.test((e.parentElement.innerText || '').trim()) &&
                 !(hud && hud.contains(e.parentElement)) &&
                 e.parentElement !== document.body) target = e.parentElement;
        else if (e.children.length > 0 && e.children.length <= 4 &&
                 pat.test(txt) && e !== document.body) target = e;
        if (!target || target.hasAttribute('data-panel-hidden')) return;
        const fs = parseFloat(getComputedStyle(target).fontSize) || 0;
        const h = target.getBoundingClientRect().height || 0;
        if (fs >= 40 || h >= 60) {
          target.style.display = 'none';
          target.setAttribute('data-panel-hidden', '1');
        }
      });
    } catch(err){}
  };
  if (!window.__PANEL_WOKE) {
    window.__PANEL_WOKE = true;
    try { window.dispatchEvent(new Event('focus')); } catch(err){}
    try { document.dispatchEvent(new Event('visibilitychange')); } catch(err){}
  }
  // PANEL_FIX: viewport chowra (~500 CSS px) hole page computer-moto
  // stretched hoye jay, tai #app phone-maper column-e (max 412px)
  // majhkhane rakho. Zoom na: 412px column-i phone layout, panel
  // body-te fixed tai panel-er size/drag bodlabe na.
  {
    let st = document.getElementById('panel-fill-style');
    if (!st) {
      st = document.createElement('style');
      st.id = 'panel-fill-style';
      document.head.appendChild(st);
    }
    // PHONE_FIX: Firefox window min-width ~502, Xvfb screen 412.
    // Tai #app/popup 412px column BAME boshao (center korle dan dik
    // VNC screen-er baire kete jay), panel-o bame -- sob visible.
    // PHONE2_FIX: Firefox min-width-e inner ~502 CSS px, #app 412
    // hole dan dike grey faka thake (computer layout). #app-ke
    // innerWidth/412 zoom diye puro screen bhoriye dao: dekhte
    // phone-er motoi, grey nai. inner 412 hole zoom=1.
    const _z = Math.max(1, window.innerWidth / 412);
    window.__PHONE_ZOOM = _z;
    st.textContent = 'html,body{margin:0!important;padding:0!important;'
      + 'background:#f5f5f5!important;overflow-x:hidden!important;'
      + 'width:100%!important}'
      + '#app{width:412px!important;max-width:412px!important;'
      + 'margin:0!important;zoom:' + _z + '!important}'
      + '.van-popup,.van-dialog,.dialog-box,.announcement-box{'
      + 'max-width:412px!important}'
      + '.van-popup--center,.van-dialog{left:50%!important}';
  }
  let hud = document.getElementById('drx-prediction-hud');
  if (hud && document.getElementById('panel-stop-btn')) return 'PANEL_OK';
  if (!hud) {
    hud = document.createElement('div');
    hud.id = 'drx-prediction-hud';
    document.body.appendChild(hud);
  }
  hud.style.cssText = 'position:fixed;top:8px;right:8px;left:auto;z-index:2147483647;'  // PHONE_FIX: bame, 412 screen-e sobsomoy visible (drag kora jay)
    + 'background:rgba(5,5,5,0.94);border:2px solid #00c853;border-radius:10px;'
    + 'padding:8px;color:#fff;font-family:monospace;width:160px;touch-action:none;user-select:none;'
    + 'box-shadow:0 4px 18px rgba(0,0,0,0.7);pointer-events:auto;';
  hud.innerHTML =
      '<div style="font-weight:bold;font-size:15px;text-align:center">WINZY-MARTINGALE</div>'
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
    +   'background:#00c853;color:#fff;border:none;border-radius:7px;'
    +   'font-weight:bold;font-size:14px;cursor:pointer">START TRADE</button>';
  document.getElementById('panel-stop-btn').onclick = function(){
    if (this.dataset.trading === '1') {
      window.__PANEL_STOP = true;
      this.innerText = 'STOPPING...';
    } else {
      window.__PANEL_START = true;
      window.__PANEL_STOP = false;
      this.innerText = 'STARTING...';
    }
    this.style.background = '#555';
  };
  // PANEL_FIX: drag panel by touch/mouse (STOP button excluded), clamp in viewport
  if (!hud.__dragInstalled) {
    hud.__dragInstalled = true;
    hud.style.cursor = 'move';
    let drag = null;
    hud.addEventListener('pointerdown', function(e){
      if (e.target && e.target.id === 'panel-stop-btn') return;
      const r = hud.getBoundingClientRect();
      hud.__dragged = true;
      drag = {dx: e.clientX - r.left, dy: e.clientY - r.top};
      hud.style.left = r.left + 'px'; hud.style.top = r.top + 'px';
      hud.style.right = 'auto';
      try { hud.setPointerCapture(e.pointerId); } catch(err){}
      e.preventDefault();
    });
    hud.addEventListener('pointermove', function(e){
      if (!drag) return;
      const w = hud.offsetWidth, h = hud.offsetHeight;
      let x = Math.max(0, Math.min(e.clientX - drag.dx, window.innerWidth - w));
      let y = Math.max(0, Math.min(e.clientY - drag.dy, window.innerHeight - h));
      hud.style.left = x + 'px'; hud.style.top = y + 'px';
      e.preventDefault();
    });
    const endDrag = function(){ drag = null; };
    hud.addEventListener('pointerup', endDrag);
    hud.addEventListener('pointercancel', endDrag);
  }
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
// PANEL_FIX: Tigro bonus promo popup (Christmas/New Year 5% bonus)
// screen dheke panel lukiye dey. Promo hole nischit/confirm/close
// click kore bondho koro. Bet popup-e KOKHONO na: text-e boro/choto/
// big/small/amount/chip/bet thakle oi dialog-e haat-i debe na.
let promoDismissed = false;
try {
  const promoPat = /(bonus|christmas|new year|5%|promo|অভিনন্দন)/i;
  const betPat = /(বড়|ছোট|\bbig\b|\bsmall\b|amount|chip)/i;  // AUDIT_FIX: promo-te bet word thakleo dismiss; bet popup-e amount/chip/big/small thakei
  document.querySelectorAll(
      '.van-popup, .van-dialog, .dialog-box, .announcement-box, ' +
      '[class*="popup" i], [class*="modal" i]').forEach(function(d){
    if (promoDismissed) return;
    if (d.closest && d.closest('#drx-prediction-hud')) return;
    const cs = getComputedStyle(d);
    const r = d.getBoundingClientRect();
    if (cs.display === 'none' || cs.visibility === 'hidden' ||
        r.width < 50 || r.height < 50) return;
    const txt = d.innerText || '';
    const imgTxt = Array.from(d.querySelectorAll('img')).map(
        i => (i.alt || '') + ' ' + (i.src || '')).join(' ');
    // VNC_FIX: promo chobi, text-e promo word nai; chobi+nischit hole promo
    if (betPat.test(txt)) return;
    if (!promoPat.test(txt + ' ' + imgTxt) && !d.querySelector('img')) return;
    const btns = d.querySelectorAll(
        'button, .van-button, .van-dialog__confirm, div[role="button"], ' +
        '.van-popup__close-icon, .dialog-close, .close-btn');
    for (const b of btns) {
      const bt = (b.innerText || '').replace(/\s+/g, ' ').trim().toLowerCase();
      const cls = String(b.className || '');
      if (bt === 'নিশ্চিত করুন' || bt === 'confirm' || bt === 'close' ||
          bt === '×' || bt === '✕' || /close/i.test(cls)) {
        b.click();
        promoDismissed = true;
        break;
      }
    }
  });
} catch(err){}
if (!document.getElementById('panel-stop-btn')) {
  // panel was wiped (e.g. screenshot overlay) -> caller re-injects init
  return {stop: !!window.__PANEL_STOP, start: !!window.__PANEL_START,
          need_init: true, promo: promoDismissed};
}
// PANEL_FIX: promo popup pore DOM-e ele panel-er upore uthe jay.
// Proti update-e panel-ke body-r shesh-e ano + max z-index dao.
try {
  const hudEl = document.getElementById('drx-prediction-hud');
  if (hudEl) {
    hudEl.style.zIndex = '2147483647';
    if (!hudEl.__dragged) {
      hudEl.style.right = '8px'; hudEl.style.left = 'auto';  // PHONE2_FIX top-right
    }
    // PHONE2_FIX: page bodlale zoom abar boshao, grey jeno na ashe
    try {
      const _z2 = Math.max(1, window.innerWidth / 412);
      const _st = document.getElementById('panel-fill-style');
      if (_st && Math.abs(_z2 - (window.__PHONE_ZOOM || 1)) > 0.01) {
        window.__PHONE_ZOOM = _z2;
        _st.textContent = _st.textContent.replace(
          /zoom:[\d.]+!important/, 'zoom:' + _z2 + '!important');
      }
    } catch(err){}
    if (hudEl.parentElement === document.body &&
        document.body.lastElementChild !== hudEl) {
      document.body.appendChild(hudEl);
    }
  }
} catch(err){}
const set = (id, v) => { const e = document.getElementById(id); if (e) e.innerText = v; };
set('panel-bal', Number(s.balance||0).toFixed(2) + ' / ' + Number(s.target||0).toFixed(0));
set('panel-bet', s.bet);
set('panel-step', s.step + '/' + s.total_steps);
set('panel-signal', s.signal || 'SCAN');
set('panel-status', s.status || 'SCAN...');
try {
  const btn = document.getElementById('panel-stop-btn');
  if (btn) {
    btn.dataset.trading = s.trading ? '1' : '0';
    if (s.trading) {
      btn.innerText = 'STOP TRADE'; btn.style.background = '#d32f2f';
      window.__PANEL_START = false;
    } else if (window.__PANEL_START) {
      btn.innerText = 'STARTING...'; btn.style.background = '#555';
    } else {
      btn.innerText = 'START TRADE'; btn.style.background = '#00c853';
    }
  }
} catch(err){}
set('panel-wl', 'W:' + (s.wins||0) + ' L:' + (s.losses||0)
    + (s.period ? ' | ' + String(s.period).slice(-6) : ''));
// PANEL_FIX: API bet click-e dekha jay na, tai video-r moto visual-only
// highlight: notun BET SUCCESSFUL hole game page-er BIG/SMALL button-e
// 1.2s glow/pulse + "BET BIG 1" label. Kono click/confirm NA (purple risk).
try {
  const stTxt = String(s.status || '');
  const m = stTxt.match(/BET\s+(?:SUCCESSFUL|PLACED)\s+(BIG|SMALL)\s+([\d.]+)/i);
  let side = null, amt = null;
  if (m) { side = m[1].toUpperCase(); amt = m[2]; }
  else if (/BET\s+(?:SUCCESSFUL|PLACED)/i.test(stTxt) &&
           /^(BIG|SMALL)$/i.test(String(s.signal || ''))) {
    side = String(s.signal).toUpperCase(); amt = s.bet;
  }
  const key = side ? [s.period || '', side, amt].join('|') : '';
  if (window.__PANEL_LAST_BET_KEY === undefined) {
    window.__PANEL_LAST_BET_KEY = key;  // prothom load-e purono bet highlight na
  } else if (!side) {
    if (!s.period) window.__PANEL_LAST_BET_KEY = '';
  } else if (key !== window.__PANEL_LAST_BET_KEY) {
    window.__PANEL_LAST_BET_KEY = key;
    const hud = document.getElementById('drx-prediction-hud');
    let best = null, bestScore = -1;
    document.querySelectorAll('body *').forEach(function(e){
      if (hud && (e === hud || hud.contains(e))) return;
      if (e.id === 'panel-bet-label') return;
      const txt = (e.innerText || '').trim();
      const isBn = (txt === 'বড়' || txt === 'ছোট');
      const txtSide = (txt === 'বড়' || /^big$/i.test(txt)) ? 'BIG'
        : (txt === 'ছোট' || /^small$/i.test(txt)) ? 'SMALL' : null;
      if (txtSide !== side) return;
      const r = e.getBoundingClientRect();
      let pointer = false;
      try {
        pointer = getComputedStyle(e).cursor === 'pointer' ||
          (e.parentElement &&
           getComputedStyle(e.parentElement).cursor === 'pointer');
      } catch(err){}
      if (isBn && !((r.width >= 80 && r.height >= 30) || pointer)) return;
      if (r.width < 30 || r.height < 20 ||
          r.width > window.innerWidth * 0.6 || r.height > 200) return;
      let score = Math.min(r.width * r.height / 1000, 60);
      if ((e.tagName || '') === 'BUTTON' ||
          e.getAttribute('role') === 'button') score += 100;
      if (pointer) score += 50;
      if (r.top < window.innerHeight * 0.75) score += 30;
      if (score > bestScore) { bestScore = score; best = e; }
    });
    if (best) {
      const color = side === 'BIG' ? '#00c853' : '#ff9800';
      if (window.__PANEL_BET_HL_TIMER) clearTimeout(window.__PANEL_BET_HL_TIMER);
      const prev = window.__PANEL_BET_HL;
      if (prev && prev.el) {
        prev.el.style.outline = prev.outline;
        prev.el.style.boxShadow = prev.boxShadow;
      }
      const oldLabel = document.getElementById('panel-bet-label');
      if (oldLabel) oldLabel.remove();
      window.__PANEL_BET_HL = {el: best, outline: best.style.outline || '',
                               boxShadow: best.style.boxShadow || ''};
      best.style.outline = '4px solid ' + color;
      best.style.boxShadow = '0 0 22px 6px ' + color;
      try {
        best.animate(
          [{transform: 'scale(1)'}, {transform: 'scale(1.07)'},
           {transform: 'scale(1)'}],
          {duration: 1200, easing: 'ease-in-out'});
      } catch(err){}
      const r = best.getBoundingClientRect();
      const label = document.createElement('div');
      label.id = 'panel-bet-label';
      label.innerText = 'BET ' + side + ' ' + amt;
      label.style.cssText = 'position:fixed;z-index:2147483646;pointer-events:none;'
        + 'left:' + (r.left + r.width / 2) + 'px;top:' + r.top + 'px;'
        + 'transform:translate(-50%,-130%);background:' + color + ';'
        + 'color:#fff;font-family:monospace;font-weight:bold;font-size:14px;'
        + 'padding:4px 10px;border-radius:7px;white-space:nowrap;'
        + 'box-shadow:0 4px 14px rgba(0,0,0,0.55)';
      document.body.appendChild(label);
      try {
        label.animate([{opacity: 1}, {opacity: 1}, {opacity: 0}],
                      {duration: 1200, easing: 'ease-in-out'});
      } catch(err){}
      window.__PANEL_BET_HL_TIMER = setTimeout(function(){
        const cur = window.__PANEL_BET_HL;
        if (cur && cur.el) {
          cur.el.style.outline = cur.outline;
          cur.el.style.boxShadow = cur.boxShadow;
        }
        window.__PANEL_BET_HL = null;
        const l = document.getElementById('panel-bet-label');
        if (l) l.remove();
      }, 1200);
    }
  }
} catch(err){}
// PANEL_FIX: s.remaining = worker-er remaining_seconds (abc.py _panel_status)
if (window.__PANEL_HIDE_STUCK) window.__PANEL_HIDE_STUCK(s.remaining);
return {stop: !!window.__PANEL_STOP, start: !!window.__PANEL_START,
        need_init: false, promo: promoDismissed};
"""

# PANEL_FIX: combined video-like view: game screenshot full-screen with the
# WINZY-MARTINGALE panel floating top-right over it (like the user's video).
_PAGE = """<!doctype html><html><head><meta charset=utf-8>
<meta name=viewport content="width=device-width,initial-scale=1">
<title>WINZY-MARTINGALE</title></head>
<body style="background:#000;color:#fff;font-family:monospace;margin:0;padding:0">
<div id=wrap style="position:relative;max-width:480px;margin:0 auto;min-height:100vh;background:#111">
<img id=shot alt="" style="width:100%;display:none">
<div id=loading style="position:absolute;top:40%;width:100%;text-align:center;color:#aaa">
game page loading...<br><span style="font-size:12px">bot START hole ekhane game page dekhabe</span></div>
<div style="position:absolute;top:8px;right:8px;width:185px;background:rgba(5,5,5,0.94);
border:2px solid #00c853;border-radius:10px;padding:10px;box-shadow:0 4px 18px rgba(0,0,0,0.7)">
<div style="font-weight:bold;font-size:16px;text-align:center">WINZY-MARTINGALE</div>
<div style="border:1px solid #333;border-radius:6px;padding:6px;margin:7px 0;text-align:center">
<div style="font-size:9px;color:#aaa">LIVE BAL / TARGET</div>
<b id=bal style="font-size:19px">-- / --</b></div>
<div style="font-size:12px">BET: <b id=bet style="color:#ff9800">--</b>
&nbsp;STEP: <b id=step>1/--</b></div>
<div style="font-size:12px">SIGNAL: <b id=sig>SCAN</b>
&nbsp;<b id=rem style="color:#39d353">--</b></div>
<div id=st style="color:#00e5ff;font-size:11px;margin-top:4px">SCAN...</div>
<div id=wl style="color:#8b949e;font-size:10px">W:0 L:0</div>
<button id=stopbtn onclick="toggleTrade()" style="width:100%;margin-top:8px;padding:10px;
background:#00c853;color:#fff;border:none;border-radius:7px;font-weight:bold;
font-size:15px;cursor:pointer">START TRADE</button>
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
const b=document.getElementById('stopbtn'); b.dataset.trading=s.trading?'1':'0';
b.innerText=s.trading?'STOP TRADE':'START TRADE';
b.style.background=s.trading?'#d32f2f':'#00c853';
}catch(e){st.innerText='bot cholche na / status nai';}}
async function toggleTrade(){const b=document.getElementById('stopbtn');
const trading=b.dataset.trading==='1';
b.innerText=trading?'STOPPING...':'STARTING...';b.style.background='#555';
await fetch(trading?'/stop':'/start',{method:'POST'});
st.innerText=trading?'STOP pathano hoyeche':'START pathano hoyeche';}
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
        if self.path.startswith("/start"):
            clear_stop(); request_start()
            self._send('{"ok":true,"start":true}')
        elif self.path.startswith("/stop"):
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
