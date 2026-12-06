from __future__ import annotations

import json
import re
from dataclasses import asdict

from .models import Guide


def _slug(text: str, max_len: int = 40) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")
    return slug[:max_len].strip("-") or "guide"


def render_markdown(guide: Guide, index: int) -> str:
    event = guide.event
    lines: list[str] = []
    lines.append(f"# Debugging Guide {index}: `{guide.title}`")
    lines.append("")
    meta = [f"**Ecosystem:** {event.ecosystem}", f"**Occurrences:** {guide.occurrences}"]
    if guide.related_sources:
        meta.append(f"**Seen in:** {', '.join(f'`{s}`' for s in guide.related_sources)}")
    lines.append(" · ".join(meta))
    lines.append("")
    lines.append("## TL;DR")
    lines.append("")
    lines.append(guide.summary)
    lines.append("")
    lines.append("## What happened (plain English)")
    lines.append("")
    lines.append(guide.explanation)
    lines.append("")
    lines.append("## Condensed stack trace")
    lines.append("")
    if event.frames:
        for i, frame in enumerate(event.frames, 1):
            lines.append(f"{i}. `{frame.function}` — {frame.location()}")
    else:
        lines.append("_No stack frames were captured; see the raw log excerpt below._")
    lines.append("")
    lines.append("## Most likely culprit")
    lines.append("")
    if guide.culprit is not None:
        c = guide.culprit
        lines.append(f"`{c.function}` at `{c.location()}` — this is the first frame in your own code.")
    else:
        lines.append("_No frames available to pinpoint a culprit._")
    lines.append("")
    lines.append("## Suggested fixes")
    lines.append("")
    for fix in guide.fixes:
        lines.append(f"- {fix}")
    lines.append("")
    lines.append("## Reproduction checklist")
    lines.append("")
    for item in guide.checklist:
        lines.append(f"- [ ] {item}")
    lines.append("")
    lines.append("## Raw excerpt")
    lines.append("")
    lines.append("```")
    excerpt = event.raw.strip()
    if len(excerpt) > 2000:
        excerpt = excerpt[:2000] + "\n... (truncated)"
    lines.append(excerpt or "(empty)")
    lines.append("```")
    lines.append("")
    return "\n".join(lines)


def render_markdown_all(guides: list[Guide]) -> str:
    header = [
        "# Error Log Synthesis Report",
        "",
        f"{len(guides)} unique crash signature(s) found. Each section below is a self-contained debugging guide.",
        "",
        "---",
        "",
    ]
    body = [render_markdown(g, i) for i, g in enumerate(guides, 1)]
    return "\n".join(header) + "\n".join(body)


def guide_to_dict(guide: Guide) -> dict:
    data = asdict(guide)
    data["title"] = guide.title
    data["signature"] = guide.event.signature
    return data


def render_json(guides: list[Guide]) -> str:
    return json.dumps(
        {"report": {"unique_signatures": len(guides)}, "guides": [guide_to_dict(g) for g in guides]},
        indent=2,
    )


def guide_filename(guide: Guide, index: int) -> str:
    return f"guide-{index:03d}-{_slug(guide.title)}.md"
