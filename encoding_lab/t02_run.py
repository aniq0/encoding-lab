import json
import sys
from pathlib import Path

from encoding_lab.t02_detect import detect_encoding, is_strictly_decodable


PROJECT_ROOT = Path(__file__).resolve().parent.parent


def _built_in_examples() -> list[tuple[str, bytes]]:
    examples = [
        (
            "urdu_utf8.txt",
            "آج لاہور میں موسم خوشگوار ہے۔ صبح کے وقت آسمان پر بادل چھائے ہوئے ہیں۔ "
            "محکمہ موسمیات نے شام کو بارش کی پیش گوئی کی ہے.".encode("utf-8"),
        ),
        (
            "french_cp1252.txt",
            "Dans un café, Claire commande un café crème. Le café coûte 5 €, "
            "et la tarte est préparée chaque matin. Le serveur propose du thé "
            "et des pâtisseries fraîches.".encode("cp1252"),
        ),
        (
            "japanese_shift_jis.txt",
            "こんにちは、世界。今日は家族と朝食を楽しみます。雨の日には傘を持って、"
            "電車で学校へ向かいます。夕方には近所の人々が集まり、明日の天気について話します。"
            .encode("shift_jis"),
        ),
        (
            "english_utf16_bom.txt",
            "Global teams organize reports and records. Clear filenames help "
            "colleagues find information quickly. Unicode preserves names "
            "and symbols from many languages.".encode("utf-16"),
        ),
        (
            "english_utf8_bom.txt",
            "Unicode assigns consistent code points to characters. Encoding "
            "detection examines byte patterns and statistical clues. A byte "
            "order mark can identify some files before detection.".encode("utf-8-sig"),
        ),
    ]
    return [(f"built-in/{name}", data) for name, data in examples]


def _input_files(sample_dir: Path) -> list[tuple[str, bytes]]:
    files = sorted(path for path in sample_dir.rglob("*") if path.is_file())
    if not files:
        return _built_in_examples()
    return [
        (path.relative_to(PROJECT_ROOT).as_posix(), path.read_bytes())
        for path in files
    ]


def _safe_print(text: str) -> None:
    encoding = sys.stdout.encoding or "utf-8"
    sys.stdout.write(text.encode(encoding, errors="backslashreplace").decode(encoding))
    sys.stdout.write("\n")


def main() -> None:
    sample_dir = PROJECT_ROOT / "sample_data"
    output_dir = PROJECT_ROOT / "output"
    output_dir.mkdir(parents=True, exist_ok=True)

    results = []
    summaries = []
    for origin, data in _input_files(sample_dir):
        guess = detect_encoding(data)
        decodable = is_strictly_decodable(data, guess.encoding)
        decoded_text = data.decode(guess.encoding) if decodable else None
        results.append(
            {
                "file": origin,
                "encoding": guess.encoding,
                "confidence": guess.confidence,
                "source": guess.source,
                "decodable": decodable,
                "decoded_text": decoded_text,
            }
        )
        summaries.append(
            f"{origin}: encoding={guess.encoding}, confidence={guess.confidence:.2f}, "
            f"source={guess.source}, decodable={str(decodable).lower()}"
        )

    json_path = output_dir / "t02_results.json"
    report_path = output_dir / "t02_report.txt"
    json_path.write_text(
        json.dumps(results, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    report_path.write_text("\n".join(summaries) + "\n", encoding="utf-8")

    for summary in summaries:
        _safe_print(summary)
    _safe_print(f"Saved results: {json_path}")
    _safe_print(f"Saved report: {report_path}")


if __name__ == "__main__":
    main()
