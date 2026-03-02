// ─────────────────────────────────────────
//  gesture-client.js  –  NikiPanel Gesture
//  WebSocket client → terima event dari gesture_server.py
//  Taruh di: renderer/scripts/gesture-client.js
// ─────────────────────────────────────────

const GESTURE_WS_URL = "ws://localhost:8766";
const RECONNECT_DELAY_MS = 2000;

let _ws = null;
let _reconnectTimer = null;

// ── Event handlers (override dari luar jika mau) ──
const GestureEvents = {
  onVolume:      ({ dir, value }) => showHUD(`🔊 Volume ${dir === "up" ? "▲" : "▼"} ${value ?? ""}%`),
  onBrightness:  ({ dir, value }) => showHUD(`☀️ Brightness ${dir === "up" ? "▲" : "▼"} ${value ?? ""}%`),
  onAiMode:      ({ active })     => showHUD(active ? "🤖 AI Mode ON" : "🤖 AI Mode OFF", active ? "#00ff88" : "#ff4444"),
  onCursorMode:  ({ active })     => showHUD(active ? "🖱️ Cursor Mode ON" : "🖱️ Cursor Mode OFF"),
  onGestureOff:  ()               => showHUD("✋ Gesture OFF", "#ff4444"),
  onGestureOn:   ()               => showHUD("✅ Gesture ON",  "#00ff88"),
  onScroll:      ({ dir })        => showHUD(`↕️ Scroll ${dir}`),
  onClick:       ()               => showHUD("🖱️ Click"),
  onConnected:   ()               => showHUD("🟢 Gesture Server Terhubung", "#00ff88"),
  onDisconnected:()               => showHUD("🔴 Gesture Server Terputus",  "#ff4444"),
};

// ── Connect ───────────────────────────────
function connectGestureServer() {
  if (_ws && (_ws.readyState === WebSocket.OPEN || _ws.readyState === WebSocket.CONNECTING)) return;

  _ws = new WebSocket(GESTURE_WS_URL);

  _ws.onopen = () => {
    console.log("[Gesture] Connected");
    clearTimeout(_reconnectTimer);
    GestureEvents.onConnected();
  };

  _ws.onmessage = (evt) => {
    let data;
    try { data = JSON.parse(evt.data); } catch { return; }

    switch (data.event) {
      case "volume":      GestureEvents.onVolume(data);     break;
      case "brightness":  GestureEvents.onBrightness(data); break;
      case "ai_mode":     GestureEvents.onAiMode(data);     break;
      case "cursor_mode": GestureEvents.onCursorMode(data); break;
      case "gesture_off": GestureEvents.onGestureOff();     break;
      case "gesture_on":  GestureEvents.onGestureOn();      break;
      case "scroll":      GestureEvents.onScroll(data);     break;
      case "click":       GestureEvents.onClick();          break;
      default: break;
    }
  };

  _ws.onclose = () => {
    console.warn("[Gesture] Disconnected, retry in", RECONNECT_DELAY_MS, "ms");
    GestureEvents.onDisconnected();
    _reconnectTimer = setTimeout(connectGestureServer, RECONNECT_DELAY_MS);
  };

  _ws.onerror = (e) => {
    console.error("[Gesture] WS Error", e);
    _ws.close();
  };
}

// ── HUD Overlay ───────────────────────────
let _hudTimer = null;
let _hudEl = null;

function _ensureHUD() {
  if (_hudEl) return _hudEl;
  _hudEl = document.createElement("div");
  Object.assign(_hudEl.style, {
    position:      "fixed",
    bottom:        "30px",
    right:         "30px",
    background:    "rgba(0,0,0,0.75)",
    color:         "#fff",
    padding:       "10px 18px",
    borderRadius:  "12px",
    fontSize:      "15px",
    fontFamily:    "system-ui, sans-serif",
    zIndex:        "99999",
    transition:    "opacity 0.3s",
    opacity:       "0",
    pointerEvents: "none",
    backdropFilter:"blur(6px)",
    border:        "1px solid rgba(255,255,255,0.15)",
  });
  document.body.appendChild(_hudEl);
  return _hudEl;
}

function showHUD(text, color = "#ffffff", durationMs = 1800) {
  const el = _ensureHUD();
  el.textContent = text;
  el.style.color   = color;
  el.style.opacity = "1";
  clearTimeout(_hudTimer);
  _hudTimer = setTimeout(() => { el.style.opacity = "0"; }, durationMs);
}

// ── Init saat DOM ready ───────────────────
if (document.readyState === "loading") {
  document.addEventListener("DOMContentLoaded", connectGestureServer);
} else {
  connectGestureServer();
}

// Export buat dipakai di file lain jika perlu
window.GestureClient = { connect: connectGestureServer, events: GestureEvents, showHUD };