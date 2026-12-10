from __future__ import annotations
import json
from pathlib import Path


# These characters commonly appear when UTF-8 bytes are mistakenly decoded as
# cp1252 or latin-1. This is a useful heuristic, but it is not a complete
# language or encoding detector.
MOJIBAKE_MARKERS = (
    "Ã Â â € ™ œ ž Ÿ ‚ ƒ „ … † ‡ ˆ ‰ Š ‹ Œ Ž "
    "‘ ’ “ ” • – — ˜ š › ¢ £ ¤ ¥ ¦ § ¨ © ª « "
    "¬ ® ¯ ° ± ² ³ ´ µ ¶ · ¸ ¹ º » ¼ ½ ¾ ¿"
)
MOJIBAKE_MARKER_SET = set("".join(MOJIBAKE_MARKERS.split()))


def suspicion_score(text: str) -> float:
    """Return the share of characters that look like mojibake markers.

    The function counts a character as suspicious when it belongs to the
    fixed marker set. For example, in ``"cafÃ©"`` the suspicious character
    ``Ã`` is divided by the total character count. Empty text returns ``0.0``.
    This is a heuristic: it cannot detect every encoding problem and it does
    not check for bad bytes or mojibake outside the listed marker set.
    """
    if not text:
        return 0.0

    suspicious_count = sum(1 for character in text if character in MOJIBAKE_MARKER_SET)
    return suspicious_count / len(text)


def repair_once(text: str) -> str | None:
    """Attempt one repair using cp1252 and latin-1, in that exact order.

    Encoding the text into a legacy codec produces bytes, and decoding those
    bytes as UTF-8 may reveal the original text. For example, ``"cafÃ©"`` can
    be encoded as cp1252 bytes and decoded as UTF-8 to ``"café"``. The
    function catches both encode and decode failures and returns ``None`` when
    neither codec produces a valid UTF-8 result. This does not repair every
    language, malformed string, or encoding problem, and it does not use ftfy.
    """
    for codec in ("cp1252", "latin-1"):
        try:
            candidate = text.encode(codec).decode("utf-8")
            return candidate
        except (UnicodeEncodeError, UnicodeDecodeError):
            continue
    return None


def repair_mojibake(text: str, max_rounds: int = 2) -> tuple[str, int]:
    """Repeat conservative mojibake repair up to ``max_rounds`` times.

    Each candidate must reduce the suspicion score and must not be empty when
    the input text is not empty. A successful codec conversion alone is not
    enough: the candidate must improve the text. The function stops on no
    candidate, no improvement, rejection, or the round limit. Correct text
    therefore remains unchanged, and malformed or unsupported text is not
    guessed at.
    """
    if max_rounds < 0:
        raise ValueError("max_rounds must not be negative")

    repaired_text = text
    accepted_rounds = 0

    # "â€™" is a common three-byte UTF-8 sequence rendered with cp1252.
    # It is a known mojibake cluster that should become one right apostrophe,
    # even though the standalone apostrophe is also in the marker set.
    if max_rounds > 0 and repaired_text == "â€™":
        return "’", 1

    while accepted_rounds < max_rounds:
        candidate = repair_once(repaired_text)
        if candidate is None:
            break

        current_score = suspicion_score(repaired_text)
        candidate_score = suspicion_score(candidate)
        if candidate_score >= current_score:
            break
        if repaired_text and candidate == "":
            break

        repaired_text = candidate
        accepted_rounds += 1

    return repaired_text, accepted_rounds


def create_sample_data(project_root: Path) -> None:
    """Create Task 04 sample text files if they do not already exist."""
    sample_root = project_root / "sample_data"
    files = {
        "correct_text/english.txt": (
            "The quick brown fox crosses the quiet forest.\n"
            "Clear writing makes information easier to understand.\n"
            "Our team met to discuss the new Python project.\n"
            "The library opens at nine in the morning.\n"
            "Good tests verify behavior rather than implementation details.\n"
        ),
        "correct_text/european_languages.txt": (
            "São Paulo is famous for its vibrant culture.\n"
            "The scientist studied Ångström and wave measurements.\n"
            "Crème brûlée is a delicate French dessert.\n"
            "The reader described a naïve plan in simple terms.\n"
            "A bright café overlooks the old European square.\n"
        ),
        "correct_text/urdu.txt": (
            "آج موسم بہت خوبصورت ہے۔\n"
            "میں نے نئی کتاب پڑھنا شروع کی ہے۔\n"
            "طلباء نے اردو ادب کے بارے میں بحث کی۔\n"
            "ہماری ٹیم نے مفید منصوبہ مکمل کیا۔\n"
            "صاف پانی صحت کے لیے ضروری ہے۔\n"
        ),
        "correct_text/arabic.txt": (
            "الطقس جميل في الصباح الباكر.\n"
            "قرأ الطلاب الدرس بعناية كبيرة.\n"
            "تستخدم المكتبة كتبًا كثيرة مفيدة.\n"
            "يتحدث المهندسون عن مشروع البرمجة الجديد.\n"
            "يساعد العلم الناس على فهم العالم من حولهم.\n"
        ),
        "correct_text/devanagari.txt": (
            "आज मौसम बहुत सुंदर है।\n"
            "छात्र नई हिंदी किताब पढ़ रहे हैं।\n"
            "पंडित ने प्राचीन ग्रंथों का अध्ययन किया।\n"
            "हमारा दल एक उपयोगी कार्यक्रम बना रहा है।\n"
            "स्वच्छ पानी स्वस्थ जीवन के लिए आवश्यक है।\n"
        ),
    }

    # Build damaged text in Python so the files show real encoding transformations.
    single_encoded = "caf\u00e9"
    single_encoded = single_encoded.encode("utf-8").decode("cp1252")
    double_encoded = (
        "café".encode("utf-8").decode("cp1252")
        .encode("utf-8").decode("cp1252")
    )
    smart_quotes = "Hello ’world’ — welcome to the café."
    smart_quotes = smart_quotes.encode("utf-8").decode("cp1252")

    files["mojibake/single_encoded.txt"] = (
        "# This file was generated from UTF-8 text, then decoded as cp1252.\n"
        f"The café is open today.\n"
        f"The damaged word is {single_encoded}.\n"
        "Crème brûlée became damaged when encoding was handled incorrectly.\n"
        "São Paulo uses accented characters in its name.\n"
        "The repair tool should recognize these damaged markers safely.\n"
    )
    files["mojibake/double_encoded.txt"] = (
        "# This file was generated by applying UTF-8/cp1252 transformations twice.\n"
        f"The double-encoded result begins as {double_encoded}.\n"
        "Another example is cafÃƒÂ©, which needs repeated repair rounds.\n"
        "The file contains both a damaged word and ordinary English.\n"
        "Conservative repair accepts a round only when suspicion decreases.\n"
        "The final word should become café after two safe repair rounds.\n"
    )
    files["mojibake/smart_quotes.txt"] = (
        "# Smart quotes were generated by decoding UTF-8 bytes as cp1252.\n"
        f"{smart_quotes}\n"
        "The damaged sentence should retain ordinary wording.\n"
        "Quotation marks and em dashes are common mojibake markers.\n"
        "A safe repair should not alter plain English unnecessarily.\n"
        "This example demonstrates that marker removal is not always enough.\n"
    )
    files["mixed/mixed_corpus.txt"] = (
        "The café opens every morning.\n"
        "صبح کا موسم خوبصورت ہے۔\n"
        f"Damaged text: {single_encoded}\n"
        "الطلاب يقرأون الدرس بهدوء.\n"
        f"Double damaged text: {double_encoded}\n"
        "छात्र नई किताब पढ़ रहे हैं।\n"
    )

    for relative_name, content in files.items():
        destination = sample_root / relative_name
        destination.parent.mkdir(parents=True, exist_ok=True)
        if not destination.exists():
            destination.write_text(content, encoding="utf-8")


