import unittest

from campusdoc.export import to_html, to_markdown

BROKEN = """Báo cáo thử nghiệm

1. Mở đầu

Đoạn mở đầu đủ dài để là một đoạn văn thật sự trong báo cáo này.

3. Nội dung

Đoạn nội dung chính của báo cáo, trình bày phương pháp và kết quả.

3.5 Chi tiết phương pháp

Đoạn chi tiết về phương pháp thực hiện trong quá trình nghiên cứu.

3.9 Kết quả đo

Đoạn kết quả đo đạc thu được sau khi triển khai thử nghiệm thực tế.

7. Thảo luận

Đoạn thảo luận về ý nghĩa của kết quả và hướng phát triển tiếp theo.

Kết luận

Đoạn kết luận tóm tắt toàn bộ báo cáo và đề xuất hướng nghiên cứu sau.
"""


class TestMarkdownExport(unittest.TestCase):
    def test_renumbers_sequentially_per_level(self):
        md = to_markdown(BROKEN)
        self.assertIn("# Báo cáo thử nghiệm", md)
        self.assertIn("## 1. Mở đầu", md)
        self.assertIn("## 2. Nội dung", md)
        self.assertIn("### 2.1 Chi tiết phương pháp", md)
        self.assertIn("### 2.2 Kết quả đo", md)
        self.assertIn("## 3. Thảo luận", md)
        self.assertNotIn("3.5", md)
        self.assertNotIn("7. Thảo luận", md)

    def test_unnumbered_heading_kept_and_wording_preserved(self):
        md = to_markdown(BROKEN)
        self.assertIn("## Kết luận", md)
        self.assertIn("Đoạn mở đầu đủ dài", md)

    def test_empty_input(self):
        self.assertEqual(to_markdown(""), "")
        self.assertEqual(to_markdown("", template="petition"), "")

    def test_petition_keeps_order_without_renumbering(self):
        petition = ("CỘNG HÒA XÃ HỘI CHỦ NGHĨA VIỆT NAM\n"
                    "Độc lập – Tự do – Hạnh phúc\n\n"
                    "ĐƠN XIN NGHỈ HỌC\n\n"
                    "Kính gửi: Ban chủ nhiệm Khoa\n\n"
                    "Nay em viết đơn này kính đề nghị được nghỉ học ba ngày.")
        md = to_markdown(petition, template="petition")
        self.assertTrue(md.startswith("CỘNG HÒA"))
        self.assertIn("Kính gửi: Ban chủ nhiệm Khoa", md)
        self.assertNotIn("# CỘNG HÒA", md)


class TestHtmlExport(unittest.TestCase):
    def test_printable_and_escaped(self):
        doc = "Tiêu đề <script>alert(1)</script>\n\n1. Mở đầu\n\nĐoạn văn & nội dung."
        page = to_html(doc)
        self.assertIn("@page{size:A4", page)
        self.assertIn("&lt;script&gt;", page)
        self.assertNotIn("<script>alert", page)
        self.assertIn("&amp; nội dung", page)
        self.assertIn("<h2>1. Mở đầu</h2>", page)


if __name__ == "__main__":
    unittest.main()
