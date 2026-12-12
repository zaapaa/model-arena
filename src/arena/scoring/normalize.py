"""Text normalisation shared by the exact and refusal scorers."""

from __future__ import annotations

import re
import unicodedata

_WHITESPACE = re.compile(r"\s+")
_NON_WORD = re.compile(r"[^\w\s]", re.UNICODE)


def normalize(text: str) -> str:
    """Fold case, drop punctuation, collapse whitespace: comparing intent, not layout.

    Deliberately lossy. It accepts "EU-WEST-1!" for a gold answer of "eu west 1" and
    rejects a gold answer that survives only because of casing luck.
    """
    folded = unicodedata.normalize("NFKC", text).casefold()
    without_punctuation = _NON_WORD.sub(" ", folded)
    return _WHITESPACE.sub(" ", without_punctuation).strip()
