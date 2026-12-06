from __future__ import annotations

import re
from collections import OrderedDict

from .models import CrashEvent, Frame, Guide

FRAMEWORK_PATH = re.compile(
    r"(site-packages|dist-packages|node_modules|/usr/lib|/usr/share|/usr/local/lib|"
    r"java\.base|jdk\.internal|/usr/local/go/|/go/src/|/rustc/|lib/python\d|"
    r"<frozen |<string>|\[GCC|\[stack)"
)

RULES: list[tuple[str, str, list[str]]] = [
    (
        "NullPointerException",
        "A null/undefined reference was used where an object was required, so the code tried to call a method or read a property on nothing.",
        [
            "Find the first frame in your own code and inspect the object it operates on; it is null at that point.",
            "Add an explicit null/None check (or Optional/guard clause) before dereferencing.",
            "Trace where the value was assigned to see why it was never initialized.",
        ],
    ),
    (
        "AttributeError",
        "The code accessed an attribute or method that does not exist on the object (often because the object is None or of an unexpected type).",
        [
            "Check the type of the object at the failing line (print/log it) and confirm the attribute name spelling.",
            "If the object may be None, add a guard or use getattr with a default.",
        ],
    ),
    (
        "KeyError",
        "The code looked up a dictionary key that does not exist.",
        [
            "Use dict.get(key) with a default, or check `key in dict` before access.",
            "Log the available keys to see what the data actually contains at runtime.",
        ],
    ),
    (
        "IndexError",
        "The code accessed a list/array index that is out of range (the collection is shorter than expected).",
        [
            "Check the length of the collection before indexing, or iterate instead of indexing.",
            "Verify upstream code that populates the collection did not silently drop elements.",
        ],
    ),
    (
        "FileNotFoundError",
        "The program tried to open a file path that does not exist.",
        [
            "Print the resolved absolute path and confirm it exists in the runtime environment.",
            "Check for relative-path assumptions (working directory) and environment-specific config.",
        ],
    ),
    (
        "PermissionError",
        "The process lacks OS-level permission for the file or operation.",
        [
            "Check file/directory permissions and the user the process runs as.",
            "Avoid writing to system locations; use a user-writable directory.",
        ],
    ),
    (
        "ValueError",
        "A value was passed that cannot be interpreted as the expected type/format (e.g. int('abc')).",
        [
            "Validate and sanitize the input before converting it.",
            "Wrap the conversion in try/except and produce a clear error message with the offending value.",
        ],
    ),
    (
        "TypeError",
        "An operation was applied to an object of the wrong type (e.g. calling a non-callable, concatenating incompatible types, or reading a property of undefined/null).",
        [
            "Inspect the actual type of the value at the failing line.",
            "Add a guard that checks the value is defined and of the expected type before use.",
        ],
    ),
    (
        "ReferenceError",
        "The code referenced a variable that is not defined in the current scope.",
        [
            "Check the variable name for typos and confirm it is declared/imported before use.",
            "Watch for scope issues (variable used outside its block or before initialization).",
        ],
    ),
    (
        "ZeroDivisionError",
        "The code divided by zero.",
        [
            "Guard the denominator: check it is non-zero before dividing.",
            "Decide the intended behavior when the denominator is zero and handle it explicitly.",
        ],
    ),
    (
        "RecursionError",
        "A function called itself (directly or indirectly) too many times and exhausted the call stack.",
        [
            "Add a base case that actually terminates the recursion.",
            "Convert the recursion to an iterative loop if depth is unbounded.",
        ],
    ),
    (
        "ConnectionError",
        "A network connection failed (refused, reset, DNS failure, or unreachable host).",
        [
            "Verify the host, port, and scheme in the connection config.",
            "Add retry with backoff and a clear error when the service is down.",
            "Check firewall/proxy settings and whether the service is actually running.",
        ],
    ),
    (
        "TimeoutError",
        "An operation did not complete within the allowed time.",
        [
            "Increase the timeout or make the operation faster/async.",
            "Check whether the remote service is overloaded or the query is too expensive.",
        ],
    ),
    (
        "ModuleNotFoundError",
        "Python could not find an imported module (not installed, wrong environment, or name typo).",
        [
            "Install the missing package in the active environment (check you are in the right venv).",
            "Verify the module name spelling and that it is on PYTHONPATH.",
        ],
    ),
    (
        "ImportError",
        "A module was found but could not be imported (missing symbol or broken dependency).",
        [
            "Check the exact symbol being imported against the installed package version.",
            "Reinstall or pin the dependency version.",
        ],
    ),
    (
        "SyntaxError",
        "The source code has a syntax error and could not be parsed.",
        [
            "Fix the reported line/column; the parser message usually names the problem.",
            "Re-run the formatter/linter to catch the issue before execution.",
        ],
    ),
    (
        "MemoryError",
        "The process ran out of memory.",
        [
            "Profile memory usage; look for unbounded growth (caches, lists, retained references).",
            "Process data in chunks/streams instead of loading everything at once.",
        ],
    ),
    (
        "AssertionError",
        "An assert statement failed, meaning an assumed invariant did not hold.",
        [
            "Inspect the values involved in the assertion at the failing line.",
            "Decide whether the assumption or the code producing the values is wrong.",
        ],
    ),
    (
        "RangeError",
        "A value exceeded an allowed range (for example, maximum call stack size exceeded).",
        [
            "If it is stack overflow, find the unbounded recursion and add a base case.",
            "Otherwise validate the value against its allowed range before use.",
        ],
    ),
    (
        "nil pointer dereference",
        "Go code dereferenced a nil pointer.",
        [
            "Check the pointer is initialized before use; add a nil check.",
            "Verify map lookups that return a zero-value pointer (use the comma-ok form).",
        ],
    ),
    (
        "index out of range",
        "Go code accessed a slice index outside its bounds.",
        [
            "Check len(slice) before indexing.",
            "Clamp the index or validate input that determines the index.",
        ],
    ),
    (
        "unwrap on",
        "Rust code called unwrap/expect on a None or Err value, which panicked.",
        [
            "Replace unwrap with match/if let or ? to propagate the error gracefully.",
            "Check why the Option/Result was empty at that point.",
        ],
    ),
    (
        "out of bounds",
        "Rust code indexed a collection outside its valid range.",
        [
            "Use .get(index) which returns an Option instead of panicking.",
            "Validate the index against the collection length.",
        ],
    ),
    (
        "overflow",
        "Rust arithmetic overflowed in debug mode and panicked.",
        [
            "Use wrapping_*/checked_* arithmetic if overflow is expected.",
            "Validate input ranges before arithmetic.",
        ],
    ),
]

