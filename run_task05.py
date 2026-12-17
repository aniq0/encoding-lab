import json
import sys
from collections import defaultdict
from pathlib import Path

from encoding_lab.t05_normalize import clean_document, fingerprint


PROJECT_ROOT = Path(__file__).resolve().parent
SAMPLE_DIR = PROJECT_ROOT / "sample_data" / "task05"
OUTPUT_DIR = PROJECT_ROOT / "output"
CLEANED_DIR = OUTPUT_DIR / "cleaned_documents"
SAMPLE_NAMES = [
    "document_01_nfc.txt",
    "document_02_decomposed.txt",
    "document_03_invisible.txt",
    "document_04_whitespace.txt",
    "document_05_urdu.txt",
    "document_06_content_changed.txt",
]


def read_utf8(path: Path) -> str:
    try:
        return path.read_text(encoding="utf-8")
    except UnicodeDecodeError as error:
        raise RuntimeError(
            "Could not decode {!s} as UTF-8: {!s}".format(path, error)
        ) from error
    except OSError as error:
        raise RuntimeError("Could not read {!s}: {!s}".format(path, error)) from error


def write_utf8(path: Path, text: str) -> None:
    try:
        path.write_text(text, encoding="utf-8")
    except OSError as error:
        raise RuntimeError("Could not write {!s}: {!s}".format(path, error)) from error


def write_json(path: Path, value: object) -> None:
    try:
        path.write_text(
            json.dumps(value, ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8",
        )
    except OSError as error:
        raise RuntimeError("Could not write {!s}: {!s}".format(path, error)) from error


def main() -> int:
    missing_files = [name for name in SAMPLE_NAMES if not (SAMPLE_DIR / name).exists()]
    if missing_files:
        print("Error: missing sample files:")
        for name in missing_files:
            print("  " + name)
        return 1

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    CLEANED_DIR.mkdir(parents=True, exist_ok=True)

    fingerprint_records = {}
    report_records = {}
    groups = defaultdict(list)

    for name in SAMPLE_NAMES:
        source_path = SAMPLE_DIR / name
        original = read_utf8(source_path)
        cleaned = clean_document(original)
        digest = fingerprint(original)

        cleaned_path = CLEANED_DIR / name
        write_utf8(cleaned_path, cleaned)

        fingerprint_records[name] = {
            "sha256": digest,
            "cleaned_file": "cleaned_documents/" + name,
        }
        report_records[name] = {
            "source_file": "sample_data/task05/" + name,
            "cleaned_file": "cleaned_documents/" + name,
            "original_characters": len(original),
            "cleaned_characters": len(cleaned),
            "characters_removed": len(original) - len(cleaned),
            "sha256": digest,
            "changed_by_cleaning": original != cleaned,
        }
        groups[digest].append(name)

    write_json(OUTPUT_DIR / "fingerprints.json", fingerprint_records)

    equivalent_groups = []
    for digest, names in groups.items():
        if len(names) > 1:
            equivalent_groups.append({"sha256": digest, "documents": names})

    for digest, names in groups.items():
        for name in names:
            report_records[name]["equivalent_documents"] = [
                other_name for other_name in names if other_name != name
            ]

    normalization_report = {
        "normalization_form": "NFC",
        "sample_count": len(SAMPLE_NAMES),
        "documents": report_records,
        "equivalent_groups": equivalent_groups,
    }
    write_json(OUTPUT_DIR / "normalization_report.json", normalization_report)

    summary_lines = [
        "Task 05 Unicode Normalization and Fingerprints",
        "Processed documents: {}".format(len(SAMPLE_NAMES)),
        "",
        "Fingerprints:",
    ]
    for name in SAMPLE_NAMES:
        summary_lines.append(
            "{}  {}".format(fingerprint_records[name]["sha256"], name)
        )

    summary_lines.append("")
    summary_lines.append("Equivalent documents:")
    if equivalent_groups:
        for group in equivalent_groups:
            summary_lines.append(
                "{}: {}".format(group["sha256"], ", ".join(group["documents"]))
            )
    else:
        summary_lines.append("None")

    summary_lines.append("")
    write_utf8(OUTPUT_DIR / "summary.txt", "\n".join(summary_lines))

    print("Task 05 processed {} documents.".format(len(SAMPLE_NAMES)))
    for name in SAMPLE_NAMES:
        print("{}  {}".format(fingerprint_records[name]["sha256"], name))
    print("")
    if equivalent_groups:
        print("Equivalent groups:")
        for group in equivalent_groups:
            print("  " + ", ".join(group["documents"]))
    else:
        print("Equivalent groups: none")
    print("Cleaned files: {}".format(CLEANED_DIR))
    print("Report files:")
    print("  {}".format(OUTPUT_DIR / "fingerprints.json"))
    print("  {}".format(OUTPUT_DIR / "normalization_report.json"))
    print("  {}".format(OUTPUT_DIR / "summary.txt"))

    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except RuntimeError as error:
        print("Error: {}".format(error), file=sys.stderr)
        raise SystemExit(1)
