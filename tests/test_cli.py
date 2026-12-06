import io
import json
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

from error_log_synth.cli import main

PY_LOG = """Traceback (most recent call last):
  File "/app/main.py", line 12, in <module>
    process(data)
  File "/app/process.py", line 30, in process
    return items[key]
KeyError: 'missing_key'
"""


class TestCli(unittest.TestCase):
    def _run(self, argv, stdin_text=""):
        import sys

        old_stdin = sys.stdin
        sys.stdin = io.StringIO(stdin_text)
        out, err = io.StringIO(), io.StringIO()
        try:
            with redirect_stdout(out), redirect_stderr(err):
                code = main(argv)
        finally:
            sys.stdin = old_stdin
        return code, out.getvalue(), err.getvalue()

    def test_markdown_from_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            log = Path(tmp) / "crash.log"
            log.write_text(PY_LOG)
            code, out, _ = self._run([str(log)])
        self.assertEqual(code, 0)
        self.assertIn("# Error Log Synthesis Report", out)
        self.assertIn("## TL;DR", out)
        self.assertIn("## Suggested fixes", out)
        self.assertIn("KeyError", out)
        self.assertIn("/app/process.py:30", out)

    def test_json_from_stdin(self):
        code, out, _ = self._run(["--format", "json", "-"], stdin_text=PY_LOG)
        self.assertEqual(code, 0)
        data = json.loads(out)
        self.assertEqual(data["report"]["unique_signatures"], 1)
        self.assertEqual(data["guides"][0]["event"]["exception_type"], "KeyError")

    def test_out_dir(self):
        with tempfile.TemporaryDirectory() as tmp:
            log = Path(tmp) / "crash.log"
            log.write_text(PY_LOG)
            outdir = Path(tmp) / "guides"
            code, _, err = self._run([str(log), "-o", str(outdir)])
            files = list(outdir.glob("guide-*.md"))
            self.assertEqual(code, 0)
            self.assertEqual(len(files), 1)
            self.assertIn("Debugging Guide 1", files[0].read_text())

    def test_no_crash_returns_1(self):
        code, _, err = self._run(["-"], stdin_text="everything is fine\n")
        self.assertEqual(code, 1)
        self.assertIn("No crash signatures", err)

    def test_missing_file_returns_2(self):
        code, _, err = self._run(["/nonexistent/nope.log"])
        self.assertEqual(code, 2)


if __name__ == "__main__":
    unittest.main()
