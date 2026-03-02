# ─────────────────────────────────────────
#  gesture_config.py  –  NikiPanel Gesture
# ─────────────────────────────────────────

WS_PORT = 8766          # gesture WebSocket (main FastAPI = 8765)
GEMINI_API_KEY = "AIzaSyDj1XvqTc1QnzrxvLIiYsRm_O0PS7-Iqvo"   # ganti ini

# ── Kamera ──────────────────────────────
CAMERA_INDEX   = 0
FRAME_WIDTH    = 640
FRAME_HEIGHT   = 480
TARGET_FPS     = 30

# ── Confidence MediaPipe ─────────────────
DETECTION_CONFIDENCE  = 0.7
TRACKING_CONFIDENCE   = 0.6

# ── Delay antar aksi (detik) ─────────────
DELAY_CLICK      = 1
DELAY_SCROLL     = 0.15
DELAY_GENERIC    = 0.3

# ── Hold duration (detik) ────────────────
HOLD_VOL_BRI_CONFIRM = 1.0   # hold 1 detik sebelum volume/brightness aktif
HOLD_AI_ACTIVATE     = 1.0   # hold 3-jari standar 1 detik → AI ON
HOLD_CURSOR_MODE     = 1.0   # 5 jari 1 detik → cursor mode ON
HOLD_CURSOR_OFF      = 0.5   # gesture 4 → cursor mode OFF

# ── Sensitivity (optimized untuk jarak ~1 meter) ──
# Anchor-based: total_dy ~0.0-0.5 normalized, scale ini = % per unit dy
# Contoh: scale=150, tangan naik 0.3 (30% layar) = 45% perubahan
VOLUME_MOTION_SCALE     = 150
BRIGHTNESS_MOTION_SCALE = 150
CURSOR_SENSITIVITY      = 4
SCROLL_AMOUNT           = 4

# ── AI Mode ──────────────────────────────
GEMINI_MODEL       = "gemini-2.0-flash"
GEMINI_MAX_TOKENS  = 150
AI_COOLDOWN        = 2.0
AI_SILENCE_TIMEOUT = 10.0   # detik diam → AI OFF otomatis
TTS_RATE           = 175
TTS_VOLUME         = 0.9

# ── Gesture direction threshold (dari jarak 1m) ──
DIRECTION_THRESHOLD  = 0.006
VOL_BRI_MIN_DY       = 0.005

# ── Pinch detection ──────────────────────
PINCH_THRESHOLD = 0.07   # jarak normalized jempol-telunjuk