"""Explainable format rules for Vietnamese student documents.

Every rule is a small function returning findings with a stable code,
a severity (error / warn / info), the line it points at, a short
excerpt and a one-sentence fix suggestion. The readiness score is
100 - 15*errors - 5*warnings (floored at 0); it measures format
readiness only, never content quality.
"""
from __future__ import annotations

import re
from dataclasses import dataclass

from .parser import Document, fold, parse


@dataclass
class Finding:
    code: str
    level: str  # "error" | "warn" | "info"
    line: int
    excerpt: str
    suggestion: str

    def as_dict(self) -> dict:
        return {
            "code": self.code, "level": self.level, "line": self.line,
            "excerpt": self.excerpt, "suggestion": self.suggestion,
        }


@dataclass
class ReportConfig:
    min_words: int = 800
    max_words: int = 5000
    min_section_words: int = 40
    max_paragraph_words: int = 300
    max_sentence_words: int = 45


def _excerpt(text: str, limit: int = 90) -> str:
    text = " ".join(text.split())
    return text if len(text) <= limit else text[: limit - 1] + "…"


# ---------------------------------------------------------------- report

_REQUIRED_SECTIONS = (
    ("mở đầu / giới thiệu", ("mo dau", "gioi thieu")),
    ("nội dung chính", ("noi dung",)),
    ("kết luận", ("ket luan",)),
    ("tài liệu tham khảo", ("tai lieu tham khao", "danh muc tham khao")),
)


def _section_present(doc: Document, keywords: tuple[str, ...]) -> bool:
    return any(
        any(kw in fold(h.text) for kw in keywords) for h in doc.headings
    )


def check_report(doc: Document, cfg: ReportConfig) -> list[Finding]:
    findings: list[Finding] = []

    # R01 — title
    if doc.title is None:
        findings.append(Finding(
            "R01", "error", 1, "",
            "Văn bản trống: hãy thêm tiêu đề và nội dung báo cáo."))
        return findings
    if len(doc.title) > 120:
        findings.append(Finding(
            "R01", "error", 1, _excerpt(doc.title),
            "Dòng đầu quá dài để làm tiêu đề chính (tối đa 120 ký tự)."))

    # R02 — required sections. A numbered body counts as the main
    # content section even without the literal words "nội dung".
    has_numbered = any(h.number for h in doc.headings)
    for label, keywords in _REQUIRED_SECTIONS:
        if label == "nội dung chính" and has_numbered:
            continue
        if not _section_present(doc, keywords):
            findings.append(Finding(
                "R02", "error", 1, "",
                f"Thiếu mục bắt buộc: {label}."))

    # R03 — numbering continuity / level jumps
    prev: tuple[int, ...] | None = None
    for h in doc.headings:
        if not h.number:
            continue
        if prev is not None:
            if len(h.number) > len(prev) + 1:
                findings.append(Finding(
                    "R03", "warn", h.line, _excerpt(h.text),
                    "Đánh số nhảy cấp (ví dụ 1 → 1.1.1); hãy thêm cấp trung gian."))
            elif len(h.number) == len(prev) and h.number[:-1] == prev[:-1] \
                    and h.number[-1] != prev[-1] + 1:
                findings.append(Finding(
                    "R03", "warn", h.line, _excerpt(h.text),
                    "Đánh số mục không liên tục; kiểm tra mục bị thiếu hoặc trùng."))
        prev = h.number

    # R04 — section / paragraph length
    for section in doc.sections:
        if "tham khao" in fold(section.heading.text):
            continue
        if 0 < section.words < cfg.min_section_words:
            findings.append(Finding(
                "R04", "warn", section.heading.line,
                _excerpt(section.heading.text),
                f"Mục này chỉ có {section.words} từ; cân nhắc viết thêm "
                f"hoặc gộp với mục khác."))
    for para in doc.paragraphs:
        if para.words > cfg.max_paragraph_words:
            findings.append(Finding(
                "R04", "warn", para.line, _excerpt(para.text),
                f"Đoạn dài {para.words} từ; hãy tách thành đoạn ngắn hơn."))

    # R05 — citations vs reference list
    ref_start = None
    for h in doc.headings:
        if "tham khao" in fold(h.text):
            ref_start = h.line
    body_lines = doc.lines if ref_start is None else doc.lines[: ref_start - 1]
    cited = {int(n) for n in re.findall(r"\[(\d+)\]", "\n".join(body_lines))}
    listed: set[int] = set()
    if ref_start is not None:
        for line in doc.lines[ref_start:]:
            m = re.match(r"\s*(?:\[(\d+)\]|(\d+)[.)])\s", line)
            if m:
                listed.add(int(m.group(1) or m.group(2)))
    for n in sorted(cited - listed):
        findings.append(Finding(
            "R05", "error", 1, f"[{n}]",
            f"Trích dẫn [{n}] trong bài chưa có mục tương ứng "
            "trong tài liệu tham khảo."))
    for n in sorted(listed - cited):
        findings.append(Finding(
            "R05", "warn", ref_start or 1, f"[{n}]",
            f"Tài liệu tham khảo [{n}] chưa được trích dẫn trong bài."))

    # R06 — total length
    if not cfg.min_words <= doc.total_words <= cfg.max_words:
        findings.append(Finding(
            "R06", "warn", 1, "",
            f"Tổng độ dài {doc.total_words} từ, ngoài khoảng mẫu "
            f"{cfg.min_words}–{cfg.max_words} từ."))

    # R07 — sentence / typing polish (info, capped per kind)
    long_sentences = repeated = spacing = 0
    for para in doc.paragraphs:
        for sentence in re.split(r"[.!?…]+", para.text):
            if len(sentence.split()) > cfg.max_sentence_words and long_sentences < 3:
                long_sentences += 1
                findings.append(Finding(
                    "R07", "info", para.line, _excerpt(sentence),
                    f"Câu dài hơn {cfg.max_sentence_words} từ; cân nhắc tách câu."))
        m = re.search(r"\b(\w+)\s+\1\b", fold(para.text))
        if m and repeated < 3:
            repeated += 1
            findings.append(Finding(
                "R07", "info", para.line, _excerpt(para.text),
                f"Từ “{m.group(1)}” bị lặp liên tiếp."))
        if re.search(r"\s{2,}| \s*[,.;:!?]", para.text) and spacing < 3:
            spacing += 1
            findings.append(Finding(
                "R07", "info", para.line, _excerpt(para.text),
                "Có khoảng trắng hoặc dấu câu thừa."))
    return findings


