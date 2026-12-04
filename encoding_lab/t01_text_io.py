import ast
import re
from pathlib import Path


def read_text_file(path: Path) -> str:
    """Read text as UTF-8, raising an error if the file is not valid UTF-8.

    Example:
        read_text_file(Path("greeting.txt")) returns "Hello, world!".
    """
    with path.open("r", encoding="utf-8", errors="strict", newline="") as file:
        return file.read()


def write_text_file(path: Path, text: str) -> None:
    """Write text as UTF-8, creating parent directories if needed.

    Example:
        write_text_file(Path("greeting.txt"), "Hello, world!") writes the greeting.
    """
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", errors="strict", newline="") as file:
        file.write(text)


def utf8_byte_length(text: str) -> int:
    """Return the number of bytes needed to encode a string as UTF-8.

    Example:
        utf8_byte_length("é") returns 2.
    """
    return len(text.encode("utf-8"))


def annotate_utf8_byte_lengths(text: str) -> str:
    """Prefix each whitespace-separated word with its UTF-8 byte length."""
    return re.sub(
        r"\S+",
        lambda match: (
            f"UTF-8 byte length: {utf8_byte_length(match.group())} | "
            f"{match.group()}"
        ),
        text,
    )


def find_unencoded_open_calls(source: str) -> list[int]:
    """Return line numbers where open() is called without an encoding.

    Example:
        find_unencoded_open_calls('open("notes.txt")') returns [1].
    """
    tree = ast.parse(source)
    flagged_lines: set[int] = set()

    for node in ast.walk(tree):
        if not isinstance(node, ast.Call):
            continue
        if not isinstance(node.func, ast.Name) or node.func.id != "open":
            continue

        if any(keyword.arg == "encoding" for keyword in node.keywords):
            continue

        mode = next(
            (keyword.value for keyword in node.keywords if keyword.arg == "mode"),
            node.args[1] if len(node.args) > 1 else None,
        )
        if (
            isinstance(mode, ast.Constant)
            and isinstance(mode.value, str)
            and "b" in mode.value
        ):
            continue

        flagged_lines.add(node.lineno)

    return sorted(flagged_lines)


if __name__ == "__main__":
    greeting_path = Path(__file__).with_name("greeting.txt")
    if not greeting_path.exists():
        greeting = "Hello, world!"
        write_text_file(greeting_path, greeting)
        print(f"Input file not found. Created a starter file: {greeting_path}")
    else: 
        greeting = read_text_file(greeting_path)
    print(greeting)
