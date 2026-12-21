"""Rule tests: the 8 sample cases from the design matrix, plus units."""
import unittest

from campusdoc.rules import ReportConfig, analyze

CFG = ReportConfig(min_words=100, max_words=5000)


def para(words: int, seed: str = "nghiên cứu") -> str:
    base = (seed + " dữ liệu thực địa đồng bằng sông cửu long "
            "cho thấy kết quả rõ ràng qua từng mùa vụ khác nhau ").split()
    out = []
    while len(out) < words:
        out.extend(base)
    return " ".join(out[:words]) + "."


GOOD_REPORT = f"""Ứng dụng cảm biến trong canh tác lúa thông minh

1. Mở đầu

{para(60)} Theo tài liệu [1] và khảo sát [2] tại địa phương.

2. Nội dung chính

{para(80)}

2.1. Phương pháp

{para(60)}

3. Kết luận

{para(50)}

Tài liệu tham khảo

[1] Nguyễn Văn A (2024). Cảm biến nông nghiệp. NXB Nông nghiệp.
[2] Trần Thị B (2025). Canh tác lúa thông minh. Tạp chí Khoa học.
"""

GOOD_PETITION = """CỘNG HÒA XÃ HỘI CHỦ NGHĨA VIỆT NAM
Độc lập – Tự do – Hạnh phúc

ĐƠN XIN NGHỈ HỌC

Kính gửi: Ban chủ nhiệm Khoa Công nghệ và Kỹ thuật

Họ và tên: Nguyễn Văn A. Lớp: CNTT24B.

Nay em viết đơn này kính đề nghị được nghỉ học ba ngày vì lý do sức khỏe.

Em xin cam kết sẽ học bù đầy đủ các buổi đã nghỉ.

Đồng Tháp, ngày 22 tháng 12 năm 2026
Người làm đơn
(Ký tên)
Nguyễn Văn A
"""


def codes(result: dict) -> list[str]:
    return [f["code"] for f in result["findings"]]


class ReportCases(unittest.TestCase):
    def test_good_report_scores_high(self):
        result = analyze(GOOD_REPORT, cfg=CFG)
        errors = [f for f in result["findings"] if f["level"] == "error"]
        self.assertEqual(errors, [], result["findings"])
        self.assertGreaterEqual(result["score"], 90)

    def test_missing_conclusion(self):
        text = GOOD_REPORT.replace("3. Kết luận", "3. Tổng hợp")
        result = analyze(text, cfg=CFG)
        self.assertIn("R02", codes(result))

    def test_citation_without_reference(self):
        text = GOOD_REPORT.replace("khảo sát [2]", "khảo sát [3]")
        result = analyze(text, cfg=CFG)
        r05 = [f for f in result["findings"] if f["code"] == "R05"]
        self.assertTrue(any(f["level"] == "error" for f in r05))

    def test_numbering_level_jump(self):
        text = GOOD_REPORT.replace("2.1. Phương pháp", "2.1.1. Phương pháp")
        result = analyze(text, cfg=CFG)
        self.assertIn("R03", codes(result))

    def test_long_paragraph(self):
        text = GOOD_REPORT.replace(para(80), para(400))
        result = analyze(text, cfg=CFG)
        self.assertIn("R04", codes(result))

    def test_empty_and_tiny_do_not_crash(self):
        for text in ("", "   \n\n", "Một dòng duy nhất"):
            result = analyze(text, cfg=CFG)
            self.assertLess(result["score"], 100)
            self.assertTrue(result["findings"])


class PetitionCases(unittest.TestCase):
    def test_good_petition(self):
        result = analyze(GOOD_PETITION, template="petition")
        errors = [f for f in result["findings"] if f["level"] == "error"]
        self.assertEqual(errors, [], result["findings"])
        self.assertEqual(result["score"], 100)

    def test_petition_missing_addressee_and_signature(self):
        text = GOOD_PETITION.replace(
            "Kính gửi: Ban chủ nhiệm Khoa Công nghệ và Kỹ thuật\n\n", "")
        text = text.replace("Người làm đơn\n(Ký tên)\nNguyễn Văn A\n", "")
        result = analyze(text, template="petition")
        self.assertIn("D02", codes(result))

    def test_petition_slash_date_warns(self):
        text = GOOD_PETITION.replace(
            "ngày 22 tháng 12 năm 2026", "22/12/2026")
        result = analyze(text, template="petition")
        self.assertIn("D03", codes(result))


if __name__ == "__main__":
    unittest.main()
