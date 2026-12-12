# Roadmap

## Available now

The tool groups repeated failures from supported text logs and writes a Markdown or JSON report. It can read logs from a file, directory, or standard input. It does not read binary crash dumps.

## Next priorities

- Add sample logs with nested exceptions, several errors in one file, and incomplete traces. Check that unrelated failures stay separate and counts remain accurate.
- Label likely causes as suggestions when a trace does not show what caused the failure.
- Add a reviewed export option that omits raw excerpts. Test it with sample logs that contain sensitive text.

See the [usage guide](README.md) and [sample logs](examples/).