# ---------------------------------------------------------------- petition

_DATE = re.compile(r"ngay\s+\d{1,2}\s+thang\s+\d{1,2}\s+nam\s+\d{4}")


def check_petition(doc: Document) -> list[Finding]:
    findings: list[Finding] = []
    folded = fold(doc.raw)
    if not doc.raw.strip():
        return [Finding("D01", "error", 1, "",
                        "Văn bản trống: hãy dán nội dung đơn.")]

    # D01 — national header / petition title
    has_header = "cong hoa xa hoi chu nghia viet nam" in folded \
        and "doc lap" in folded and "tu do" in folded and "hanh phuc" in folded
    has_title = any(
        fold(line.strip()).startswith("don ") or fold(line.strip()) == "don"
        for line in doc.lines[:15]
    )
    if not has_header:
        findings.append(Finding(
            "D01", "error", 1, "",
            "Thiếu quốc hiệu/tiêu ngữ (Cộng hòa xã hội chủ nghĩa Việt Nam — "
            "Độc lập – Tự do – Hạnh phúc)."))
    if not has_title:
        findings.append(Finding(
            "D01", "error", 1, "",
            "Thiếu tên đơn (ví dụ: ĐƠN XIN NGHỈ HỌC)."))

    # D02 — required blocks
    blocks = (
        ("kính gửi", "kinh gui" in folded),
        ("họ tên người làm đơn",
         "ho va ten" in folded or "nguoi lam don" in folded),
        ("nội dung đề nghị", "de nghi" in folded or "kin de nghi" in folded
         or "kinh de nghi" in folded),
        ("cam kết", "cam ket" in folded),
        ("ngày tháng", bool(_DATE.search(folded))),
        ("chữ ký / người làm đơn ở cuối đơn",
         "nguoi lam don" in fold("\n".join(doc.lines[-12:]))
         or "ky ten" in fold("\n".join(doc.lines[-12:]))),
    )
    for label, present in blocks:
        if not present:
            findings.append(Finding(
                "D02", "error", 1, "", f"Đơn thiếu: {label}."))

    # D03 — date wording
    if re.search(r"\d{1,2}/\d{1,2}/\d{4}", doc.raw) and not _DATE.search(folded):
        findings.append(Finding(
            "D03", "warn", 1, "",
            "Ngày tháng nên viết dạng “ngày … tháng … năm …” trong đơn."))
    return findings


# ---------------------------------------------------------------- entry

def readiness_score(findings: list[Finding]) -> int:
    errors = sum(1 for f in findings if f.level == "error")
    warnings = sum(1 for f in findings if f.level == "warn")
    return max(0, 100 - 15 * errors - 5 * warnings)


def detect_template(text: str) -> str:
    """Guess report vs petition from strong positional markers.

    A petition is recognised only by its national header, or by a
    petition title (ĐƠN ...) near the top together with "Kính gửi" —
    a report that merely mentions petitions stays a report. Explicit
    --template always overrides this guess.
    """
    doc = parse(text)
    folded = fold(doc.raw)
    has_header = "cong hoa xa hoi chu nghia viet nam" in folded
    # Petition titles are short all-caps lines (ĐƠN XIN NGHỈ HỌC); a
    # sentence merely starting with "Đơn ..." is body text, not a title.
    def _is_title(line: str) -> bool:
        stripped = line.strip().lstrip("#").strip()
        folded_line = fold(stripped)
        letters = [c for c in stripped if c.isalpha()]
        return (folded_line.startswith("don ") or folded_line == "don") \
            and len(stripped) <= 60 and bool(letters) \
            and sum(c.isupper() for c in letters) >= 0.8 * len(letters)

    has_title = any(_is_title(line) for line in doc.lines[:15])
    if has_header or (has_title and "kinh gui" in folded):
        return "petition"
    return "report"


def analyze(text: str, template: str = "auto",
            cfg: ReportConfig | None = None) -> dict:
    if template == "auto":
        template = detect_template(text)
    doc = parse(text)
    if template == "petition":
        findings = check_petition(doc)
    else:
        findings = check_report(doc, cfg or ReportConfig())
    return {
        "template": template,
        "title": doc.title,
        "total_words": doc.total_words,
        "score": readiness_score(findings),
        "findings": [f.as_dict() for f in findings],
    }
