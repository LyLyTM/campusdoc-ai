"""Clean export: renumbered Markdown and printable HTML.

The checker only points at problems; this module produces the tidy copy
a student can submit after fixing them. Numbered headings are
renumbered sequentially per level (1, 1.1, 1.2, 2, ...), so a report
whose sections jump 1 -> 3 -> 3.5 comes out 1 -> 2 -> 2.1. Unnumbered
headings (Kết luận, Tài liệu tham khảo, ...) keep their text. Nothing
is rewritten: paragraph wording is preserved verbatim, only heading
numbers and whitespace are normalised. Petitions are exported in
original order without renumbering, since their blocks (national
header, kính gửi, signature) are positional, not numbered sections.
"""
from __future__ import annotations

import html
import re

from .parser import Heading, Paragraph, parse

_NUMBER_PREFIX = re.compile(r"^\d+(?:\.\d+)*[.)]?\s+")


def _blocks(text: str) -> tuple[str | None, list[Heading | Paragraph]]:
    """Title (first block, report only handled by caller) + ordered body."""
    doc = parse(text)
    items: list[Heading | Paragraph] = sorted(
        [*doc.headings, *doc.paragraphs], key=lambda b: b.line)
    title = None
    if items and isinstance(items[0], Paragraph):
        title = items[0].text
        items = items[1:]
    return title, items


def _renumbered(items: list[Heading | Paragraph]) -> list[tuple[int, str] | Paragraph]:
    """Return (level, heading_text) for headings, Paragraphs unchanged."""
    counters: dict[int, int] = {}
    out: list[tuple[int, str] | Paragraph] = []
    for item in items:
        if not isinstance(item, Heading):
            out.append(item)
            continue
        if item.number is None:
            out.append((1, item.text.rstrip(":.")))
            continue
        depth = len(item.number)
        for level in range(1, depth):
            counters.setdefault(level, 1)
        counters[depth] = counters.get(depth, 0) + 1
        for level in [lv for lv in counters if lv > depth]:
            del counters[level]
        number = ".".join(str(counters[lv]) for lv in range(1, depth + 1))
        label = _NUMBER_PREFIX.sub("", item.text).strip()
        out.append((depth, f"{number}. {label}" if depth == 1
                    else f"{number} {label}"))
    return out


def to_markdown(text: str, template: str = "report") -> str:
    if template == "petition":
        doc = parse(text)
        items = sorted([*doc.headings, *doc.paragraphs], key=lambda b: b.line)
        parts = [f"## {b.text}" if isinstance(b, Heading) else b.text
                 for b in items]
        return "\n\n".join(parts) + "\n" if parts else ""
    title, items = _blocks(text)
    parts: list[str] = []
    if title:
        parts.append(f"# {title}")
    for item in _renumbered(items):
        if isinstance(item, Paragraph):
            parts.append(item.text)
        else:
            level, label = item
            parts.append(f"{'#' * min(level + 1, 6)} {label}")
    return "\n\n".join(parts) + "\n" if parts else ""


_PRINT_CSS = (
    "@page{size:A4;margin:2cm 2cm 2cm 3cm}"
    "body{font-family:'Times New Roman',serif;font-size:13pt;"
    "line-height:1.5;text-align:justify;max-width:42em;margin:2em auto;"
    "padding:0 1em}"
    "h1{font-size:16pt;text-align:center;text-transform:uppercase}"
    "h2{font-size:14pt}h3{font-size:13pt}h4,h5,h6{font-size:13pt}"
    "p{margin:.6em 0;text-indent:1cm}"
    ".petition p{text-indent:0}"
    "@media print{body{margin:0;max-width:none}}"
)


def to_html(text: str, template: str = "report") -> str:
    """Standalone printable HTML; all document text is escaped."""
    if template == "petition":
        doc = parse(text)
        items = sorted([*doc.headings, *doc.paragraphs], key=lambda b: b.line)
        title = doc.title or "Đơn"
        body = "\n".join(
            f"<h2>{html.escape(b.text)}</h2>" if isinstance(b, Heading)
            else f"<p>{html.escape(b.text)}</p>" for b in items)
        cls = ' class="petition"'
    else:
        title_text, items = _blocks(text)
        title = title_text or "Báo cáo"
        chunks = [f"<h1>{html.escape(title)}</h1>"] if title_text else []
        for item in _renumbered(items):
            if isinstance(item, Paragraph):
                chunks.append(f"<p>{html.escape(item.text)}</p>")
            else:
                level, label = item
                tag = f"h{min(level + 1, 6)}"
                chunks.append(f"<{tag}>{html.escape(label)}</{tag}>")
        body = "\n".join(chunks)
        cls = ""
    return (
        "<!DOCTYPE html>\n<html lang=\"vi\">\n<head>\n<meta charset=\"utf-8\">\n"
        f"<title>{html.escape(title)}</title>\n<style>{_PRINT_CSS}</style>\n"
        f"</head>\n<body{cls}>\n{body}\n</body>\n</html>\n"
    )
