import re


# Filler phrases to strip from user commands (matched case-insensitively)
# NOTE: Do NOT add short words like "hey" — they strip parts of real commands
#       ("hey open Chrome" → "open" which loses the target)
_FILLERS = [
    "please",
    "can you",
    "could you",
    "for me",
]

# Pre-compile one pattern that matches any filler as a whole word / phrase
_FILLER_RE = re.compile(
    r"\b(?:" + "|".join(re.escape(f) for f in _FILLERS) + r")\b",
    re.IGNORECASE,
)


def clean_command(text: str) -> str:
    """
    Remove common filler words and collapse extra whitespace.
    Case is PRESERVED so that notes and proper nouns are not mangled.
    """
    text = _FILLER_RE.sub("", text)
    # Collapse multiple spaces left behind by filler removal
    return re.sub(r"\s+", " ", text).strip()
