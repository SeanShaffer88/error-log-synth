from __future__ import annotations

import argparse
import sys
from pathlib import Path

from . import __version__
from .collector import collect_inputs
from .parsers import parse_text
from .render import guide_filename, render_json, render_markdown_all
from .synthesizer import group_events


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="error-log-synth",
        description=(
            "Collect raw crash dumps and stack traces and condense them into "
            "structured, plain-English debugging guides for coding assistants."
        ),
    )
    parser.add_argument(
        "inputs",
        nargs="*",
        help="Log files or directories to scan. Use '-' or omit to read from stdin.",
    )
    parser.add_argument(
        "-f",
        "--format",
        choices=["markdown", "json"],
        default="markdown",
        help="Output format (default: markdown).",
    )
    parser.add_argument(
        "-o",
        "--out",
        metavar="DIR",
        help="Write one guide file per crash signature into DIR instead of stdout.",
    )
    parser.add_argument(
        "--no-group",
        action="store_true",
        help="Do not merge duplicate crash signatures; emit one guide per raw event.",
    )
    parser.add_argument(
        "--version",
        action="version",
        version=f"%(prog)s {__version__}",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        texts = collect_inputs(args.inputs)
    except FileNotFoundError as exc:
        print(f"error-log-synth: {exc}", file=sys.stderr)
        return 2

    from .models import CrashEvent
    from .synthesizer import synthesize

    events: list[CrashEvent] = []
    for source, text in texts:
        events.extend(parse_text(text, source=source))

    if args.no_group:
        guides = [synthesize(e) for e in events]
    else:
        guides = group_events(events)

    if not guides:
        print("No crash signatures found in the provided input.", file=sys.stderr)
        return 1

    if args.format == "json":
        output = render_json(guides)
        if args.out:
            out_dir = Path(args.out)
            out_dir.mkdir(parents=True, exist_ok=True)
            (out_dir / "report.json").write_text(output + "\n", encoding="utf-8")
        else:
            print(output)
        return 0

    if args.out:
        out_dir = Path(args.out)
        out_dir.mkdir(parents=True, exist_ok=True)
        from .render import render_markdown

        for i, guide in enumerate(guides, 1):
            (out_dir / guide_filename(guide, i)).write_text(
                render_markdown(guide, i), encoding="utf-8"
            )
        print(f"Wrote {len(guides)} guide(s) to {out_dir}/", file=sys.stderr)
    else:
        print(render_markdown_all(guides))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
