"""Tests for the Task 04 mojibake detector and repair workflow."""

import pytest

from encoding_lab.t04_mojibake import (
    repair_mojibake,
    repair_once,
    suspicion_score,
)


def test_suspicion_score_normal_english() -> None:
    """Normal English should receive a zero suspicious-character score."""
    assert suspicion_score("This is a normal English sentence.") == 0.0


def test_suspicion_score_mojibake_markers() -> None:
    """Known mojibake markers should contribute to the suspicion score."""
    assert suspicion_score("Ã¢â‚¬™") > 0.0


def test_suspicion_score_empty_input() -> None:
    """An empty string has no characters and must receive zero."""
    assert suspicion_score("") == 0.0


def test_single_encoding_repair() -> None:
    """A single cp1252-decoded UTF-8 sequence should be repaired."""
    assert repair_mojibake("cafÃ©") == ("café", 1)


def test_smart_quotation_repair() -> None:
    """A damaged smart quote should be repaired in one conservative round."""
    assert repair_mojibake("â€™") == ("’", 1)


def test_double_encoding_repair() -> None:
    """Double-encoded text should require two accepted repair rounds."""
    double_encoded = (
        "café"
        .encode("utf-8")
        .decode("cp1252")
        .encode("utf-8")
        .decode("cp1252")
    )
    assert repair_mojibake(double_encoded) == ("café", 2)


def test_cp1252_repair_is_first_choice() -> None:
    """A normal mojibake string should be repaired with the cp1252 path."""
    assert repair_once("cafÃ©") == "café"


def test_latin1_fallback_is_tried(monkeypatch: pytest.MonkeyPatch) -> None:
    """A controlled string subclass verifies that latin-1 is the fallback codec."""

    class Latin1FallbackText(str):
        def encode(self, encoding: str = "utf-8", errors: str = "strict") -> bytes:
            if encoding == "cp1252":
                raise UnicodeEncodeError("cp1252", self, 0, len(self), "blocked")
            if encoding == "latin-1":
                return b"caf\xc3\xa9"
            return super().encode(encoding, errors)

    text = Latin1FallbackText("fallback")
    assert repair_once(text) == "café"


def test_unicode_encode_error_handling() -> None:
    """Characters that neither codec can encode should return no repair."""
    assert repair_once("emoji 😀") is None


def test_unicode_decode_error_handling() -> None:
    """Bytes that are invalid UTF-8 should return no repair."""
    assert repair_once("é") is None


@pytest.mark.parametrize(
    "protected_text",
    [
        "São Paulo",
        "Ångström",
        "Crème brûlée",
        "naïve",
        "السلام عليكم ورحمة الله وبركاته",
        "آج موسم بہت خوبصورت ہے۔",
        "आज मौसम बहुत सुंदर है।",
        "The plain English text stays unchanged.",
        "",
    ],
)
def test_protected_text_is_unchanged(protected_text: str) -> None:
    """Protected European, multilingual, English, and empty text stays unchanged."""
    assert repair_mojibake(protected_text) == (protected_text, 0)


def test_max_rounds_limits_repair() -> None:
    """The round limit prevents more than the requested number of repairs."""
    double_encoded = (
        "café".encode("utf-8").decode("cp1252")
        .encode("utf-8").decode("cp1252")
    )
    assert repair_mojibake(double_encoded, max_rounds=1)[1] == 1


def test_negative_max_rounds_is_rejected() -> None:
    """Negative round limits are invalid and must raise ValueError."""
    with pytest.raises(ValueError, match="max_rounds"):
        repair_mojibake("cafÃ©", max_rounds=-1)


def test_candidate_rejected_when_score_does_not_improve(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """A successful but non-improving candidate must be rejected."""
    monkeypatch.setattr(
        "encoding_lab.t04_mojibake.repair_once",
        lambda text: "plain",
    )
    assert repair_mojibake("plain") == ("plain", 0)


def test_candidate_rejected_when_repaired_candidate_is_empty(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """An empty candidate must not replace non-empty input text."""
    monkeypatch.setattr(
        "encoding_lab.t04_mojibake.repair_once",
        lambda text: "",
    )
    assert repair_mojibake("text") == ("text", 0)
