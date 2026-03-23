from src.core.assistant import Assistant
from src.audio.recorder import record_audio
from src.audio.speech_to_text import transcribe_audio
from src.audio.wake_word import WakeWordDetector
from src.utils.logger import get_logger
from src.utils.text_filter import is_garbage
import winsound
import time
import sys

logger = get_logger(__name__)

# ── Startup ────────────────────────────────────────────────────────────────────
logger.info("=" * 60)
logger.info("🤖  Voice Agent AI  —  Starting Up")
logger.info("=" * 60)

print("🤖 Voice Agent AI Started")
print("Say 'Agent' to activate, then speak your commands.")
print("The assistant auto-sleeps after 10 s of silence.")
print("Say 'exit' / 'quit' / 'stop' to shut down.")
print("Say 'clear memory' to reset conversation history.\n")

assistant = Assistant()
detector  = WakeWordDetector()

# ── Main loop ──────────────────────────────────────────────────────────────────
try:
    while True:

        # ── 1. Sleep until wake word is heard ──────────────────────────────
        detector.wait_for_wake_word()

        # ── Activation beep — ascending ding-ding ──────────────────────────
        winsound.Beep(1000, 180)
        winsound.Beep(1300, 120)
        logger.info("✅ Active — speak your commands (silence = sleep)")
        print("✅ Active — speak your commands (silence = sleep)\n")

        # ── 2. Conversation loop — no wake word needed for follow-ups ───────
        shutdown = False
        while True:

            audio_path = record_audio()

            if audio_path is None:
                # Recorder timed out — no speech heard → go back to sleep
                winsound.Beep(700, 200)
                logger.info("💤 No speech — returning to sleep mode.")
                print("💤 No speech — returning to sleep mode.\n")
                break

            user_text = transcribe_audio(audio_path)

            if not user_text:
                continue                        # transcription empty → listen again

            print(f"You said: {user_text}")

            # ── Garbage filter — reject TV audio / background noise ────────
            if is_garbage(user_text):
                print("🔇 That sounded like background noise — ignoring.")
                continue

            # Hard-coded shutdown keywords (bypass LLM)
            if user_text.lower().strip() in {"exit", "quit", "stop"}:
                logger.info("Shutdown command received.")
                print("Shutting down assistant...")
                shutdown = True
                break

            assistant.process(user_text)

            # Anti-echo delay — give speaker/mic time to settle
            time.sleep(0.5)
            sys.stdout.flush()

            # Soft ready-beep — signals the assistant is still active
            winsound.Beep(900, 100)

        if shutdown:
            break

# ── Graceful shutdown ──────────────────────────────────────────────────────────
except KeyboardInterrupt:
    logger.info("KeyboardInterrupt — shutting down gracefully.")
    print("\n⛔ Interrupted — shutting down gracefully...")

finally:
    # Always runs: whether normal exit, KeyboardInterrupt, or any other exception.
    try:
        detector.close()
        logger.info("Wake word detector closed.")
    except Exception as e:
        logger.error(f"Error closing detector: {e}")

    logger.info("🛑 Voice Agent AI shut down cleanly.")
    print("🛑 Assistant stopped.")