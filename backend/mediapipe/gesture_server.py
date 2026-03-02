# ─────────────────────────────────────────
#  gesture_server.py  –  NikiPanel Gesture
#  Port WebSocket: 8766
# ─────────────────────────────────────────

import asyncio, json, logging, time, threading, cv2
import mediapipe as mp
import numpy as np
import websockets
from websockets.server import serve

from gesture_config import (
    WS_PORT, CAMERA_INDEX, FRAME_WIDTH, FRAME_HEIGHT, TARGET_FPS,
    DETECTION_CONFIDENCE, TRACKING_CONFIDENCE,
    DELAY_CLICK, DELAY_SCROLL, DELAY_GENERIC,
    HOLD_VOL_BRI_CONFIRM, HOLD_AI_ACTIVATE,
    HOLD_CURSOR_MODE, HOLD_CURSOR_OFF,
    DIRECTION_THRESHOLD, VOL_BRI_MIN_DY,
    PINCH_THRESHOLD, VOLUME_MOTION_SCALE, BRIGHTNESS_MOTION_SCALE,
)
from os_control import (
    volume_change, volume_set_abs, brightness_change, brightness_set_abs,
    _get_volume_pct, _get_brightness,
    move_cursor, reset_cursor_state, mouse_click, scroll_up, scroll_down
)
from ai_mode import AIModeManager

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(name)s] %(message)s")
logger = logging.getLogger("gesture_server")

mp_hands   = mp.solutions.hands
mp_drawing = mp.solutions.drawing_utils

# ── State ─────────────────────────────────
_clients: set = set()
_state = {
    "cursor_mode" : False,
    "ai_mode"     : False,
}

# ── Cooldown ──────────────────────────────
_last_action: dict = {}
def _can_act(key: str, delay: float) -> bool:
    now = time.time()
    if now - _last_action.get(key, 0) >= delay:
        _last_action[key] = now
        return True
    return False

# ── AI Manager ────────────────────────────
def _on_ai_status(active: bool):
    _state["ai_mode"] = active
    _broadcast_sync({"event": "ai_mode", "active": active})

ai_manager = AIModeManager(on_status_change=_on_ai_status)

# ── Broadcast ─────────────────────────────
_loop: asyncio.AbstractEventLoop = None

def _broadcast_sync(data: dict):
    if _loop and _clients:
        asyncio.run_coroutine_threadsafe(_broadcast(json.dumps(data)), _loop)

async def _broadcast(msg: str):
    dead = set()
    for ws in _clients.copy():
        try:    await ws.send(msg)
        except: dead.add(ws)
    _clients -= dead

# ── Hold tracker ──────────────────────────
_hold = {"key": None, "start": 0.0, "fired": False}

def _update_hold(key: str | None):
    if key != _hold["key"]:
        _hold["key"]   = key
        _hold["start"] = time.time()
        _hold["fired"] = False

def _held_for(secs: float) -> bool:
    if _hold["fired"]: return False
    if time.time() - _hold["start"] >= secs:
        _hold["fired"] = True
        return True
    return False

def _hold_progress(secs: float) -> float:
    """0.0 – 1.0, berguna untuk progress bar di HUD."""
    return min(1.0, (time.time() - _hold["start"]) / secs)

# ── Gesture detectors ─────────────────────
def count_fingers(lm, handedness: str) -> int:
    fingers = []
    # Thumb
    if handedness == "Right":
        fingers.append(1 if lm[4].x < lm[3].x else 0)
    else:
        fingers.append(1 if lm[4].x > lm[3].x else 0)
    # 4 jari
    for tip, pip in zip([8,12,16,20], [6,10,14,18]):
        fingers.append(1 if lm[tip].y < lm[pip].y else 0)
    return sum(fingers)

def which_fingers_up(lm, handedness: str) -> list[bool]:
    """Return [thumb, index, middle, ring, pinky] bool."""
    up = []
    if handedness == "Right":
        up.append(lm[4].x < lm[3].x)
    else:
        up.append(lm[4].x > lm[3].x)
    for tip, pip in zip([8,12,16,20], [6,10,14,18]):
        up.append(lm[tip].y < lm[pip].y)
    return up  # [thumb, index, middle, ring, pinky]

def is_3_standard(up: list[bool]) -> bool:
    """Telunjuk + tengah + manis (index+middle+ring), jempol & kelingking ditekuk."""
    return (not up[0]) and up[1] and up[2] and up[3] and (not up[4])

