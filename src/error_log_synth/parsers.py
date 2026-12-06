from __future__ import annotations

import re

from .models import CrashEvent, Frame

_PY_HEADER = re.compile(r"^Traceback \(most recent call last\):")
_PY_FRAME = re.compile(r'^\s*File "(?P<file>.+?)", line (?P<line>\d+), in (?P<func>.+)$')
_PY_EXC = re.compile(r"^(?P<exc>[A-Za-z_][\w.]*(?:Error|Exception|Interrupt|Exit|Warning)?):?\s*(?P<msg>.*)$")

_JVM_HEADER = re.compile(r'^(?:Exception in thread "[^"]+"\s+)?(?P<exc>[\w.$]+(?:Exception|Error))(?::\s*(?P<msg>.*))?$')
_JVM_FRAME = re.compile(r"^\s*at (?P<func>[\w.$]+\.[\w$<>]+)\((?P<file>[\w.$]+\.java):(?P<line>\d+)\)")
_JVM_FRAME_NATIVE = re.compile(r"^\s*at (?P<func>[\w.$]+\.[\w$<>]+)\((?P<file>Native Method|Unknown Source)\)")

_NODE_HEADER = re.compile(r"^(?P<exc>\w*(?:Error|Exception)):\s*(?P<msg>.*)$")
_NODE_FRAME = re.compile(r"^\s*at (?:(?P<func>.+?) \()?(?P<file>[^()]+?):(?P<line>\d+):(?P<col>\d+)\)?$")

_GO_HEADER = re.compile(r"^panic:\s*(?P<msg>.*)$")
_GO_FRAME = re.compile(r"^(?P<func>[\w./~]+(?:\.[\w.]+)*)\([^)]*\)")

_RUST_HEADER = re.compile(r"^thread '(?P<thread>[^']+)' panicked at (?P<msg>.+?), (?P<file>.+?):(?P<line>\d+):(?P<col>\d+)")
_RUST_FRAME = re.compile(r"^\s*\d+:\s+(?P<func>[\w:<>]+)\s*$")

_DOTNET_HEADER = re.compile(r"^(?:Unhandled exception\.\s+)?(?P<exc>System\.[\w.]+(?:Exception|Error))(?::\s*(?P<msg>.*))?$")
_DOTNET_FRAME = re.compile(r"^\s*at (?P<func>[\w.<>]+)\((?:[^)]*)\)(?: in (?P<file>.+?):line (?P<line>\d+))?")

_GENERIC_ERROR = re.compile(
    r"(?i)\b(?P<level>FATAL|CRITICAL|ERROR|SEVERE|PANIC)\b[:\s]+(?P<msg>.+)$"
)


def parse_text(text: str, source: str = "") -> list[CrashEvent]:
    """Parse raw log text into crash events, trying each known format."""
    for parser in (_parse_python, _parse_go, _parse_rust, _parse_node, _parse_jvm, _parse_dotnet, _parse_generic):
        events = parser(text, source)
        if events:
            return events
    return []


def _parse_python(text: str, source: str) -> list[CrashEvent]:
    blocks = re.split(r"(?=^Traceback \(most recent call last\):)", text, flags=re.M)
    events: list[CrashEvent] = []
    for block in blocks:
        if not _PY_HEADER.search(block):
            continue
        frames: list[Frame] = []
        exc_type = ""
        msg = ""
        for line in block.splitlines():
            m = _PY_FRAME.match(line)
            if m:
                frames.append(
                    Frame(
                        function=m.group("func"),
                        file=m.group("file"),
                        line=int(m.group("line")),
                        raw=line.strip(),
                    )
                )
                continue
            stripped = line.strip()
            if stripped and not stripped.startswith("File ") and frames:
                em = _PY_EXC.match(stripped)
                if em and em.group("exc"):
                    exc_type = em.group("exc").split(".")[-1]
                    msg = em.group("msg").strip()
        if exc_type or frames:
            events.append(
                CrashEvent(
                    ecosystem="python",
                    exception_type=exc_type or "UnknownError",
                    message=msg,
                    frames=frames,
                    source=source,
                    raw=block.strip(),
                )
            )
    return events


def _parse_go(text: str, source: str) -> list[CrashEvent]:
    lines = text.splitlines()
    header_idx = next((i for i, ln in enumerate(lines) if _GO_HEADER.match(ln)), None)
    if header_idx is None:
        return []
    msg = _GO_HEADER.match(lines[header_idx]).group("msg").strip()
    frames: list[Frame] = []
    for ln in lines[header_idx + 1 :]:
        if not ln.strip():
            continue
        m = _GO_FRAME.match(ln.strip())
        if m and m.group("func"):
            frames.append(Frame(function=m.group("func"), file="", raw=ln.strip()))
            continue
        fm = re.match(r"^\s*(?P<file>.+?):(?P<line>\d+)(?: \+0x[0-9a-f]+)?\s*$", ln)
        if fm and frames:
            frames[-1].file = fm.group("file")
            frames[-1].line = int(fm.group("line"))
    exc_type = f"panic: {msg}" if msg else "panic"
    return [
        CrashEvent(
            ecosystem="go",
            exception_type=exc_type,
            message=msg,
            frames=frames,
            source=source,
            raw=text.strip(),
        )
    ]


