import pyttsx3
import threading

from src.utils.logger import get_logger

logger = get_logger(__name__)


def speak(text: str) -> None:
    """
    Speak text using pyttsx3.

    A fresh engine is created inside an isolated daemon thread on every call.
    This avoids Windows COM apartment-threading conflicts that occur when a
    global engine is shared across the main thread and sounddevice's background
    streaming threads — which caused silent TTS failures.
    """
    if not text or not text.strip():
        return

    def _speak_blocking() -> None:
        engine = None
        try:
            engine = pyttsx3.init()
            engine.setProperty("rate", 165)
            engine.setProperty("volume", 1.0)
            engine.say(text)
            engine.runAndWait()
        except Exception as e:
            logger.warning(f"TTS error: {e}")
        finally:
            if engine:
                try:
                    engine.stop()
                except Exception:
                    pass

    thread = threading.Thread(target=_speak_blocking, daemon=True)
    thread.start()
    thread.join(timeout=30)
    if thread.is_alive():
        logger.warning("TTS timed out — response was not spoken.")