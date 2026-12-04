import unicodedata
from pathlib import Path

from encoding_lab.t01_text_io import utf8_byte_length, write_text_file


SAMPLES = [
    ("Hello, world!", "Hello, world!"),
    (unicodedata.normalize("NFC", "é"), "é"),
    (unicodedata.normalize("NFD", "é"), "é (NFD)"),
    ("مرحبا", "مرحبا"),
    ("नमस्ते", "नमस्ते"),
    ("你好", "你好"),
    ("😀", "😀"),
]


def build_report() -> str:
    """Create a readable report of the samples' UTF-8 byte representations."""
    report_lines = ["UTF-8 BYTE LENGTH REPORT", ""]
    total_byte_length = 0

    for sample_number, (text, display_text) in enumerate(SAMPLES, start=1):
        byte_length = utf8_byte_length(text)
        total_byte_length += byte_length

        report_lines.extend(
            [
                f"Sample {sample_number}:",
                f"Text: {display_text}",
                f"UTF-8 Byte Length: {byte_length}",
                f"Explanation: This sample occupies {byte_length} bytes in UTF-8.",
                "",
            ]
        )

    report_lines.append(f"TOTAL UTF-8 BYTE LENGTH: {total_byte_length}")
    return "\n".join(report_lines) + "\n"


def main() -> None:
    output_path = Path(__file__).parent / "output" / "utf8_byte_report.txt"
    write_text_file(output_path, build_report())
    print(f"UTF-8 report written to: {output_path}")


if __name__ == "__main__":
    main()