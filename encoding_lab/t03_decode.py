from dataclasses import dataclass
import hashlib
import json
from pathlib import Path
import shutil


@dataclass
class DecodeResult:
    """Decoded text and metadata describing the decoding strategy used."""

    text: str
    encoding: str | None
    strict: bool
    replaced_count: int
    needs_review: bool


def decode_with_report(
    data: bytes,
    candidates: tuple[str, ...] = ("utf-8", "cp1252"),
) -> DecodeResult:
    """Try candidate codecs strictly, then recover with UTF-8 replacement."""
    for encoding in candidates:
        try:
            text = data.decode(encoding, errors="strict")
        except UnicodeDecodeError:
            continue
        return DecodeResult(
            text=text,
            encoding=encoding,
            strict=True,
            replaced_count=text.count("\ufffd"),
            needs_review=False,
        )

    text = data.decode("utf-8", errors="replace")
    return DecodeResult(
        text=text,
        encoding="utf-8",
        strict=False,
        replaced_count=text.count("\ufffd"),
        needs_review=True,
    )


def quarantine(source: Path, reason: str, quarantine_dir: Path) -> Path:
    """Copy a source file to quarantine and write its reason and checksum."""
    quarantine_dir.mkdir(parents=True, exist_ok=True)
    original_bytes = source.read_bytes()
    checksum = hashlib.sha256(original_bytes).hexdigest()

    quarantined_path = quarantine_dir / source.name
    shutil.copyfile(source, quarantined_path)

    sidecar_path = quarantine_dir / (source.name + ".json")
    sidecar = {
        "original": str(source),
        "reason": reason,
        "sha256": checksum,
    }
    with sidecar_path.open("w", encoding="utf-8") as sidecar_file:
        json.dump(sidecar, sidecar_file, indent=2)
        sidecar_file.write("\n")

    return quarantined_path


def process_directory(
    input_dir: Path,
    output_dir: Path,
    quarantine_dir: Path,
) -> Path:
    """Decode each direct input file, report results, and quarantine lossy files."""
    output_dir.mkdir(parents=True, exist_ok=True)
    report_path = output_dir / "report.jsonl"

    with report_path.open("w", encoding="utf-8") as report_file:
        for source in sorted(input_dir.iterdir()):
            if not source.is_file():
                continue

            result = decode_with_report(source.read_bytes())
            output_name = source.name if source.name.endswith(".txt") else source.name + ".txt"
            output_path = output_dir / output_name
            output_path.write_text(result.text, encoding="utf-8")

            if result.needs_review:
                reason = "Strict decoding failed for UTF-8 and cp1252; UTF-8 replacement fallback was used."
                quarantine(source, reason, quarantine_dir)

            record = {
                "file": source.name,
                "encoding": result.encoding,
                "strict": result.strict,
                "replaced_count": result.replaced_count,
                "needs_review": result.needs_review,
            }
            report_file.write(json.dumps(record) + "\n")

    return report_path