FALLBACK_EXPLANATION = (
    "An error was raised and the program stopped. Read the message and the top frames "
    "of your own code to see what the program was doing when it failed."
)
FALLBACK_FIXES = [
    "Start at the first stack frame that belongs to your code (not a library).",
    "Reproduce the crash locally with the same inputs, then step through that frame.",
    "Add logging around the failing call to capture the actual values involved.",
]


def _match_rule(event: CrashEvent) -> tuple[str, list[str]] | None:
    haystack = f"{event.exception_type} {event.message}".lower()
    for needle, explanation, fixes in RULES:
        if needle.lower() in haystack:
            return explanation, fixes
    return None


def most_likely_culprit(frames: list[Frame]) -> Frame | None:
    """First frame that does not look like framework/library internals."""
    for frame in frames:
        if not FRAMEWORK_PATH.search(frame.file) and not FRAMEWORK_PATH.search(frame.function):
            return frame
    return frames[0] if frames else None


def _summary(event: CrashEvent) -> str:
    msg = f": {event.message}" if event.message else ""
    where = ""
    culprit = most_likely_culprit(event.frames)
    if culprit is not None:
        where = f" in `{culprit.function}` ({culprit.location()})"
    return f"**{event.exception_type}**{msg} — surfaced{where}."


def _checklist(event: CrashEvent) -> list[str]:
    items = [
        "Reproduce the crash with the same inputs that produced this log.",
        f"Set a breakpoint (or add a print) at `{event.frames[0].location()}`."
        if event.frames
        else "Locate the first frame of your own code in the trace.",
        "Inspect the values of the variables involved at the failing frame.",
        "Apply one suggested fix, re-run, and confirm the crash no longer occurs.",
    ]
    return items


def synthesize(event: CrashEvent, occurrences: int = 1, sources: list[str] | None = None) -> Guide:
    rule = _match_rule(event)
    explanation = rule[0] if rule else FALLBACK_EXPLANATION
    fixes = list(rule[1]) if rule else list(FALLBACK_FIXES)
    if event.message and len(event.message) < 200:
        explanation += f' The reported message was: "{event.message}".'
    return Guide(
        event=event,
        summary=_summary(event),
        explanation=explanation,
        culprit=most_likely_culprit(event.frames),
        fixes=fixes,
        checklist=_checklist(event),
        occurrences=occurrences,
        related_sources=list(sources or []),
    )


def group_events(events: list[CrashEvent]) -> list[Guide]:
    """Group events by signature and synthesize one guide per group."""
    groups: OrderedDict[str, list[CrashEvent]] = OrderedDict()
    for event in events:
        groups.setdefault(event.signature, []).append(event)
    guides: list[Guide] = []
    for signature, members in groups.items():
        sources = sorted({m.source for m in members if m.source})
        guides.append(synthesize(members[0], occurrences=len(members), sources=sources))
    return guides