def _parse_rust(text: str, source: str) -> list[CrashEvent]:
    m = None
    for ln in text.splitlines():
        m = _RUST_HEADER.match(ln.strip())
        if m:
            break
    if not m:
        return []
    frames: list[Frame] = []
    for ln in text.splitlines():
        fm = _RUST_FRAME.match(ln)
        if fm:
            frames.append(Frame(function=fm.group("func"), file="", raw=ln.strip()))
    if frames:
        frames[0].file = m.group("file")
        frames[0].line = int(m.group("line"))
    msg = m.group("msg").strip().strip("'\"")
    exc_type = re.split(r":\s", msg, maxsplit=1)[0].strip() or "panic"
    return [
        CrashEvent(
            ecosystem="rust",
            exception_type=exc_type,
            message=msg,
            frames=frames,
            source=source,
            raw=text.strip(),
        )
    ]


def _parse_jvm(text: str, source: str) -> list[CrashEvent]:
    lines = text.splitlines()

    def _is_jvm_header(ln: str) -> bool:
        stripped = ln.strip()
        if stripped.startswith("Exception in thread"):
            return True
        m = _JVM_HEADER.match(stripped)
        return bool(m and "." in m.group("exc"))

    header_idx = next((i for i, ln in enumerate(lines) if _is_jvm_header(ln)), None)
    if header_idx is None:
        return []
    hm = _JVM_HEADER.match(lines[header_idx].strip())
    exc_type = hm.group("exc").split(".")[-1]
    msg = (hm.group("msg") or "").strip()
    frames: list[Frame] = []
    for ln in lines[header_idx + 1 :]:
        m = _JVM_FRAME.match(ln)
        if m:
            frames.append(
                Frame(
                    function=m.group("func"),
                    file=f"{m.group('file')}",
                    line=int(m.group("line")),
                    raw=ln.strip(),
                )
            )
            continue
        m = _JVM_FRAME_NATIVE.match(ln)
        if m:
            frames.append(Frame(function=m.group("func"), file=m.group("file"), raw=ln.strip()))
    return [
        CrashEvent(
            ecosystem="jvm",
            exception_type=exc_type,
            message=msg,
            frames=frames,
            source=source,
            raw=text.strip(),
        )
    ]


def _parse_node(text: str, source: str) -> list[CrashEvent]:
    lines = text.splitlines()
    header_idx = next(
        (
            i
            for i, ln in enumerate(lines)
            if _NODE_HEADER.match(ln.strip()) and not ln.strip().startswith("at ")
        ),
        None,
    )
    if header_idx is None:
        return []
    hm = _NODE_HEADER.match(lines[header_idx].strip())
    frames: list[Frame] = []
    for ln in lines[header_idx + 1 :]:
        m = _NODE_FRAME.match(ln)
        if m:
            frames.append(
                Frame(
                    function=(m.group("func") or "<anonymous>").strip(),
                    file=m.group("file").strip(),
                    line=int(m.group("line")),
                    raw=ln.strip(),
                )
            )
    return [
        CrashEvent(
            ecosystem="javascript",
            exception_type=hm.group("exc"),
            message=hm.group("msg").strip(),
            frames=frames,
            source=source,
            raw=text.strip(),
        )
    ]


def _parse_dotnet(text: str, source: str) -> list[CrashEvent]:
    lines = text.splitlines()
    header_idx = next(
        (i for i, ln in enumerate(lines) if _DOTNET_HEADER.match(ln.strip())),
        None,
    )
    if header_idx is None:
        return []
    hm = _DOTNET_HEADER.match(lines[header_idx].strip())
    frames: list[Frame] = []
    for ln in lines[header_idx + 1 :]:
        m = _DOTNET_FRAME.match(ln)
        if m:
            frames.append(
                Frame(
                    function=m.group("func"),
                    file=m.group("file") or "",
                    line=int(m.group("line")) if m.group("line") else None,
                    raw=ln.strip(),
                )
            )
    return [
        CrashEvent(
            ecosystem="dotnet",
            exception_type=hm.group("exc").split(".")[-1],
            message=(hm.group("msg") or "").strip(),
            frames=frames,
            source=source,
            raw=text.strip(),
        )
    ]


def _parse_generic(text: str, source: str) -> list[CrashEvent]:
    events: list[CrashEvent] = []
    for ln in text.splitlines():
        m = _GENERIC_ERROR.search(ln)
        if m:
            events.append(
                CrashEvent(
                    ecosystem="generic",
                    exception_type=m.group("level").upper(),
                    message=m.group("msg").strip(),
                    source=source,
                    raw=ln.strip(),
                )
            )
    return events
