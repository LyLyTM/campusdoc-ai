"""Minimal .docx text extraction with the standard library only.

A .docx is a ZIP holding word/document.xml. We read paragraphs in
document order, keep heading styles as Markdown '#' prefixes so the
parser sees the same structure Word shows, join table cells with
' | ', and refuse oversized parts so a hostile file cannot exhaust
memory (zip-bomb guard). No macros, no external references are ever
followed; embedded objects are ignored.
"""
from __future__ import annotations

import io
import zipfile
import xml.etree.ElementTree as ET
from pathlib import Path

_W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
_MAX_XML_BYTES = 20 * 1024 * 1024  # document.xml, uncompressed
_MAX_PARAGRAPHS = 20000


def _paragraph_text(p: ET.Element) -> str:
    parts: list[str] = []
    for node in p.iter():
        if node.tag == _W + "t":
            parts.append(node.text or "")
        elif node.tag == _W + "tab":
            parts.append("\t")
        elif node.tag in (_W + "br", _W + "cr"):
            parts.append("\n")
    return "".join(parts).strip()


def _heading_level(p: ET.Element) -> int:
    style = p.find(f"{_W}pPr/{_W}pStyle")
    if style is None:
        return 0
    val = (style.get(_W + "val") or "").replace(" ", "").lower()
    for prefix in ("heading", "title"):
        if val.startswith(prefix):
            digits = val[len(prefix):]
            return int(digits) if digits.isdigit() else 1
    return 0


def extract_docx_text(data: bytes) -> str:
    """Return plain text (one paragraph per line) from .docx bytes."""
    try:
        archive = zipfile.ZipFile(io.BytesIO(data))
    except zipfile.BadZipFile as exc:
        raise ValueError("không phải file .docx hợp lệ (ZIP hỏng)") from exc
    try:
        info = archive.getinfo("word/document.xml")
    except KeyError as exc:
        raise ValueError("không phải file .docx (thiếu word/document.xml)") from exc
    if info.file_size > _MAX_XML_BYTES:
        raise ValueError("file .docx quá lớn để xử lý an toàn")
    try:
        root = ET.fromstring(archive.read("word/document.xml"))
    except ET.ParseError as exc:
        raise ValueError("word/document.xml trong file .docx bị hỏng") from exc

    body = root.find(_W + "body")
    if body is None:
        raise ValueError("file .docx không có nội dung")
    lines: list[str] = []
    for child in body:
        if child.tag == _W + "p":
            text = _paragraph_text(child)
            if not text:
                continue
            level = _heading_level(child)
            lines.append(("#" * min(level, 6) + " " + text) if level else text)
        elif child.tag == _W + "tbl":
            for row in child.findall(_W + "tr"):
                cells = []
                for cell in row.findall(_W + "tc"):
                    cell_text = " ".join(
                        t for t in (_paragraph_text(p)
                                    for p in cell.findall(_W + "p")) if t)
                    cells.append(cell_text)
                if any(cells):
                    lines.append(" | ".join(cells))
        if len(lines) > _MAX_PARAGRAPHS:
            raise ValueError("file .docx có quá nhiều đoạn để xử lý an toàn")
    return "\n".join(lines) + ("\n" if lines else "")


def read_docx(path: str | Path) -> str:
    return extract_docx_text(Path(path).read_bytes())
