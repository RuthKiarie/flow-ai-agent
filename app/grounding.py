"""Check that technical details in an answer come from the retrieved context.

An answer is "grounded" when every command, function name or setting it
mentions in backticks also appears in the tool results the model was given.
This catches invented commands. It is a deliberately simple, deterministic
check: it does not judge whether advice is good, only whether it is sourced.
"""

from __future__ import annotations

import re

_CODE = re.compile(r"`([^`\n]+)`")
_WORDS = re.compile(r"[A-Za-z0-9_%./-]{3,}")
# Harmless words that often appear without being in the runbook text.
_IGNORE = {"sudo", "the", "and", "for", "with", "from", "run", "then"}


def _norm(text: str) -> str:
    return re.sub(r"\s+", " ", text.lower()).strip()


def extract_technical_tokens(answer: str) -> list[str]:
    """Return the distinct inline-code snippets in an answer."""
    seen, tokens = set(), []
    for match in _CODE.findall(answer):
        token = match.strip().rstrip(".,;:")
        if token and token.lower() not in seen:
            seen.add(token.lower())
            tokens.append(token)
    return tokens


def _supported(token: str, context: str) -> bool:
    token_norm = _norm(token)
    if token_norm in context:
        return True
    words = [w for w in _WORDS.findall(token_norm) if w not in _IGNORE]
    return bool(words) and all(w in context for w in words)


def find_unsupported(answer: str, context: str, query: str = "") -> list[str]:
    """Technical tokens in the answer that are not in the context or the query."""
    haystack = _norm(context) + " " + _norm(query)
    return [t for t in extract_technical_tokens(answer) if not _supported(t, haystack)]