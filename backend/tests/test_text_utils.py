"""Text normalization and validation tests."""

from __future__ import annotations

import pytest

from app.errors import TextValidationError
from app.text_utils import (
    count_khmer_characters,
    normalize_text,
    split_for_display,
    truncate_preview,
    validate_and_normalize,
)

KHMER_SENTENCE = "សួស្តី! តើអ្នកសុខសប្បាយទេ?"


def test_normalize_removes_zero_width_and_collapses_space() -> None:
    raw = "  សួស្តី\u200b   ពិភពលោក  "
    assert normalize_text(raw) == "សួស្តី ពិភពលោក"


def test_normalize_adds_pause_after_khmer_punctuation() -> None:
    assert normalize_text("សួស្តី។ខ្ញុំសុខសប្បាយ") == "សួស្តី។ ខ្ញុំសុខសប្បាយ"


def test_normalize_removes_space_before_punctuation() -> None:
    assert normalize_text("សួស្តី ។ ខ្ញុំ") == "សួស្តី។ ខ្ញុំ"


def test_validate_accepts_khmer_text() -> None:
    result = validate_and_normalize(KHMER_SENTENCE, max_length=200)
    assert result.khmer_characters > 0
    assert result.normalized_length == len(result.text)
    assert result.original_length == len(KHMER_SENTENCE)


def test_validate_rejects_empty_text() -> None:
    with pytest.raises(TextValidationError) as exc:
        validate_and_normalize("   ", max_length=100)
    assert exc.value.code == "empty_text"


def test_validate_rejects_non_khmer_text() -> None:
    with pytest.raises(TextValidationError) as exc:
        validate_and_normalize("Hello world", max_length=100)
    assert exc.value.code == "not_khmer"


def test_validate_rejects_too_long_text() -> None:
    with pytest.raises(TextValidationError) as exc:
        validate_and_normalize("ក" * 11, max_length=10)
    assert exc.value.code == "text_too_long"
    assert exc.value.details["max_length"] == 10


def test_validate_rejects_control_characters() -> None:
    with pytest.raises(TextValidationError) as exc:
        validate_and_normalize("សួស្តី\x07", max_length=100)
    assert exc.value.code == "invalid_characters"


def test_validate_warns_about_latin_text_inside_khmer() -> None:
    result = validate_and_normalize("សួស្តី OpenAI", max_length=100)
    assert any("Latin" in warning for warning in result.warnings)


def test_count_khmer_characters_includes_digits() -> None:
    assert count_khmer_characters("ខ្ញុំមាន១២៣") == 11


def test_truncate_preview() -> None:
    assert truncate_preview("ក" * 20, limit=10).endswith("…")
    assert len(truncate_preview("ក" * 20, limit=10)) == 10


def test_split_for_display() -> None:
    chunks = split_for_display("សួស្តី។ ខ្ញុំសុខសប្បាយ។", limit=12)
    assert len(chunks) >= 2
