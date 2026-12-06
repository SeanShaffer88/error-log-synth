import unittest

from error_log_synth.models import CrashEvent, Frame
from error_log_synth.synthesizer import group_events, most_likely_culprit, synthesize


def make_event(exc="KeyError", msg="'k'", frames=None):
    return CrashEvent(
        ecosystem="python",
        exception_type=exc,
        message=msg,
        frames=frames
        or [
            Frame("builtins.len", "/usr/lib/python3.12/builtins.py", 100),
            Frame("process", "/app/process.py", 30),
        ],
        source="app.log",
    )


class TestSynthesizer(unittest.TestCase):
    def test_culprit_skips_framework(self):
        culprit = most_likely_culprit(make_event().frames)
        self.assertEqual(culprit.function, "process")
        self.assertEqual(culprit.file, "/app/process.py")

    def test_explanation_known_rule(self):
        guide = synthesize(make_event())
        self.assertIn("dictionary key", guide.explanation)
        self.assertTrue(any("dict.get" in f for f in guide.fixes))
        self.assertEqual(guide.title, "KeyError")

    def test_explanation_fallback(self):
        guide = synthesize(make_event(exc="WeirdCustomError", msg="boom"))
        self.assertIn("An error was raised", guide.explanation)
        self.assertEqual(len(guide.fixes), 3)

    def test_grouping_merges_duplicates(self):
        events = [make_event(), make_event(), make_event(exc="ValueError", msg="bad")]
        guides = group_events(events)
        self.assertEqual(len(guides), 2)
        counts = {g.title: g.occurrences for g in guides}
        self.assertEqual(counts["KeyError"], 2)
        self.assertEqual(counts["ValueError"], 1)
        self.assertIn("app.log", guides[0].related_sources)

    def test_summary_mentions_culprit(self):
        guide = synthesize(make_event())
        self.assertIn("process", guide.summary)
        self.assertIn("/app/process.py:30", guide.summary)


if __name__ == "__main__":
    unittest.main()
