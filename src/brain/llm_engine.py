import ollama

from config.settings import OLLAMA_MODEL, SYSTEM_PROMPT
from src.utils.logger import get_logger

logger = get_logger(__name__)

# Maximum seconds to wait for Ollama before giving up (applied to the HTTP layer)
_OLLAMA_TIMEOUT = 60

# Use a dedicated client so the timeout reaches the actual HTTP request,
# not just the model-options dict (which was silently ignored before).
_client = ollama.Client(timeout=_OLLAMA_TIMEOUT)


def generate_response(user_text, history=None):
    """
    Generate a response from the LLM.
    history: list of {"role": ..., "content": ...} dicts from ConversationMemory.
    NOTE: history should NOT contain the current user_text turn — that is
    appended here, so callers must add it to memory only after this returns.
    """

    messages = [{"role": "system", "content": SYSTEM_PROMPT}]

    if history:
        messages.extend(history)

    # Append current user message (not yet in history)
    messages.append({"role": "user", "content": user_text})

    try:
        logger.debug(f"LLM request — model={OLLAMA_MODEL}, history_len={len(history or [])}")
        response = _client.chat(
            model=OLLAMA_MODEL,
            messages=messages,
        )
        content = response["message"]["content"]
        logger.debug(f"LLM response: {content[:120]!r}{'...' if len(content) > 120 else ''}")
        return content
    except Exception as e:
        logger.error(f"LLM request failed: {e}")
        return '{"tool":"chat","argument":"Sorry, I could not reach the assistant brain. Please try again."}'
