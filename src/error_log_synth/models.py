from __future__ import annotations

from dataclasses import dataclass, field


@dataclass
class Frame:
    """A single stack frame."""

    function: str
    file: str
    line: int | None = None
    raw: str = ""

    def location(self) -> str:
        if self.line is not None:
            return f"{self.file}:{self.line}"
        return self.file


@dataclass
class CrashEvent:
    """A parsed crash / stack trace."""

    ecosystem: str
    exception_type: str
    message: str
    frames: list[Frame] = field(default_factory=list)
    source: str = ""
    raw: str = ""

    @property
    def signature(self) -> str:
        """Stable identity used for grouping duplicate crashes."""
        top = self.frames[0] if self.frames else None
        loc = top.location() if top else ""
        return f"{self.exception_type} @ {loc}"


@dataclass
class Guide:
    """A synthesized plain-English debugging guide for one crash signature."""

    event: CrashEvent
    summary: str
    explanation: str
    culprit: Frame | None
    fixes: list[str]
    checklist: list[str]
    occurrences: int = 1
    related_sources: list[str] = field(default_factory=list)

    @property
    def title(self) -> str:
        return self.event.exception_type or "Unknown error"
