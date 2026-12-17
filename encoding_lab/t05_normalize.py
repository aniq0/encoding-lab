import hashlib
import unicodedata


# These characters are handled explicitly because they can hide text or change
# how text is displayed. ZWNJ (U+200C) and ZWJ (U+200D) are not in this list.
INVISIBLE_CHARS = (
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
)
INVISIBLE_TRANSLATION = str.maketrans("", "", "".join(INVISIBLE_CHARS))


def normalize_text(text: str, form: str = "NFC") -> str:
    """
    NFC keeps compatibility characters unchanged while composing decomposed
    accents, for example "e" plus combining accent becomes "é".

    NFKC also composes characters, but it changes compatibility representations
    such as full-width letters and ligatures into ordinary forms. It is useful
    for search indexes, but it should not generally be used to change original
    documents because it may alter text meaning or presentation.
    """
    if form not in ("NFC", "NFKC"):
        raise ValueError("Normalization form must be NFC or NFKC")
    return unicodedata.normalize(form, text)


def strip_invisible(text: str) -> str:
    """
    Remove only the explicitly listed hidden formatting characters.

    ZWNJ (U+200C) and ZWJ (U+200D) are preserved because they join or separate
    letters correctly in Urdu and Persian text.
    """
    return text.translate(INVISIBLE_TRANSLATION)


def normalize_whitespace(text: str) -> str:
    """
    Convert special space characters to ordinary spaces, collapse repeated
    spaces and tabs, and trim spaces at the start and end of every line.
    """
    text = text.replace("\u00A0", " ")
    text = text.replace("\u2009", " ")
    text = text.replace("\u202F", " ")

    result = []
    position = 0

    while position < len(text):
        if text.startswith("\r\n", position):
            result.append("\r\n")
            position += 2
        elif text[position] in "\r\n":
            result.append(text[position])
            position += 1
        else:
            line_end = position
            while line_end < len(text) and text[line_end] not in "\r\n":
                line_end += 1

            line = text[position:line_end].replace("\t", " ")
            while "  " in line:
                line = line.replace("  ", " ")
            result.append(line.strip(" "))
            position = line_end

    return "".join(result)


def clean_document(text: str) -> str:
    """Clean text in a fixed order: invisible characters, NFC, whitespace."""
    text = strip_invisible(text)
    text = normalize_text(text, "NFC")
    text = normalize_whitespace(text)
    return text


def fingerprint(text: str) -> str:
    """Clean text, encode it as UTF-8, and return its SHA-256 hex digest."""
    cleaned_text = clean_document(text)
    return hashlib.sha256(cleaned_text.encode("utf-8")).hexdigest()
