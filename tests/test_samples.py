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

    def test_auto_detects_petition_without_template_flag(self):
        # Regression: the petition sample used to score 35/100 when a
        # judge ran it without --template petition.
        text = (ROOT / "samples" / "don-mau.txt").read_text(encoding="utf-8")
        result = analyze(text)
        self.assertEqual(result["template"], "petition")
        self.assertEqual(result["score"], 100)

    def test_auto_detects_report_sample(self):
        text = (ROOT / "samples" / "bao-cao-mau.md").read_text(encoding="utf-8")
        result = analyze(text)
        self.assertEqual(result["template"], "report")
        self.assertEqual(result["score"], 90)

    def test_report_mentioning_petitions_stays_report(self):
        text = ("# Phân tích mẫu đơn sinh viên\n\n"
                "1. Mở đầu\nĐơn xin nghỉ học thường có kính gửi.\n")
        self.assertEqual(analyze(text)["template"], "report")


if __name__ == "__main__":
    unittest.main()
