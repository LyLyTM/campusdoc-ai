import unittest

from campusdoc.summary import keywords, summarize

DOC = """Báo cáo kiểm tra thể thức văn bản sinh viên

1. Mở đầu

Sinh viên thường mất điểm vì lỗi thể thức trong báo cáo môn học.
Kiểm tra thể thức tự động giúp sinh viên sửa lỗi trước hạn nộp bài.
Thời tiết hôm nay ở Đồng Tháp khá nắng và ít mây trên bầu trời.

2. Nội dung

Hệ thống kiểm tra thể thức báo cáo theo bộ luật rõ ràng minh bạch.
Sinh viên nhận điểm sẵn sàng và gợi ý sửa từng lỗi thể thức cụ thể.
Kiểm tra thể thức còn đối chiếu trích dẫn với danh mục tài liệu tham khảo.

3. Kết luận

Kiểm tra thể thức tự động giúp sinh viên nộp báo cáo đúng hạn hơn.

Tài liệu tham khảo

Nguyễn Văn A (2024). Thể thức thể thức thể thức thể thức thể thức nhiều lần.
"""


class SummaryTest(unittest.TestCase):
    def test_sentences_are_verbatim_and_ordered(self):
        result = summarize(DOC, max_sentences=3)
        self.assertEqual(len(result["sentences"]), 3)
        positions = [DOC.index(s) for s in result["sentences"]]
        self.assertEqual(positions, sorted(positions))
        for s in result["sentences"]:
            self.assertIn(s, DOC.replace("\n", " ").replace("  ", " ")
                          if False else DOC)

    def test_references_excluded(self):
        result = summarize(DOC, max_sentences=10)
        self.assertFalse(any("Nguyễn Văn A" in s
                             for s in result["sentences"]))

    def test_keywords_folded_and_counted(self):
        words = dict(keywords(DOC, limit=5))
        self.assertIn("thuc", words)  # "thức" folded
        self.assertGreaterEqual(words["thuc"], 5)

    def test_empty_document(self):
        self.assertEqual(summarize("", max_sentences=5)["sentences"], [])

    def test_invalid_sentence_count(self):
        with self.assertRaises(ValueError):
            summarize(DOC, max_sentences=0)


if __name__ == "__main__":
    unittest.main()