def is_3_german(up: list[bool]) -> bool:
    """Tengah + manis + kelingking (middle+ring+pinky), jempol & telunjuk ditekuk."""
    return (not up[0]) and (not up[1]) and up[2] and up[3] and up[4]

def is_fist(lm) -> bool:
    folded = all(lm[t].y > lm[p].y for t, p in zip([8,12,16,20],[6,10,14,18]))
    return folded

def is_pinch(lm) -> bool:
    """Jempol + telunjuk berdekatan = pinch."""
    dx = lm[4].x - lm[8].x
    dy = lm[4].y - lm[8].y
    return (dx*dx + dy*dy) ** 0.5 < PINCH_THRESHOLD

def is_open_hand(up: list[bool]) -> bool:
    return all(up)   # semua 5 jari up

def get_hand_center(lm) -> tuple[float, float]:
    x = sum(l.x for l in lm) / len(lm)
    y = sum(l.y for l in lm) / len(lm)
    return float(x), float(y)

# ── Vol/Bri state — anchor-based ──────────
# Hold 1 detik → confirmed, simpan anchor_y + base_value.
# Setelah itu: value = base + (anchor_y - current_y) * scale * 100
# Tidak goyang karena hanya hitung total perpindahan dari anchor.
_vol_bri = {
    "active_for"   : None,
    "confirm_start": 0.0,
    "confirmed"    : False,
    "anchor_y"     : None,
    "base_value"   : None,
}

def _reset_vol_bri():
    _vol_bri["active_for"]  = None
    _vol_bri["confirmed"]   = False
    _vol_bri["anchor_y"]    = None
    _vol_bri["base_value"]  = None

def _process_vol_bri(gesture_key: str, wrist_y: float, scale: float):
    """wrist_y = lm[0].y — lebih stabil dari center."""
    vb = _vol_bri

    if vb["active_for"] != gesture_key:
        vb["active_for"]    = gesture_key
        vb["confirm_start"] = time.time()
        vb["confirmed"]     = False
        vb["anchor_y"]      = None
        vb["base_value"]    = None
        return None, 0.0

    progress = min(1.0, (time.time() - vb["confirm_start"]) / HOLD_VOL_BRI_CONFIRM)

    if not vb["confirmed"]:
        if progress >= 1.0:
            vb["confirmed"] = True
            vb["anchor_y"]  = wrist_y
            if gesture_key == "volume":
                from os_control import _get_volume_pct
                vb["base_value"] = _get_volume_pct()
            else:
                from os_control import _get_brightness
                vb["base_value"] = _get_brightness()
            logger.info(f"{gesture_key} AKTIF — base={vb['base_value']}%")
        return None, progress

    # Anchor-based: total perpindahan dari titik awal
    # total_dy range ~0.0 - 0.5 (setengah layar kamera)
    # scale=200 → gerak penuh layar = 100% perubahan
    total_dy   = vb["anchor_y"] - wrist_y   # positif = tangan naik
    target_val = int(vb["base_value"] + total_dy * scale)
    target_val = max(0, min(100, target_val))

    if gesture_key == "volume":
        val = volume_set_abs(target_val)
    else:
        val = brightness_set_abs(target_val)

    return val, 1.0

# ── Pinch scroll state — hold-based ──────
# Scroll hanya aktif SELAMA pinch, pakai motion naik/turun
_pinch_state = {
    "active"  : False,
    "anchor_y": None,   # posisi wrist saat pinch mulai
    "prev_y"  : None,
}

def _process_pinch_scroll(wrist_y: float):
    """Dipanggil setiap frame selama pinch aktif."""
    ps = _pinch_state
    if not ps["active"]:
        # Pinch baru mulai — rekam anchor, skip frame pertama
        ps["active"]   = True
        ps["anchor_y"] = wrist_y
        ps["prev_y"]   = wrist_y
        return

    if ps["prev_y"] is None:
        ps["prev_y"] = wrist_y
        return

    dy = ps["prev_y"] - wrist_y   # positif = naik
    ps["prev_y"] = wrist_y

    if abs(dy) > DIRECTION_THRESHOLD:
        if dy > 0 and _can_act("scroll_up", DELAY_SCROLL):
            scroll_up()
            _broadcast_sync({"event": "scroll", "dir": "up"})
        elif dy < 0 and _can_act("scroll_down", DELAY_SCROLL):
            scroll_down()
            _broadcast_sync({"event": "scroll", "dir": "down"})

