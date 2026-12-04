import unicodedata

import pytest

from encoding_lab.t01_text_io import (
    annotate_utf8_byte_lengths,
    find_unencoded_open_calls,
    read_text_file,
    utf8_byte_length,
    write_text_file,
)


@pytest.mark.parametrize(
    "text",
    [
        "Hello, world!",
        unicodedata.normalize("NFC", "é"),
        unicodedata.normalize("NFD", "é"),
        "مرحبا",
        "नमस्ते",
        "你好",
        "😀",
    ],
)
def test_write_and_read_text_preserves_text(tmp_path, text):
    path = tmp_path / "nested" / "notes.txt"

    write_text_file(path, text)

    assert read_text_file(path) == text
    assert path.read_bytes().startswith(b"\xef\xbb\xbf") is False
    assert path.parent.is_dir()


def test_write_text_file_preserves_newlines_exactly(tmp_path):
    path = tmp_path / "newlines.txt"
    text = "first\r\nsecond\nthird\r"

    write_text_file(path, text)

    assert path.read_bytes() == text.encode("utf-8")
    assert read_text_file(path) == text


def test_read_text_file_raises_for_invalid_utf8(tmp_path):
    path = tmp_path / "invalid.txt"
    path.write_bytes(b"\xff")

    with pytest.raises(UnicodeDecodeError):
        read_text_file(path)


def test_utf8_byte_length_for_accented_character():
    assert utf8_byte_length("é") == 2


def test_utf8_byte_length_for_emoji():
    assert utf8_byte_length("😀") == 4


def test_annotate_utf8_byte_lengths_prefixes_each_word_and_preserves_whitespace():
    text = "Hi, 世界\n😀"

    assert annotate_utf8_byte_lengths(text) == (
        "UTF-8 byte length: 3 | Hi, "
        "UTF-8 byte length: 6 | 世界\n"
        "UTF-8 byte length: 4 | 😀"
    )


@pytest.mark.parametrize(
    ("source", "expected_lines"),
    [
        ('open("a.txt")', [1]),
        ('open("a.txt", "r")', [1]),
        ('open("a.txt", mode="w")', [1]),
        ('open("a.bin", "rb")', []),
        ('open("a.txt", encoding="utf-8")', []),
        ('Path("a.txt").open()', []),
        (
            'open("first.txt")\nopen("second.bin", "rb")\nopen("third.txt", encoding="utf-8")',
            [1],
        ),
        (
            'open(\n    "notes.txt",\n    mode="w",\n)',
            [1],
        ),
        (
            'open("later.txt")\n'
            'open(\n'
            '    "binary.bin",\n'
            '    mode="rb",\n'
            ')\n'
            'open(\n'
            '    "encoded.txt",\n'
            '    encoding="utf-8",\n'
            ')',
            [1],
        ),
        ('open("first.txt"); open("second.txt")', [1]),
        ('open("later.txt")\nopen("earlier.txt", mode="rb")\nopen("last.txt")', [1, 3]),
    ],
)
def test_find_unencoded_open_calls(source, expected_lines):
    result = find_unencoded_open_calls(source)

    assert result == expected_lines
    assert result == sorted(result)
    assert all(line >= 1 for line in result)
