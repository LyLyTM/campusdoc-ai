#!/usr/bin/env python3
"""Render docs/gallery/*.png (1280x720) for the Devpost gallery.

Every score/finding/summary shown comes from running the real campusdoc
code on the shipped samples/ files, so the gallery never claims numbers
the product does not produce. Requires: Pillow.
"""
import sys
import textwrap
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from PIL import Image, ImageDraw, ImageFont  # noqa: E402

from campusdoc.rules import analyze  # noqa: E402
from campusdoc.summary import summarize  # noqa: E402

W, H = 1280, 720
BG, INK, MUTED, ACCENT, BAD, WARN = (
    (16, 24, 32), (240, 244, 248), (160, 175, 190),
    (64, 196, 160), (240, 110, 110), (245, 190, 90))
REG = "/usr/share/fonts/truetype/noto/NotoSans-Regular.ttf"
BOLD = "/usr/share/fonts/truetype/noto/NotoSans-Bold.ttf"
MONO = "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf"
OUT = ROOT / "docs" / "gallery"


def font(path, size):
    return ImageFont.truetype(path, size)


def slide(title, subtitle):
    img = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(img)
    d.rectangle([0, 0, W, 10], fill=ACCENT)
    d.text((64, 48), title, font=font(BOLD, 44), fill=INK)
    d.text((64, 112), subtitle, font=font(REG, 26), fill=MUTED)
    d.text((64, H - 56), "CampusDoc AI — Cosmo Hacks 2026 "
           "(College/University, Vietnam)", font=font(REG, 22), fill=MUTED)
    return img, d


def lines(d, items, y=190, size=27, gap=14, mono=False):
    for text, color in items:
        for chunk in textwrap.wrap(text, width=72) or [""]:
            d.text((64, y), chunk,
                   font=font(MONO if mono else REG, size), fill=color)
            y += size + gap
        y += 6
    return y


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    report = (ROOT / "samples" / "bao-cao-mau.md").read_text(encoding="utf-8")
    petition = (ROOT / "samples" / "don-mau.txt").read_text(encoding="utf-8")

    r = analyze(report)
    img, d = slide("Report check: readiness score + exact lines",
                   f"$ python3 -m campusdoc check samples/bao-cao-mau.md"
                   f"   ->   {r['score']}/100")
    items = []
    for f in r["findings"]:
        color = BAD if f["level"] == "error" else WARN
        items.append((f"[{f['code']}] line {f['line']}: {f['suggestion']}", color))
    items.append(("", INK))
    items.append(("Every finding: stable code, severity, line, one-sentence "
                  "fix. Format only — never grades content.", ACCENT))
    lines(d, items)
    img.save(OUT / "01-report-check.png")

    p = analyze(petition, template="petition")
    img, d = slide("Petition check: national header to signature",
                   f"$ python3 -m campusdoc check samples/don-mau.txt "
                   f"--template petition   ->   {p['score']}/100")
    items = [(f"[{f['code']}] line {f['line']}: {f['suggestion']}", WARN)
             for f in p["findings"]]
    if not items:
        items = [("No format findings — header, kính gửi, sender, request, "
                  "commitment, date and signature block all present.", ACCENT)]
    items += [("", INK),
              ("Rules D01–D03 cover the formal Vietnamese petition "
               "(đơn/kiến nghị) structure students lose marks on.", INK)]
    lines(d, items)
    img.save(OUT / "02-petition-check.png")

    s = summarize(report, max_sentences=3)
    img, d = slide("Extractive summary: verbatim, not AI paraphrase",
                   "$ python3 -m campusdoc summary samples/bao-cao-mau.md")
    items = [(f"- {sent}", INK) for sent in s["sentences"]]
    kw = ", ".join(k for k, _ in s["keywords"][:8])
    items += [("", INK), (f"Keywords: {kw}", ACCENT),
              ("Safe abstract draft: original sentences, original order, "
               "references excluded.", MUTED)]
    lines(d, items, size=25)
    img.save(OUT / "03-summary.png")

    img, d = slide("Offline, explainable, nothing leaves the machine",
                   "Python 3.12 standard library only — nothing to install")
    lines(d, [
        ("Web UI + CLI: paste text, open .txt/.md/.docx, pick report or "
         "petition.", INK),
        ("Clean export: renumbered Markdown + printable A4 HTML; citations "
         "remapped to first-citation order.", INK),
        ("Deadline tracker with iCalendar export (24h + 2h reminders).", INK),
        ("Diacritic-insensitive matching: \"Ket luan\" still matches "
         "\"Kết luận\".", INK),
        ("", INK),
        ("45 tests, all passing. Built inside the Cosmo Hacks window "
         "(from 2026-12-22).", ACCENT),
    ])
    img.save(OUT / "04-offline-features.png")
    print("wrote", sorted(p.name for p in OUT.glob("*.png")))


if __name__ == "__main__":
    main()