def _reset_pinch():
    """Pinch lepas — reset semua state."""
    _pinch_state["active"]   = False
    _pinch_state["anchor_y"] = None
    _pinch_state["prev_y"]   = None

def process_gesture(lm, handedness: str, show_window: bool, frame=None):
    up          = which_fingers_up(lm, handedness)
    n_fingers   = sum(up)
    fist        = is_fist(lm)
    pinch       = is_pinch(lm)
    open_hand   = is_open_hand(up)
    three_std   = is_3_standard(up)
    three_ger   = is_3_german(up)
    cx, cy      = get_hand_center(lm)
    wrist_y     = lm[0].y   # lebih stabil untuk vol/bri

    # Thumbs up: jempol up, semua jari lain ditekuk
    thumbs_up = (up[0] and not up[1] and not up[2] and not up[3] and not up[4]
                 and lm[4].y < lm[3].y)

    # Resolve nama gesture untuk HUD
    if thumbs_up:
        gname = "thumbs up 👍"
    elif fist:
        gname = "fist ✊"
    elif pinch:
        gname = "pinch 🤏"
    elif three_std:
        gname = "3-standard"
    elif three_ger:
        gname = "3-german"
    elif open_hand:
        gname = "open 🖐"
    else:
        gname = f"{n_fingers} jari"

    # ─────────────────────────────────────
    # CURSOR MODE
    # ─────────────────────────────────────
    if _state["cursor_mode"]:
        # Gesture 4 → keluar cursor mode
        if n_fingers == 4:
            _update_hold("cursor_off")
            if _held_for(HOLD_CURSOR_OFF):
                _state["cursor_mode"] = False
                reset_cursor_state()
                _reset_pinch()
                logger.info("Cursor mode OFF")
                _broadcast_sync({"event": "cursor_mode", "active": False})
            return gname

        # Thumbs up → click
        if thumbs_up:
            if _can_act("click", DELAY_CLICK):
                mouse_click()
                _broadcast_sync({"event": "click"})
            _update_hold("thumbs_up")
            reset_cursor_state()
            return gname

        # Pinch → scroll via motion
        if pinch:
            _process_pinch_scroll(wrist_y)
            _update_hold("pinch")
            reset_cursor_state()
            return gname

        _reset_pinch()

        # Semua gesture lain → gerakin cursor pakai wrist
        move_cursor(lm)
        _broadcast_sync({"event": "cursor", "x": float(lm[0].x), "y": float(lm[0].y)})
        _update_hold("cursor_move")
        return gname

    # ─────────────────────────────────────
    # NORMAL MODE
    # ─────────────────────────────────────

    # Open hand (5) hold → masuk cursor mode
    if open_hand:
        _reset_vol_bri()
        _update_hold("cursor_mode")
        prog = _hold_progress(HOLD_CURSOR_MODE)
        if _held_for(HOLD_CURSOR_MODE):
            _state["cursor_mode"] = True
            reset_cursor_state()
            logger.info("Cursor mode ON")
            _broadcast_sync({"event": "cursor_mode", "active": True})
        _broadcast_sync({"event": "hold_progress", "gesture": "cursor_mode", "progress": prog})
        return gname

    # 1 jari (telunjuk saja) → volume, pakai wrist_y
    if n_fingers == 1 and up[1] and not any(up[2:]):
        val, prog = _process_vol_bri("volume", wrist_y, VOLUME_MOTION_SCALE)
        if val is not None:
            _broadcast_sync({"event": "volume", "value": val})
        elif prog < 1.0:
            _broadcast_sync({"event": "hold_progress", "gesture": "volume", "progress": prog})
        _update_hold("1finger")
        return gname

    # 2 jari (telunjuk+tengah) → brightness, pakai wrist_y
    if n_fingers == 2 and up[1] and up[2] and not up[3] and not up[4]:
        val, prog = _process_vol_bri("brightness", wrist_y, BRIGHTNESS_MOTION_SCALE)
        if val is not None:
            _broadcast_sync({"event": "brightness", "value": val})
        elif prog < 1.0:
            _broadcast_sync({"event": "hold_progress", "gesture": "brightness", "progress": prog})
        _update_hold("2finger")
        return gname

    # 3 jari standar → AI ON
    if three_std:
        _reset_vol_bri()
        _update_hold("ai_on")
        prog = _hold_progress(HOLD_AI_ACTIVATE)
        if _held_for(HOLD_AI_ACTIVATE) and not _state["ai_mode"]:
            ai_manager.activate()
        elif prog < 1.0:
            _broadcast_sync({"event": "hold_progress", "gesture": "ai_on", "progress": prog})
        return gname

    # 3 jari german → AI OFF
    if three_ger and _state["ai_mode"]:
        _reset_vol_bri()
        _update_hold("ai_off")
        if _held_for(0.3):
            ai_manager.deactivate()
        return gname

    _reset_vol_bri()
    _update_hold(gname)
    return gname

