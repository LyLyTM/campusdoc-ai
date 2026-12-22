#!/usr/bin/env python3
"""Render docs/demo.mp4 (1280x720, ~2 min) for Cosmo Hacks 2026.

Slides are drawn with Pillow; the findings/score/summary shown come from
running the real campusdoc code on a flawed sample report, so the video
never claims numbers the product does not produce. English on-screen
text doubles as subtitles; docs/demo-script.md holds the narration.
Requires: Pillow + ffmpeg on PATH.
"""
import subprocess
import sys
import tempfile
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


def font(path, size):
    return ImageFont.truetype(path, size)


FLAWED = """Báo cáo cảm biến lúa

1. Mở đầu

Nghiên cứu này khảo sát cảm biến độ ẩm tại ruộng lúa ở Đồng Tháp
theo tài liệu [2] và số liệu địa phương [3].

3. Nội dung chính

3.5. Phương pháp

Nhóm đặt cảm biến ở ba thửa ruộng, ghi số liệu mỗi giờ trong
một vụ và so sánh với cách tưới truyền thống của nông hộ.

Tài liệu tham khảo

[1] Nguyễn Văn A (2024). Cảm biến nông nghiệp. NXB Nông nghiệp.
[2] Trần Thị B (2025). Canh tác lúa thông minh. Tạp chí Khoa học.
"""


def slide(title, lines, accent=ACCENT):
    img = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(img)
    d.rectangle([0, 0, 14, H], fill=accent)
    y = 70
    for part in textwrap.wrap(title, 34):
        d.text((80, y), part, font=font(BOLD, 52), fill=INK)
        y += 64
    y += 26
    for text, size, color, mono in lines:
        for part in textwrap.wrap(text, 62 if not mono else 58) or [""]:
            d.text((80, y), part,
                   font=font(MONO if mono else REG, size), fill=color)
            y += size + 14
        y += 10
    d.text((80, H - 56), "CampusDoc AI — Cosmo Hacks 2026",
           font=font(REG, 24), fill=MUTED)
    return img


def build_slides():
    result = analyze(FLAWED)
    findings, score = result["findings"], result["score"]
    kw = ", ".join(k for k, _ in summarize(FLAWED, max_sentences=2)
                   ["keywords"][:5])
    gloss = {  # English gloss per stable rule code (suggestions are VI)
        "R01": "title problem", "R02": "required section missing",
        "R03": "heading numbering broken", "R04": "section length",
        "R05": "citation / reference mismatch",
        "R06": "total length", "R07": "typing polish"}
    f_lines = [(f"{f['code']} [{f['level']}] line {f['line']}: "
                f"{gloss.get(f['code'], f['code'])}", 29,
                BAD if f["level"] == "error" else WARN, True)
               for f in findings[:6]]
    slides = [
        ("Cosmo Hacks 2026 — College/University division, Vietnam", [
            ("CampusDoc AI: a format checker for Vietnamese student "
             "documents.", 34, INK, False),
            ("Solo project. Built inside the event window, "
             "19 Dec 2026 – 18 Jan 2027.", 30, MUTED, False)]),
        ("The local problem", [
            ("Students at my university lose marks not for weak content, "
             "but for format: missing sections, broken numbering, "
             "citations that do not match the reference list.", 32, INK, False),
            ("Templates are long, deadlines are tight, and nobody checks "
             "a draft at 11 pm the night before.", 32, MUTED, False)]),
        ("Why CampusDoc", [
            ("Paste a report or petition — or open a .txt, .md or real "
             ".docx — and get a readiness score with every problem "
             "pointed at its exact line.", 32, INK, False),
            ("Fully offline. No account. The document never leaves the "
             "student's machine.", 32, ACCENT, False)]),
        (f"Real run: readiness score {score}/100", f_lines or [
            ("(no findings)", 28, INK, True)]),
        ("Clean export", [
            ("One click renumbers headings (1, 3, 3.5 becomes 1, 2, 2.1), "
             "reorders the reference list to first-citation order and "
             "remaps in-text citations.", 32, INK, False),
            ("Out comes printable A4 HTML or clean Markdown — wording "
             "preserved verbatim.", 32, MUTED, False)]),
        ("Summary + deadlines", [
            (f"Extractive summary picks verbatim key sentences; "
             f"keywords here: {kw}.", 32, INK, False),
            ("A local deadline tracker exports .ics with 24 h and 2 h "
             "reminders to the student's phone.", 32, MUTED, False)]),
        ("Honest by design", [
            ("The core is rule-based and explainable: stable codes "
             "R01–R07 / D01–D03, one-sentence fixes, deterministic "
             "results.", 32, INK, False),
            ("It never grades content and never claims plagiarism "
             "detection. AI disclosure: an AI coding assistant helped "
             "build this; the product itself calls no AI model.", 30,
             MUTED, False)]),
        ("CampusDoc AI", [
            ("Check the format before the deadline — not after the "
             "marks are gone.", 34, ACCENT, False),
            ("github.com/LyLyTM/campusdoc-ai — MIT, Python standard "
             "library only.", 30, MUTED, False)]),
    ]
    return [slide(t, ls) for t, ls in slides]


def main():
    slides = build_slides()
    out = ROOT / "docs" / "demo.mp4"
    with tempfile.TemporaryDirectory() as tmp:
        listing = []
        for i, img in enumerate(slides):
            p = Path(tmp) / f"s{i}.png"
            img.save(p)
            listing += [f"file '{p}'", "duration 15"]
        listing.append(f"file '{Path(tmp) / f's{len(slides)-1}.png'}'")
        concat = Path(tmp) / "list.txt"
        concat.write_text("\n".join(listing))
        subprocess.run(
            ["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", str(concat),
             "-vf", "fps=30,format=yuv420p", "-c:v", "libx264",
             "-movflags", "+faststart", str(out)],
            check=True, capture_output=True)
    print(f"wrote {out} ({len(slides)} slides x 15s = {len(slides)*15}s)")


if __name__ == "__main__":
    main()
