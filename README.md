# error-log-synth

Reads supported text logs and stack traces, then groups similar failures into plain-English debugging notes. It does not analyze binary crash dumps.

**On this page:** [Start here](#start-here) · [Guide](#help-and-reference)

## Start here

Feed it log files, a directory of logs, or stdin. It detects the stack-trace format (Python, JVM, Node.js, Go, Rust, .NET, or generic `ERROR` lines), extracts the exception and frames, groups duplicate crashes, and renders a self-contained debugging guide per unique signature — as Markdown for humans/coding assistants or JSON for pipelines.

## Install

```bash
pip install .
```

Or run without installing:

```bash
PYTHONPATH=src python -m error_log_synth <logs...>
```

## Help and reference

<details>
<summary>Usage and troubleshooting</summary>

## Usage

```bash
# Scan a directory of logs, print one Markdown report to stdout
error-log-synth logs/

# Pipe a crash dump via stdin
cat crash.dump | error-log-synth

# Machine-readable JSON for coding-assistant pipelines
error-log-synth -f json app.log

# Write one guide file per unique crash into a directory
error-log-synth -o guides/ logs/

# Emit one guide per raw event instead of merging duplicates
error-log-synth --no-group crash.log
```

## What each guide contains

- **TL;DR** — exception, message, and where it surfaced
- **What happened (plain English)** — rule-based explanation of the root cause
- **Condensed stack trace** — frames with `file:line`
- **Most likely culprit** — first frame in your own code (framework frames like `site-packages`/`node_modules` are skipped)
- **Suggested fixes** — concrete next steps for common error classes
- **Reproduction checklist** — steps to verify a fix
- **Raw excerpt** — the original log text for context

Duplicate crash signatures are merged with an occurrence count, and each guide lists every source file the signature was seen in.

## Supported formats

| Ecosystem | Example signature |
|---|---|
| Python | `Traceback (most recent call last):` … `KeyError: 'x'` |
| JVM / Java | `Exception in thread "main" java.lang.NullPointerException` + `at com.foo.Bar(Bar.java:42)` |
| Node.js / JS | `TypeError: ...` + `at fn (/path/file.js:10:5)` |
| Go | `panic: ...` + `main.main()` / `file.go:12` |
| Rust | `thread 'main' panicked at '...', src/main.rs:5:5` |
| .NET | `System.NullReferenceException` + `at Ns.Class.Method() in File.cs:line 42` |
| Generic | lines containing `ERROR` / `FATAL` / `CRITICAL` / `PANIC` / `SEVERE` |

See [`examples/`](examples/) for sample crash dumps in each format.

## License

MIT

</details>

<details>
<summary>Build, tests and automation</summary>

## Development

```bash
PYTHONPATH=src python -m unittest discover -s tests -v
```

</details>
