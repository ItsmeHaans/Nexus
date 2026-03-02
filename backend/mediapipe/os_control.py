# ─────────────────────────────────────────
#  os_control.py  –  NikiPanel Gesture
#  Kontrol OS: volume, brightness, cursor, click, scroll
# ─────────────────────────────────────────

import os, subprocess, logging
from gesture_config import VOLUME_MOTION_SCALE, BRIGHTNESS_MOTION_SCALE, SCROLL_AMOUNT, CURSOR_SENSITIVITY

logger = logging.getLogger("os_control")

# ── Volume (nircmd) ───────────────────────
# nircmd.exe harus ada di folder backend/
_NIRCMD = os.path.join(os.path.dirname(os.path.abspath(__file__)), "nircmd.exe")

# Track volume internal (nircmd tidak punya getter)
# Range nircmd: 0–65535
_NIRCMD_MAX  = 65535
_vol_internal = 50   # estimasi awal %

def _nircmd(args: str):
    try:
        subprocess.Popen(f'"{_NIRCMD}" {args}', shell=True)
    except Exception as e:
        logger.error(f"nircmd error: {e}")

def _get_volume_pct() -> int:
    return _vol_internal

def _set_volume_pct(pct: int):
    global _vol_internal
    pct = max(0, min(100, pct))
    _vol_internal = pct
    raw = int(pct / 100 * _NIRCMD_MAX)
    _nircmd(f"setsysvolume {raw}")

def volume_set_abs(pct: int) -> int:
    pct = max(0, min(100, pct))
    if pct == _vol_internal: return pct
    _set_volume_pct(pct)
    logger.info(f"Volume → {pct}%")
    return pct

def volume_change(dy: float, scale: float = None):
    s    = scale if scale is not None else VOLUME_MOTION_SCALE
    step = abs(dy) * s
    if step < 0.3: return _vol_internal
    cur = _vol_internal
    pct = int(min(100, max(0, cur + (step if dy > 0 else -step))))
    return volume_set_abs(pct)

def volume_up():   return volume_set_abs(_vol_internal + 5)
def volume_down(): return volume_set_abs(_vol_internal - 5)

# ── Brightness ───────────────────────────
# ── Brightness (WMI — lebih reliable dari sbc) ──
try:
    import pythoncom, wmi as _wmi_mod
    HAS_BRIGHTNESS = True
except Exception as e:
    logger.warning(f"WMI tidak tersedia: {e}")
    HAS_BRIGHTNESS = False

_bri_internal = 50   # cache biar ga WMI call tiap frame

def _get_brightness() -> int:
    global _bri_internal
    if not HAS_BRIGHTNESS: return _bri_internal
    try:
        pythoncom.CoInitialize()
        c = _wmi_mod.WMI(namespace='wmi')
        _bri_internal = int(c.WmiMonitorBrightness()[0].CurrentBrightness)
        pythoncom.CoUninitialize()
    except Exception:
        pass
    return _bri_internal

def brightness_set_abs(val: int) -> int:
    global _bri_internal
    if not HAS_BRIGHTNESS: return val
    val = max(0, min(100, val))
    if val == _bri_internal: return val
    try:
        pythoncom.CoInitialize()
        c = _wmi_mod.WMI(namespace='wmi')
        c.WmiMonitorBrightnessMethods()[0].WmiSetBrightness(val, 0)
        _bri_internal = val
        pythoncom.CoUninitialize()
    except Exception as e:
        logger.debug(f"Brightness WMI warn: {e}")
    logger.info(f"Brightness → {val}%")
    return val

def brightness_change(dy: float, scale: float = None):
    s    = scale if scale is not None else BRIGHTNESS_MOTION_SCALE
    step = abs(dy) * s
    if step < 0.3: return _bri_internal
    val  = int(min(100, max(0, _bri_internal + (step if dy > 0 else -step))))
    return brightness_set_abs(val)

def brightness_up():   return brightness_set_abs(_bri_internal + 5)
def brightness_down(): return brightness_set_abs(_bri_internal - 5)

# ── Cursor / Click / Scroll (pyautogui) ──
try:
    import pyautogui
    pyautogui.FAILSAFE = False
    pyautogui.PAUSE    = 0
    HAS_GUI = True
except Exception as e:
    logger.warning(f"pyautogui tidak tersedia: {e}")
    HAS_GUI = False

class MouseControl:
    def __init__(self):
        self.prev_norm_x  = None
        self.prev_norm_y  = None
        self.sensitivity  = CURSOR_SENSITIVITY
        # Rolling buffer 3 frame untuk smooth wrist position
        self._buf_x: list = []
        self._buf_y: list = []
        self._buf_size    = 3

    def _smooth(self, x: float, y: float) -> tuple[float, float]:
        self._buf_x.append(x)
        self._buf_y.append(y)
        if len(self._buf_x) > self._buf_size:
            self._buf_x.pop(0)
            self._buf_y.pop(0)
        return sum(self._buf_x) / len(self._buf_x), sum(self._buf_y) / len(self._buf_y)

    def move(self, lm):
        """lm = hand_lm.landmark dari MediaPipe. Pakai wrist (lm[0]) — paling stabil."""
        sx, sy = self._smooth(lm[0].x, lm[0].y)

        if self.prev_norm_x is None:
            self.prev_norm_x = sx
            self.prev_norm_y = sy
            return

        dx_norm = sx - self.prev_norm_x
        dy_norm = sy - self.prev_norm_y

        self.prev_norm_x = sx
        self.prev_norm_y = sy

        if not HAS_GUI: return

        # Dead zone kecil: abaikan micro-tremor
        if abs(dx_norm) < 0.002 and abs(dy_norm) < 0.002:
            return

        screen_w, _ = pyautogui.size()
        dx_pixel = dx_norm * self.sensitivity * screen_w * 1.8
        dy_pixel = dy_norm * self.sensitivity * screen_w * 1.8
        pyautogui.move(dx_pixel, dy_pixel)

    def reset(self):
        self.prev_norm_x = None
        self.prev_norm_y = None
        self._buf_x.clear()
        self._buf_y.clear()

    def click(self):
        if HAS_GUI:
            pyautogui.click()
            logger.info("Click!")

    def scroll_up(self):
        if HAS_GUI:
            pyautogui.scroll(600)

    def scroll_down(self):
        if HAS_GUI:
            pyautogui.scroll(-600)

# Singleton instance
mouse = MouseControl()

# ── Convenience wrappers (dipakai gesture_server) ──
def move_cursor(lm):              mouse.move(lm)
def reset_cursor_state():         mouse.reset()
def mouse_click():                mouse.click()
def scroll_up():                  mouse.scroll_up()
def scroll_down():                mouse.scroll_down()