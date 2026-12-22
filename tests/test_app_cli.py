"""Web handler + CLI tests (no live socket, no stored documents)."""
import io
import json
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

from app import handle_check
from campusdoc.__main__ import main as cli_main
from tests.test_rules import GOOD_PETITION, GOOD_REPORT


class HandleCheck(unittest.TestCase):
    def test_report_ok(self):
        status, result = handle_check(json.dumps(
            {"text": GOOD_REPORT, "template": "report", "min_words": 100}
        ).encode())
        self.assertEqual(status, 200)
        self.assertGreaterEqual(result["score"], 90)

    def test_petition_ok(self):
        status, result = handle_check(json.dumps(
            {"text": GOOD_PETITION, "template": "petition"}).encode())
        self.assertEqual((status, result["score"]), (200, 100))

    def test_bad_payloads_are_400_not_crashes(self):
        for payload in (b"not json", b"{}", b'{"text": 3}',
                        b'{"text": "x", "template": "essay"}',
                        b"\xff\xfe"):
            status, result = handle_check(payload)
            self.assertEqual(status, 400, payload)
            self.assertIn("error", result)

    def test_empty_text_scores_low(self):
        status, result = handle_check(b'{"text": ""}')
        self.assertEqual(status, 200)
        self.assertLess(result["score"], 100)
        self.assertTrue(result["findings"])


class Cli(unittest.TestCase):
    def _run(self, text: str, *extra: str) -> tuple[int, str]:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "doc.txt"
            path.write_text(text, encoding="utf-8")
            out = io.StringIO()
            with redirect_stdout(out):
                code = cli_main(["check", str(path), *extra])
            return code, out.getvalue()

    def test_good_petition_exit_0(self):
        code, out = self._run(GOOD_PETITION, "--template", "petition")
        self.assertEqual(code, 0)
        self.assertIn("100/100", out)

    def test_broken_report_exit_2_json(self):
        code, out = self._run("Chỉ một dòng.", "--json")
        self.assertEqual(code, 2)
        self.assertTrue(json.loads(out)["findings"])

    def test_missing_file_exit_1(self):
        err = io.StringIO()
        with redirect_stderr(err):
            code = cli_main(["check", "/nonexistent/doc.txt"])
        self.assertEqual(code, 1)


if __name__ == "__main__":
    unittest.main()
