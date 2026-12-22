import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path

from campusdoc import deadlines as dl

NOW = datetime(2026, 12, 22, 12, 0, tzinfo=timezone.utc)


class DeadlineTests(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.path = Path(self.dir.name) / "deadlines.json"

    def tearDown(self):
        self.dir.cleanup()

    def test_add_list_sorted_with_status(self):
        dl.add_deadline("Môn xa", (NOW + timedelta(days=10)).isoformat(),
                        path=self.path)
        dl.add_deadline("Môn gấp", (NOW + timedelta(hours=5)).isoformat(),
                        note="nộp online", path=self.path)
        dl.add_deadline("Môn trễ", (NOW - timedelta(hours=1)).isoformat(),
                        path=self.path)
        items = dl.list_deadlines(self.path, now=NOW)
        self.assertEqual([i["title"] for i in items],
                         ["Môn trễ", "Môn gấp", "Môn xa"])
        self.assertEqual([i["status"] for i in items],
                         ["overdue", "due-soon", "upcoming"])
        self.assertEqual(items[1]["note"], "nộp online")

    def test_due_soon_boundary_is_48h(self):
        dl.add_deadline("Đúng 48h", (NOW + timedelta(hours=48)).isoformat(),
                        path=self.path)
        dl.add_deadline("48h+1s",
                        (NOW + timedelta(hours=48, seconds=1)).isoformat(),
                        path=self.path)
        items = dl.list_deadlines(self.path, now=NOW)
        self.assertEqual([i["status"] for i in items],
                         ["due-soon", "upcoming"])

    def test_done_and_remove(self):
        entry = dl.add_deadline("Bài tập", (NOW + timedelta(days=1)).isoformat(),
                                path=self.path)
        done = dl.set_done(entry["id"], path=self.path)
        self.assertEqual(done["status"], "done")
        dl.remove_deadline(entry["id"], path=self.path)
        self.assertEqual(dl.list_deadlines(self.path, now=NOW), [])

    def test_unknown_id_and_bad_input(self):
        with self.assertRaises(ValueError):
            dl.set_done("deadbeef", path=self.path)
        with self.assertRaises(ValueError):
            dl.remove_deadline("deadbeef", path=self.path)
        with self.assertRaises(ValueError):
            dl.add_deadline("  ", NOW.isoformat(), path=self.path)
        with self.assertRaises(ValueError):
            dl.add_deadline("Môn", "mai nộp", path=self.path)

    def test_naive_due_is_local_and_persists(self):
        dl.add_deadline("Tiểu luận", "2027-01-18T17:00", path=self.path)
        items = dl.list_deadlines(self.path, now=NOW)
        self.assertEqual(items[0]["status"], "upcoming")
        self.assertIn("+", items[0]["due"][10:])  # offset was attached

    def test_corrupt_file_is_an_error_not_silent_reset(self):
        self.path.write_text("{hỏng", encoding="utf-8")
        with self.assertRaises(ValueError):
            dl.list_deadlines(self.path, now=NOW)


if __name__ == "__main__":
    unittest.main()
