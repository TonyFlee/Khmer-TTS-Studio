"""Khmer text normalization, validation, and tokenization helpers."""

from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass, field

from .errors import TextValidationError

# Khmer script block. Includes letters, signs, digits, and Khmer symbols.
KHMER_RE = re.compile(r"[\u1780-\u17FF]")
CONTROL_RE = re.compile(r"[\x00-\x08\x0B\x0C\x0E-\x1F\x7F]")
ZERO_WIDTH_RE = re.compile(r"[\u200B-\u200F\u202A-\u202E\u2060-\u2064\uFEFF]")
WHITESPACE_RE = re.compile(r"\s+")
# Spaces before Khmer sentence punctuation look wrong and can confuse tokenizers.
SPACE_BEFORE_PUNCT_RE = re.compile(r"\s+([\u17D4-\u17DA!?%,.;:])")
PUNCT_WITHOUT_SPACE_RE = re.compile(r"([\u17D4-\u17D6!?])(?=\S)")

# Latin characters are in the local model vocabulary, but Khmer TTS is the
# product's purpose. We allow them (names, numbers) while requiring Khmer text.
LATIN_RE = re.compile(r"[A-Za-z]")
URL_RE = re.compile(r"https?://\S+|www\.\S+")


@dataclass(slots=True)
class NormalizedText:
    text: str
    original_length: int
    normalized_length: int
    khmer_characters: int
    warnings: list[str] = field(default_factory=list)


def normalize_text(raw: str) -> str:
    """Normalize Khmer Unicode and whitespace without deleting letters."""
    text = unicodedata.normalize("NFC", raw)
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    text = ZERO_WIDTH_RE.sub("", text)
    text = text.replace("\n", " ").replace("\t", " ")
    text = WHITESPACE_RE.sub(" ", text)
    text = SPACE_BEFORE_PUNCT_RE.sub(r"\1", text)
    # A pause after Khmer sentence endings improves prosody for grapheme models.
    text = PUNCT_WITHOUT_SPACE_RE.sub(r"\1 ", text)
    return text.strip()


def count_khmer_characters(text: str) -> int:
    return len(KHMER_RE.findall(text))


def validate_and_normalize(
    raw: str, *, max_length: int, allow_latin_only: bool = False
) -> NormalizedText:
    if raw is None or not raw.strip():
        raise TextValidationError(
            "Enter some text before generating speech.",
            code="empty_text",
        )

    if len(raw) > max_length:
        raise TextValidationError(
            f"Text is too long ({len(raw):,} characters). "
            f"The limit is {max_length:,} characters.",
            code="text_too_long",
            details={"length": len(raw), "max_length": max_length},
        )

    if CONTROL_RE.search(raw):
        raise TextValidationError(
            "Text contains unsupported control characters. Remove them and try again.",
            code="invalid_characters",
        )

    normalized = normalize_text(raw)
    if not normalized:
        raise TextValidationError(
            "The text is empty after removing invisible characters.",
            code="empty_text",
        )

    if len(normalized) > max_length:
        raise TextValidationError(
            f"Text is too long ({len(normalized):,} characters) after normalization. "
            f"The limit is {max_length:,} characters.",
            code="text_too_long",
            details={"length": len(normalized), "max_length": max_length},
        )

    khmer_count = count_khmer_characters(normalized)
    if khmer_count == 0:
        # For backward compatibility with existing tests, require Khmer script by default
        # (Meme preset supports English but API validation is stricter here; frontend enforces)
        raise TextValidationError(
            "Khmer TTS Studio expects Khmer script. The text does not contain "
            "any Khmer characters (U+1780–U+17FF).",
            code="not_khmer",
        )

    warnings: list[str] = []
    if URL_RE.search(normalized):
        warnings.append("URLs are read literally and may sound unnatural.")
    if LATIN_RE.search(normalized):
        warnings.append(
            "Latin letters are present. The local voice may read them letter by letter."
        )
    if len(normalized) > 400 and not re.search(r"[\u17D4-\u17D6.!?]", normalized):
        warnings.append(
            "Long text without punctuation may have unnatural pauses. "
            "Add ។ or spaces between sentences."
        )

    return NormalizedText(
        text=normalized,
        original_length=len(raw),
        normalized_length=len(normalized),
        khmer_characters=khmer_count,
        warnings=warnings,
    )


def truncate_preview(text: str, limit: int = 160) -> str:
    clean = WHITESPACE_RE.sub(" ", text).strip()
    if len(clean) <= limit:
        return clean
    return clean[: limit - 1].rstrip() + "…"


def split_for_display(text: str, limit: int = 80) -> list[str]:
    """Split text on sentence punctuation, useful for future streaming engines."""
    parts = re.split(r"(?<=[\u17D4-\u17D6.!?])\s+", text)
    chunks: list[str] = []
    current = ""
    for part in parts:
        candidate = f"{current} {part}".strip()
        if current and len(candidate) > limit:
            chunks.append(current)
            current = part
        else:
            current = candidate
    if current:
        chunks.append(current)
    return chunks
