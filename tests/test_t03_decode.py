import hashlib
import json
from dataclasses import is_dataclass
from pathlib import Path
import pytest 
from encoding_lab.t03_decode import (
    DecodeResult,
    decode_with_report,
    process_directory,
    quarantine,
)


def test_decode_result_fields_and_types() -> None:
    result = decode_with_report(b"already decoded")

    assert is_dataclass(result)
    assert isinstance(result, DecodeResult)
    assert isinstance(result.text, str)
    assert isinstance(result.encoding, str)
    assert isinstance(result.strict, bool)
    assert isinstance(result.replaced_count, int)
    assert isinstance(result.needs_review, bool)


def test_valid_utf8_decodes_strictly() -> None:
    result = decode_with_report("Hello, नमस्ते".encode("utf-8"))

    assert result == DecodeResult("Hello, नमस्ते", "utf-8", True, 0, False)


def test_cp1252_is_selected_after_utf8_fails() -> None:
    data = b"Price: \x80"
    with pytest.raises(UnicodeDecodeError):
        data.decode("utf-8", errors="strict")

    result = decode_with_report(data)

    assert result == DecodeResult("Price: €", "cp1252", True, 0, False)


@pytest.mark.parametrize("invalid_byte", (b"\x81", b"\x8d", b"\x9d"))
def test_invalid_bytes_use_lossy_utf8_fallback(invalid_byte: bytes) -> None:
    data = b"before " + invalid_byte + b" after"
    with pytest.raises(UnicodeDecodeError):
        data.decode("utf-8", errors="strict")
    with pytest.raises(UnicodeDecodeError):
        data.decode("cp1252", errors="strict")

    result = decode_with_report(data)

    assert result.encoding == "utf-8"
    assert result.strict is False
    assert result.needs_review is True
    assert result.replaced_count == 1
    assert result.text == "before \ufffd after"


def test_empty_bytes_decode_as_utf8() -> None:
    result = decode_with_report(b"")

    assert result == DecodeResult("", "utf-8", True, 0, False)


def test_replacement_count_is_actual_text_count() -> None:
    result = decode_with_report("\ufffd valid \ufffd".encode("utf-8"))

    assert result.strict is True
    assert result.replaced_count == 2


def test_custom_candidate_order_selects_first_success() -> None:
    result = decode_with_report(b"plain ASCII", candidates=("cp1252", "utf-8"))

    assert result.encoding == "cp1252"
    assert result.strict is True


def test_quarantine_copies_source_and_writes_checksum(tmp_path: Path) -> None:
    source = tmp_path / "source.bin"
    original = b"original bytes \x81"
    source.write_bytes(original)
    quarantine_dir = tmp_path / "nested" / "quarantine"

    copied_path = quarantine(source, "decode failed", quarantine_dir)

    assert quarantine_dir.is_dir()
    assert source.exists()
    assert source.read_bytes() == original
    assert copied_path.exists()
    assert copied_path.read_bytes() == original
    sidecar = json.loads((quarantine_dir / "source.bin.json").read_text(encoding="utf-8"))
    assert sidecar == {
        "original": str(source),
        "reason": "decode failed",
        "sha256": hashlib.sha256(original).hexdigest(),
    }


def test_process_directory_writes_outputs_and_overwrites_report(tmp_path: Path) -> None:
    input_dir = tmp_path / "input"
    input_dir.mkdir()
    (input_dir / "good.txt").write_bytes(b"hello")
    (input_dir / "legacy.txt").write_bytes(b"price \x80")
    (input_dir / "broken.txt").write_bytes(b"bad \x81 data")
    (input_dir / "nested").mkdir()
    output_dir = tmp_path / "output"
    quarantine_dir = tmp_path / "quarantine"

    report_path = process_directory(input_dir, output_dir, quarantine_dir)
    first_report = report_path.read_text(encoding="utf-8")
    assert process_directory(input_dir, output_dir, quarantine_dir) == report_path
    second_report = report_path.read_text(encoding="utf-8")

    records = [json.loads(line) for line in second_report.splitlines()]
    assert len(records) == 3
    assert len(first_report.splitlines()) == len(records)
    assert {record["file"] for record in records} == {"good.txt", "legacy.txt", "broken.txt"}
    assert all(
        set(record) == {"file", "encoding", "strict", "replaced_count", "needs_review"}
        for record in records
    )
    assert (output_dir / "good.txt").read_text(encoding="utf-8") == "hello"
    assert (output_dir / "legacy.txt").read_text(encoding="utf-8") == "price €"
    assert (output_dir / "broken.txt").read_text(encoding="utf-8") == "bad \ufffd data"
    assert not (output_dir / "good.txt.txt").exists()
    assert (quarantine_dir / "broken.txt").read_bytes() == (input_dir / "broken.txt").read_bytes()
    assert sum(record["needs_review"] for record in records) == 1


def test_processes_all_existing_sample_categories(tmp_path: Path) -> None:
    project_root = Path(__file__).resolve().parents[1]
    sample_root = project_root / "sample_data"
    expected_counts = {"utf8": 5, "cp1252": 5, "corrupted": 3}
    original_bytes = {
        path: path.read_bytes()
        for path in sample_root.rglob("*")
        if path.is_file()
    }
    results = {}

    for category, expected_count in expected_counts.items():
        report_path = process_directory(
            sample_root / category,
            tmp_path / "output" / category,
            tmp_path / "quarantine",
        )
        records = [json.loads(line) for line in report_path.read_text(encoding="utf-8").splitlines()]
        assert len(records) == expected_count
        results[category] = records

    assert all(record["strict"] and not record["needs_review"] for record in results["utf8"])
    assert all(record["encoding"] == "utf-8" for record in results["utf8"])
    assert all(record["strict"] and not record["needs_review"] for record in results["cp1252"])
    assert all(record["encoding"] == "cp1252" for record in results["cp1252"])
    assert all(not record["strict"] and record["needs_review"] for record in results["corrupted"])
    assert all(record["encoding"] == "utf-8" for record in results["corrupted"])

    quarantined_files = list((tmp_path / "quarantine").glob("corrupted_*.txt"))
    sidecars = list((tmp_path / "quarantine").glob("corrupted_*.txt.json"))
    assert len(quarantined_files) == 3
    assert len(sidecars) == 3
    for original, original_data in original_bytes.items():
        assert original.read_bytes() == original_data
    for sidecar_path in sidecars:
        sidecar = json.loads(sidecar_path.read_text(encoding="utf-8"))
        original_path = Path(sidecar["original"])
        assert sidecar["sha256"] == hashlib.sha256(original_path.read_bytes()).hexdigest()

    for category in expected_counts:
        report_path = process_directory(
            sample_root / category,
            tmp_path / "output" / category,
            tmp_path / "quarantine",
        )
        assert len(report_path.read_text(encoding="utf-8").splitlines()) == expected_counts[category]
