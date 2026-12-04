import chardet
import pytest

from encoding_lab.t02_detect import (
    EncodingGuess,
    detect_encoding,
    is_strictly_decodable,
    sniff_bom,
)


@pytest.fixture
def urdu_utf8():
    text = (
        "آج لاہور میں موسم خوشگوار ہے۔\n"
        "صبح کے وقت آسمان پر بادل چھائے ہوئے ہیں۔\n"
        "محکمہ موسمیات نے شام کو بارش کی پیش گوئی کی ہے۔"
    )
    return text, text.encode("utf-8")


@pytest.fixture
def french_cp1252():
    text = (
        "Dans un café du centre de Paris, Claire commande un café crème.\n"
        "Le café coûte 5 €, et la tarte aux pommes est préparée chaque matin.\n"
        "Le serveur propose aussi du thé et des pâtisseries fraîches."
    )
    return text, text.encode("cp1252")


@pytest.fixture
def japanese_sjis():
    text = (
        "こんにちは、世界。今日は家族と朝食を楽しみます。\n"
        "雨の日には傘を持って、電車で学校へ向かいます。\n"
        "夕方には近所の人々が集まり、明日の天気について話します。"
    )
    return text, text.encode("shift_jis")


@pytest.fixture
def utf16_bom():
    text = (
        "Global teams organize reports and records.\n"
        "Clear filenames help colleagues find information quickly.\n"
        "Unicode preserves names and symbols from many languages."
    )
    return text, text.encode("utf-16")


@pytest.fixture
def utf8_bom():
    text = (
        "Unicode assigns consistent code points to characters.\n"
        "Encoding detection examines byte patterns and statistical clues.\n"
        "A byte order mark can identify some files before detection."
    )
    return text, text.encode("utf-8-sig")


@pytest.mark.parametrize(
    ("data", "expected"),
    [
        (b"\xef\xbb\xbftext", "utf-8-sig"),
        (b"\xff\xfe\x00\x00text", "utf-32-le"),
        (b"\x00\x00\xfe\xfftext", "utf-32-be"),
        (b"\xff\xfeA\x00", "utf-16-le"),
        (b"\xfe\xff\x00A", "utf-16-be"),
        (b"plain ASCII", None),
    ],
)
def test_sniff_bom(data, expected):
    assert sniff_bom(data) == expected


@pytest.mark.parametrize("fixture_name", ["utf16_bom", "utf8_bom"])
def test_bom_fixtures_use_bom_detection(fixture_name, request):
    _, data = request.getfixturevalue(fixture_name)

    guess = detect_encoding(data)

    assert guess.source == "bom"
    assert guess.confidence == 1.0


@pytest.mark.parametrize(
    "fixture_name",
    [
        "urdu_utf8",
        # chardet 7.7.0 gives this short CP1252 sample confidence 0.268, below
        # the required 0.5 threshold; UTF-8 fallback cannot decode its bytes.
        pytest.param(
            "french_cp1252",
            marks=pytest.mark.xfail(
                strict=True,
                reason="chardet confidence 0.268 is below the 0.5 library threshold",
            ),
        ),
        "japanese_sjis",
    ],
)
def test_non_bom_fixtures_decode_with_detected_encoding(fixture_name, request):
    text, data = request.getfixturevalue(fixture_name)

    guess = detect_encoding(data)

    assert data.decode(guess.encoding) == text


def test_bom_wins_over_library_detection(monkeypatch, utf8_bom):
    _, data = utf8_bom
    monkeypatch.setattr(
        chardet,
        "detect",
        lambda _: {"encoding": "ascii", "confidence": 0.99},
    )

    assert detect_encoding(data) == EncodingGuess("utf-8-sig", 1.0, "bom")


def test_empty_bytes_use_fallback():
    assert detect_encoding(b"") == EncodingGuess("utf-8", 0.0, "fallback")


def test_utf16_le_decode_preserves_bom_code_point(utf16_bom):
    _, data = utf16_bom
    guess = detect_encoding(data)

    assert guess.encoding == "utf-16-le"
    # utf-16-le preserves the BOM as U+FEFF; unlike utf-16, it does not strip it.
    assert data.decode(guess.encoding).startswith("\ufeff")


@pytest.mark.parametrize(
    ("data", "encoding", "expected"),
    [
        ("hello".encode("utf-8"), "utf-8", True),
        (b"\xff", "utf-8", False),
        (b"text", "not-a-codec", False),
    ],
)
def test_is_strictly_decodable(data, encoding, expected):
    assert is_strictly_decodable(data, encoding) is expected
