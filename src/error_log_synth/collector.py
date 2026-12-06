from __future__ import annotations

import sys
from pathlib import Path

TEXT_SUFFIXES = {
    "",
    ".log",
    ".txt",
    ".out",
    ".err",
    ".dump",
    ".trace",
    ".crash",
    ".stacktrace",
}
MAX_FILE_BYTES = 5 * 1024 * 1024


def collect_inputs(inputs: list[str]) -> list[tuple[str, str]]:
    """Read raw log text from files, directories, or stdin.

    Returns a list of ``(source_label, text)`` pairs.
    """
    texts: list[tuple[str, str]] = []
    if not inputs:
        inputs = ["-"]
    for raw in inputs:
        if raw == "-":
            texts.append(("<stdin>", sys.stdin.read()))
            continue
        path = Path(raw)
        if path.is_dir():
            for child in sorted(path.rglob("*")):
                if child.is_file() and _is_text_candidate(child):
                    texts.append((str(child), _read(child)))
        elif path.is_file():
            texts.append((str(path), _read(path)))
        else:
            raise FileNotFoundError(f"no such file or directory: {raw}")
    return texts


def _is_text_candidate(path: Path) -> bool:
    if path.suffix.lower() not in TEXT_SUFFIXES:
        return False
    try:
        return path.stat().st_size <= MAX_FILE_BYTES
    except OSError:
        return False


def _read(path: Path) -> str:
    return path.read_text(encoding="utf-8", errors="replace")
