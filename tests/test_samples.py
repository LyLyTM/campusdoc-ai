"""Shipped samples must stay checkable: judges run them from a clone."""
import pathlib
import unittest

from campusdoc.rules import analyze

ROOT = pathlib.Path(__file__).resolve().parent.parent


class SampleFilesTest(unittest.TestCase):
    def test_report_sample_scores_90_with_warnings_only(self):
        text = (ROOT / "samples" / "bao-cao-mau.md").read_text(encoding="utf-8")
        result = analyze(text, "report")
        self.assertEqual(result["score"], 90)
        self.assertFalse(any(f["level"] == "error"
                             for f in result["findings"]))

    def test_petition_sample_scores_100(self):
        text = (ROOT / "samples" / "don-mau.txt").read_text(encoding="utf-8")
        result = analyze(text, "petition")
        self.assertEqual(result["score"], 100)
        self.assertEqual(result["findings"], [])


if __name__ == "__main__":
    unittest.main()
