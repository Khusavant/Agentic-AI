import pvporcupine
import sounddevice as sd

from config.settings import PICOVOICE_ACCESS_KEY, WAKE_WORD_MODEL_PATH
from src.utils.logger import get_logger

logger = get_logger(__name__)


class WakeWordDetector:
    """
    Listens continuously on the microphone and unblocks when the
    "Agent" wake word is detected via Picovoice Porcupine.

    Usage:
        detector = WakeWordDetector()
        detector.wait_for_wake_word()   # blocks until "Agent" is heard
        detector.close()                # release resources when done
    """

    def __init__(self):
        if not PICOVOICE_ACCESS_KEY:
            raise ValueError(
                "PICOVOICE_ACCESS_KEY is not set. "
                "Add it to your .env file. "
                "Get a free key at https://console.picovoice.ai/"
            )

        self._porcupine = pvporcupine.create(
            access_key=PICOVOICE_ACCESS_KEY,
            keyword_paths=[WAKE_WORD_MODEL_PATH],
        )

        # Porcupine dictates the sample rate and frame length
        self._sample_rate = self._porcupine.sample_rate      # 16 000 Hz
        self._frame_length = self._porcupine.frame_length    # 512 samples

    def wait_for_wake_word(self) -> None:
        """
        Block until the wake word 'Agent' is detected.
        Opens its own short-lived audio stream to avoid conflicts with
        the recorder that runs after detection.
        """
        logger.info("👂 Waiting for wake word 'Agent'...")

        with sd.InputStream(
            samplerate=self._sample_rate,
            channels=1,
            dtype="int16",
            blocksize=self._frame_length,
        ) as stream:
            while True:
                frame, _ = stream.read(self._frame_length)
                pcm = frame[:, 0].tolist()   # convert to flat list of int16

                keyword_index = self._porcupine.process(pcm)

                if keyword_index >= 0:
                    logger.info("✅ Wake word detected! Listening for command...")
                    return

    def close(self) -> None:
        """Release Porcupine and free native resources."""
        self._porcupine.delete()
        logger.debug("Wake word detector closed.")
