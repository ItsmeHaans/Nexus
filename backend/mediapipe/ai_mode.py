# ─────────────────────────────────────────
#  ai_mode.py  –  NikiPanel Gesture
#  Gemini 2.0 Flash + STT + TTS
# ─────────────────────────────────────────

import threading, logging, time, webbrowser
import speech_recognition as sr
import pyttsx3
import google.generativeai as genai
from gesture_config import (
    GEMINI_API_KEY, GEMINI_MODEL, GEMINI_MAX_TOKENS,
    AI_COOLDOWN, AI_SILENCE_TIMEOUT, TTS_RATE, TTS_VOLUME
)

logger = logging.getLogger("ai_mode")

# ── Gemini setup ─────────────────────────
genai.configure(api_key=GEMINI_API_KEY)
_gemini = genai.GenerativeModel(
    model_name=GEMINI_MODEL,
    generation_config={"max_output_tokens": GEMINI_MAX_TOKENS}
)

SYSTEM_PROMPT = (
    "Kamu asisten suara. Jawab SINGKAT, 1-2 kalimat, Bahasa Indonesia. "
    "Jangan bertele-tele."
)

# ── TTS ──────────────────────────────────
_tts_engine = None
_tts_lock   = threading.Lock()

def _get_tts():
    global _tts_engine
    if _tts_engine is None:
        _tts_engine = pyttsx3.init()
        _tts_engine.setProperty("rate",   TTS_RATE)
        _tts_engine.setProperty("volume", TTS_VOLUME)
    return _tts_engine

def speak(text: str):
    def _run():
        with _tts_lock:
            try:
                eng = _get_tts()
                eng.say(text)
                eng.runAndWait()
            except Exception as e:
                logger.error(f"TTS error: {e}")
    threading.Thread(target=_run, daemon=True).start()

# ── App / URL mapping ────────────────────
APP_MAP = {
    "whatsapp"   : "https://web.whatsapp.com",
    "youtube"    : "https://youtube.com",
    "spotify"    : "https://open.spotify.com",
    "gmail"      : "https://mail.google.com",
    "maps"       : "https://maps.google.com",
    "google maps": "https://maps.google.com",
    "instagram"  : "https://instagram.com",
    "twitter"    : "https://twitter.com",
    "x"          : "https://x.com",
    "github"     : "https://github.com",
    "google"     : "https://google.com",
    "netflix"    : "https://netflix.com",
    "tiktok"     : "https://tiktok.com",
}

SEARCH_MAP = {
    "youtube" : "https://youtube.com/results?search_query={}",
    "google"  : "https://google.com/search?q={}",
    "twitter" : "https://twitter.com/search?q={}",
    "github"  : "https://github.com/search?q={}",
    "tiktok"  : "https://tiktok.com/search?q={}",
}

def _try_local_command(text: str) -> str | None:
    """
    Handle Open/Search SEBELUM panggil Gemini → hemat token + lebih cepat.
    Return response string jika berhasil, None jika perlu Gemini.
    """
    lower = text.lower().strip()

    # ── "Open <app>" ─────────────────────
    if lower.startswith("open ") or lower.startswith("buka "):
        target = lower.split(" ", 1)[1].strip()
        url = APP_MAP.get(target)
        if not url:
            for key in APP_MAP:
                if key in target or target in key:
                    url = APP_MAP[key]
                    target = key
                    break
        if not url:
            url = f"https://{target.replace(' ', '')}.com"
        webbrowser.open(url)
        logger.info(f"Open → {url}")
        return f"Membuka {target}"

    # ── "Search <query> on/di <platform>" ─
    for sep in [" on ", " di ", " in ", " at "]:
        if sep in lower:
            raw = lower
            # hapus kata "search"/"cari" di depan
            for prefix in ["search ", "cari ", "find "]:
                if raw.startswith(prefix):
                    raw = raw[len(prefix):]
                    break
            if sep in raw:
                parts    = raw.split(sep, 1)
                query    = parts[0].strip()
                platform = parts[1].strip()
                pattern  = SEARCH_MAP.get(platform, SEARCH_MAP["google"])
                webbrowser.open(pattern.format(query.replace(" ", "+")))
                logger.info(f"Search: {query} @ {platform}")
                return f"Mencari {query} di {platform}"

    return None   # butuh Gemini

# ── STT ──────────────────────────────────
_recognizer = sr.Recognizer()
_recognizer.energy_threshold         = 300
_recognizer.dynamic_energy_threshold = True

def listen_once(timeout: int = 8, phrase_limit: int = 8) -> str | None:
    try:
        with sr.Microphone() as source:
            _recognizer.adjust_for_ambient_noise(source, duration=0.3)
            logger.info("Mendengarkan...")
            audio = _recognizer.listen(source, timeout=timeout, phrase_time_limit=phrase_limit)
        # Coba Indo dulu, fallback English
        try:
            return _recognizer.recognize_google(audio, language="id-ID")
        except sr.UnknownValueError:
            text = _recognizer.recognize_google(audio, language="en-US")
            logger.info(f"STT (en): {text}")
            return text
    except sr.WaitTimeoutError:
        return None
    except sr.UnknownValueError:
        return None
    except Exception as e:
        logger.error(f"STT error: {e}")
        return None

# ── AI Mode Manager ──────────────────────
class AIModeManager:
    def __init__(self, on_status_change=None):
        self.active            = False
        self._last_call        = 0.0
        self._last_speech_time = 0.0
        self._thread           = None
        self.on_status_change  = on_status_change

    def activate(self):
        if self.active:
            return
        self.active = True
        self._last_speech_time = time.time()
        logger.info("AI Mode ON")
        speak("Siap.")
        if self.on_status_change:
            self.on_status_change(True)
        self._thread = threading.Thread(target=self._loop, daemon=True)
        self._thread.start()

    def deactivate(self, reason: str = "manual"):
        if not self.active:
            return
        self.active = False
        logger.info(f"AI Mode OFF ({reason})")
        speak("AI Mode off karena diam." if reason == "silence" else "AI Mode off.")
        if self.on_status_change:
            self.on_status_change(False)

    def _loop(self):
        while self.active:
            # Cek silence timeout
            if time.time() - self._last_speech_time > AI_SILENCE_TIMEOUT:
                self.deactivate(reason="silence")
                break

            text = listen_once(timeout=min(AI_SILENCE_TIMEOUT, 8))
            if not self.active:
                break
            if not text:
                continue   # silence timer jalan terus

            self._last_speech_time = time.time()

            # Rate limit
            elapsed = time.time() - self._last_call
            if elapsed < AI_COOLDOWN:
                time.sleep(AI_COOLDOWN - elapsed)

            self._last_call = time.time()
            self._process(text)

    def _process(self, text: str):
        # 1. Handle lokal dulu (Open/Search) → hemat token
        result = _try_local_command(text)
        if result:
            speak(result)
            return
        # 2. Gemini
        try:
            response = _gemini.generate_content(f"{SYSTEM_PROMPT}\n\nUser: {text}")
            reply    = response.text.strip()
            logger.info(f"Gemini: {reply}")
            speak(reply)
        except Exception as e:
            logger.error(f"Gemini error: {e}")
            speak("Maaf, ada error.")