# ── Camera loop ───────────────────────────
def camera_loop(show_window: bool = True):
    cap = cv2.VideoCapture(CAMERA_INDEX)
    cap.set(cv2.CAP_PROP_FRAME_WIDTH,  FRAME_WIDTH)
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, FRAME_HEIGHT)
    cap.set(cv2.CAP_PROP_FPS,          TARGET_FPS)

    hands = mp_hands.Hands(
        static_image_mode=False,
        max_num_hands=1,
        min_detection_confidence=DETECTION_CONFIDENCE,
        min_tracking_confidence=TRACKING_CONFIDENCE,
    )
    logger.info(f"Kamera {'+ preview' if show_window else '(headless)'} siap")

    while True:
        ret, frame = cap.read()
        if not ret:
            time.sleep(0.3)
            continue

        frame   = cv2.flip(frame, 1)
        rgb     = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        results = hands.process(rgb)
        gname   = "—"

        if results.multi_hand_landmarks:
            hand_lm  = results.multi_hand_landmarks[0]
            lm       = hand_lm.landmark
            handed   = (results.multi_handedness[0].classification[0].label
                        if results.multi_handedness else "Right")

            gname = process_gesture(lm, handed, show_window, frame)

            if show_window:
                mp_drawing.draw_landmarks(frame, hand_lm, mp_hands.HAND_CONNECTIONS)
        else:
            _update_hold(None)
            _reset_vol_bri()

        if show_window:
            # HUD overlay
            modes = []
            if _state["cursor_mode"]: modes.append("CURSOR")
            if _state["ai_mode"]:     modes.append("AI")
            mode_str = " | ".join(modes) or "NORMAL"

            cv2.putText(frame, gname,    (10, 35), cv2.FONT_HERSHEY_SIMPLEX, 1.0, (0,255,80),  2)
            cv2.putText(frame, mode_str, (10, 70), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255,220,0), 2)

            # Hold progress bar (kalau ada)
            if _hold["key"] and not _hold["fired"]:
                hold_target = {
                    "volume": HOLD_VOL_BRI_CONFIRM,
                    "brightness": HOLD_VOL_BRI_CONFIRM,
                    "ai_on": HOLD_AI_ACTIVATE,
                    "cursor_mode": HOLD_CURSOR_MODE,
                }.get(_hold["key"])
                if hold_target:
                    prog  = min(1.0, (time.time() - _hold["start"]) / hold_target)
                    bar_w = int(FRAME_WIDTH * prog)
                    cv2.rectangle(frame, (0, FRAME_HEIGHT-8), (bar_w, FRAME_HEIGHT), (0,200,255), -1)

            cv2.imshow("NikiPanel Gesture", frame)
            if cv2.waitKey(1) & 0xFF == ord("q"):
                break

    cap.release()
    if show_window:
        cv2.destroyAllWindows()

# ── WebSocket server ──────────────────────
async def ws_handler(websocket):
    _clients.add(websocket)
    logger.info(f"Client: {websocket.remote_address}")
    try:
        await websocket.send(json.dumps({"event": "connected", "port": WS_PORT}))
        async for _ in websocket:
            pass
    except Exception:
        pass
    finally:
        _clients.discard(websocket)

async def main(show_window: bool = True):
    global _loop
    _loop = asyncio.get_running_loop()
    threading.Thread(target=camera_loop, args=(show_window,), daemon=True).start()
    logger.info(f"ws://localhost:{WS_PORT}")
    async with serve(ws_handler, "localhost", WS_PORT):
        await asyncio.Future()

if __name__ == "__main__":
    import sys
    asyncio.run(main(show_window="--headless" not in sys.argv))