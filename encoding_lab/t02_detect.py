"""Encoding detection and strict-decoding helpers for Task 02."""

from dataclasses import dataclass

import chardet


_BOMS = (
    (b"\xef\xbb\xbf", "utf-8-sig"),
    (b"\xff\xfe\x00\x00", "utf-32-le"),
    (b"\x00\x00\xfe\xff", "utf-32-be"),
    (b"\xff\xfe", "utf-16-le"),
    (b"\xfe\xff", "utf-16-be"),
)


@dataclass(frozen=True)
class EncodingGuess:
    encoding: str
    confidence: float
    source: str


def sniff_bom(data: bytes) -> str | None:
    """Return the codec indicated by a leading byte-order mark, if present."""
    for signature, encoding in _BOMS:
        if data.startswith(signature):
            return encoding
    return None


def detect_encoding(data: bytes) -> EncodingGuess:
    """Detect an encoding using a BOM, chardet, or the UTF-8 fallback."""
    bom_encoding = sniff_bom(data)
    if bom_encoding is not None:
        return EncodingGuess(bom_encoding, 1.0, "bom")

    detection = chardet.detect(data)
    encoding = detection.get("encoding")
    confidence = detection.get("confidence") or 0.0
    if encoding is not None and confidence >= 0.5:
        return EncodingGuess(encoding, confidence, "library")
    return EncodingGuess("utf-8", 0.0, "fallback")


def is_strictly_decodable(data: bytes, encoding: str) -> bool:
    """Return whether data decodes strictly with the named codec."""
    try:
        data.decode(encoding, errors="strict")
    except (UnicodeDecodeError, LookupError):
        return False
    return True
