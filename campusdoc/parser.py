"""Text parsing for CampusDoc: paragraphs, headings, sections.

Pure standard library. The parser never raises on odd input: empty or
very short documents simply yield empty structures, and the rule layer
turns that into friendly findings instead of a crash.
"""
from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass, field


def fold(text: str) -> str:
    """Lowercase and strip Vietnamese diacritics for keyword matching."""
    decomposed = unicodedata.normalize("NFD", text.lower())
    stripped = "".join(c for c in decomposed if unicodedata.category(c) != "Mn")
    return stripped.replace("đ", "d")


@dataclass
class Paragraph:
    text: str
    line: int  # 1-based line where the paragraph starts

    @property
    def words(self) -> int:
        return len(self.text.split())


@dataclass
class Heading:
    text: str
    line: int
    number: tuple[int, ...] | None = None  # e.g. (1, 2) for "1.2 ..."

    @property
    def level(self) -> int:
        return len(self.number) if self.number else 1


@dataclass
class Section:
    heading: Heading
    paragraphs: list[Paragraph] = field(default_factory=list)

    @property
    def words(self) -> int:
        return sum(p.words for p in self.paragraphs)


@dataclass
class Document:
    raw: str
    lines: list[str]
    paragraphs: list[Paragraph]
    headings: list[Heading]
    sections: list[Section]

    @property
    def title(self) -> str | None:
        for line in self.lines:
            if line.strip():
                return line.strip()
        return None

    @property
    def total_words(self) -> int:
        return len(self.raw.split())


_NUMBERED = re.compile(r"^(\d+(?:\.\d+)*)[.)]?\s+(\S.*)$")
_CHAPTER = re.compile(
    r"^(chuong|muc|phan)\s+(\d+|[ivxlc]+)\b[:.]?\s*(.*)$", re.IGNORECASE
)
# Short lines that name a well-known section count as headings even
# without numbering, e.g. "Kết luận" or "Tài liệu tham khảo".
_SECTION_KEYWORDS = (
    "mo dau", "gioi thieu", "noi dung", "ket luan",
    "tai lieu tham khao", "danh muc tham khao", "phu luc",
)


def _heading_of(line: str, lineno: int) -> Heading | None:
    text = line.strip().lstrip("#").strip()
    if not text or len(text) > 120:
        return None
    m = _NUMBERED.match(text)
    if m and len(text.split()) <= 15:
        number = tuple(int(p) for p in m.group(1).split("."))
        return Heading(text=text, line=lineno, number=number)
    if _CHAPTER.match(fold(text)) and len(text.split()) <= 15:
        return Heading(text=text, line=lineno)
    folded = fold(text).rstrip(":.")
    if len(text.split()) <= 8 and any(
        folded == kw or folded.startswith(kw + " ") or folded.startswith(kw + ":")
        for kw in _SECTION_KEYWORDS
    ):
        return Heading(text=text, line=lineno)
    return None


def parse(text: str) -> Document:
    lines = text.splitlines()
    paragraphs: list[Paragraph] = []
    headings: list[Heading] = []
    sections: list[Section] = []
    current: Section | None = None
    buf: list[str] = []
    buf_line = 1

    def flush() -> None:
        nonlocal buf
        if buf:
            para = Paragraph(text=" ".join(buf).strip(), line=buf_line)
            if para.text:
                paragraphs.append(para)
                if current is not None:
                    current.paragraphs.append(para)
            buf = []

    for i, raw_line in enumerate(lines, start=1):
        line = raw_line.strip()
        if not line:
            flush()
            continue
        heading = _heading_of(line, i)
        # The very first non-empty line is the document title, not a
        # section heading, unless it is explicitly numbered.
        is_title_line = not paragraphs and not headings and not buf
        if heading is not None and not (is_title_line and heading.number is None):
            flush()
            headings.append(heading)
            current = Section(heading=heading)
            sections.append(current)
            continue
        if not buf:
            buf_line = i
        buf.append(line)
    flush()
    return Document(
        raw=text, lines=lines, paragraphs=paragraphs,
        headings=headings, sections=sections,
    )
