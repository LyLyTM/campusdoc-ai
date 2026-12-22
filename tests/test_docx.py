import io
import tempfile
import unittest
import zipfile
from pathlib import Path

from campusdoc.__main__ import main
from campusdoc.docx import extract_docx_text

NS = 'xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"'


def make_docx(body_xml: str) -> bytes:
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as z:
        z.writestr("word/document.xml",
                   f'<?xml version="1.0"?><w:document {NS}>'
                   f"<w:body>{body_xml}</w:body></w:document>")
    return buf.getvalue()


def para(text, style=None):
    ppr = f'<w:pPr><w:pStyle w:val="{style}"/></w:pPr>' if style else ""
    return f"<w:p>{ppr}<w:r><w:t>{text}</w:t></w:r></w:p>"


class DocxExtractTest(unittest.TestCase):
    def test_paragraphs_and_headings(self):
        data = make_docx(para("Báo cáo môn học", "Title")
                         + para("1. Mở đầu", "Heading1")
                         + para("Nội dung đoạn một."))
        text = extract_docx_text(data)
        self.assertIn("# Báo cáo môn học", text)
        self.assertIn("# 1. Mở đầu", text)
        self.assertIn("Nội dung đoạn một.", text)

    def test_table_cells_joined(self):
        tbl = ("<w:tbl><w:tr>"
               f"<w:tc>{para('Tên')}</w:tc><w:tc>{para('Điểm')}</w:tc>"
               "</w:tr></w:tbl>")
        self.assertIn("Tên | Điểm", extract_docx_text(make_docx(tbl)))

    def test_rejects_non_docx(self):
        with self.assertRaises(ValueError):
            extract_docx_text(b"not a zip")
        buf = io.BytesIO()
        with zipfile.ZipFile(buf, "w") as z:
            z.writestr("hello.txt", "hi")
        with self.assertRaises(ValueError):
            extract_docx_text(buf.getvalue())

    def test_cli_check_docx(self):
        body = "".join([
            para("Báo cáo", "Title"), para("1. Mở đầu", "Heading1"),
            para(" ".join(["từ"] * 200)),
            para("2. Nội dung", "Heading1"),
            para(" ".join(["từ"] * 400) + " [1]."),
            para("3. Kết luận", "Heading1"),
            para(" ".join(["từ"] * 200)),
            para("Tài liệu tham khảo", "Heading1"),
            para("[1] Tác giả, Sách, 2024."),
        ])
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "bao-cao.docx"
            path.write_bytes(make_docx(body))
            self.assertEqual(main(["check", str(path)]), 0)


if __name__ == "__main__":
    unittest.main()