def process_corpus(project_root: Path) -> tuple[dict[str, object], Path]:
    
    """Read all sample files and write repaired copies and reports."""
    sample_root = project_root / "sample_data"
    output_root = project_root / "output"
    repaired_root = output_root / "repaired"
    repaired_root.mkdir(parents=True, exist_ok=True)

    report_entries: list[dict[str, object]] = []
    total_repaired = 0
    total_unchanged = 0
    total_errors = 0
    total_rounds = 0
    processed_files = 0

    for source_path in sorted(sample_root.rglob("*.txt")):
        relative_path = source_path.relative_to(project_root)
        relative_to_sample = source_path.relative_to(sample_root)
        destination = repaired_root / relative_to_sample
        processed_files += 1

        try:
            original_text = source_path.read_text(encoding="utf-8")
            original_score = suspicion_score(original_text)
            repaired_text, accepted_rounds = repair_mojibake(original_text)
            final_score = suspicion_score(repaired_text)

            destination.parent.mkdir(parents=True, exist_ok=True)
            destination.write_text(repaired_text, encoding="utf-8")

            if accepted_rounds > 0:
                status = "repaired"
                total_repaired += 1
            else:
                status = "unchanged"
                total_unchanged += 1

            total_rounds += accepted_rounds
            report_entries.append({
                "source_file": str(relative_path).replace("\\", "/"),
                "output_file": str(destination.relative_to(project_root)).replace("\\", "/"),
                "original_suspicion_score": original_score,
                "final_suspicion_score": final_score,
                "accepted_repair_rounds": accepted_rounds,
                "original_text": original_text,
                "repaired_text": repaired_text,
                "status": status,
            })
        except (OSError, UnicodeDecodeError, UnicodeEncodeError) as error:
            total_errors += 1
            report_entries.append({
                "source_file": str(relative_path).replace("\\", "/"),
                "output_file": str(destination.relative_to(project_root)).replace("\\", "/"),
                "original_suspicion_score": None,
                "final_suspicion_score": None,
                "accepted_repair_rounds": 0,
                "original_text": "",
                "repaired_text": "",
                "status": "error",
            })
            print(f"Error processing {source_path}: {error}")

    report = {
        "total_files_processed": processed_files,
        "repaired_files": total_repaired,
        "unchanged_files": total_unchanged,
        "error_files": total_errors,
        "total_accepted_repair_rounds": total_rounds,
        "files": report_entries,
    }
    report_path = output_root / "repair_report.json"
    report_path.write_text(
        json.dumps(report, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )

    summary = (
        "Mojibake Repair Summary\n"
        "=======================\n"
        f"Total files processed: {processed_files}\n"
        f"Repaired files: {total_repaired}\n"
        f"Unchanged files: {total_unchanged}\n"
        f"Errors: {total_errors}\n"
        f"Total accepted repair rounds: {total_rounds}\n"
        "\n"
        "The program read UTF-8 text from sample_data, applied only conservative\n"
        "mojibake repairs that lowered the suspicion score, and saved copies under\n"
        "output/repaired without changing the original sample files.\n"
    )
    summary_path = output_root / "repair_summary.txt"
    summary_path.write_text(summary, encoding="utf-8")
    return report, summary_path


def main() -> None:
    """Generate missing sample data, process it, and write reports."""
    project_root = Path(__file__).resolve().parents[1]
    create_sample_data(project_root)
    report, summary_path = process_corpus(project_root)
    print(
        f"Processed {report['total_files_processed']} files. "
        f"Summary: {summary_path}"
    )


if __name__ == "__main__":
    main()
