import hashlib

import pytest

from encoding_lab.t05_normalize import (
    clean_document,
    fingerprint,
    normalize_text,
    normalize_whitespace,
    strip_invisible,
)


def test_nfc_normalization():
    decomposed = "Cafe\u0301"
    assert normalize_text(decomposed, "NFC") == "Caf\u00e9"


def test_nfkc_normalization():
    assert normalize_text("\uff21\uff22\uff23", "NFKC") == "ABC"
    assert normalize_text("\u00bd", "NFKC") == "1\u20442"


def test_invalid_normalization_form():
    with pytest.raises(ValueError):
        normalize_text("text", "NFD")


@pytest.mark.parametrize(
    "character",
    [
        "\uFEFF",
        "\u200B",
        "\u2060",
        "\u00AD",
        "\u202A",
        "\u202B",
        "\u202C",
        "\u202D",
        "\u202E",
        "\u2066",
        "\u2067",
        "\u2068",
        "\u2069",
    ],
)
def test_all_specified_invisible_characters_are_removed(character):
    assert strip_invisible("A" + character + "B") == "AB"


def test_bom_at_beginning_and_middle_is_removed():
    assert strip_invisible("\uFEFFDocument \uFEFFtext") == "Document text"


def test_zwnj_preserved():
    assert strip_invisible("\u200C") == "\u200C"
    assert "کتاب\u200Cها" in strip_invisible("کتاب\u200Cها")


def test_zwj_preserved():
    assert strip_invisible("\u200D") == "\u200D"
    assert "کو\u200Dہ" in strip_invisible("کو\u200Dہ")


def test_other_format_characters_are_not_removed():
    assert strip_invisible("A\u200CA\u200DB") == "A\u200CA\u200DB"


def test_special_spaces_are_normalized():
    assert normalize_whitespace("A\u00A0\u2009\u202FB") == "A B"


def test_tabs_are_collapsed_and_trimmed():
    assert normalize_whitespace("  alpha\t\tbeta  ") == "alpha beta"


def test_newline_characters_are_preserved():
    text = "  first \t line  \r\n  second  \r  third\n"
    result = normalize_whitespace(text)
    assert result == "first line\r\nsecond\rthird\n"


def test_separate_lines_are_never_joined():
    assert normalize_whitespace("first\nsecond") == "first\nsecond"


def test_clean_document_operation_order():
    text = "\uFEFF  Cafe\u0301\u200B\t text  "
    assert clean_document(text) == "Caf\u00e9 text"


def test_identical_fingerprints_for_equivalent_unicode_text():
    assert fingerprint("Caf\u00e9") == fingerprint("Cafe\u0301")


def test_identical_fingerprints_with_removable_invisible_characters():
    assert fingerprint("Hello\uFEFF world") == fingerprint("Hello world")


def test_different_fingerprints_for_actual_content_changes():
    assert fingerprint("The first report is ready.") != fingerprint(
        "The second report is ready."
    )


def test_sha256_digest_length_and_characters():
    digest = fingerprint("test")
    assert len(digest) == 64
    assert digest == hashlib.sha256(
        clean_document("test").encode("utf-8")
    ).hexdigest()
    assert all(character in "0123456789abcdef" for character in digest)
