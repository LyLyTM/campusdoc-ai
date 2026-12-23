# CampusDoc AI

Format checker for Vietnamese student documents — course reports and
formal petitions (đơn/kiến nghị). It checks structure against a
template, points at the exact line of each problem, and gives a
readiness score, so a student can fix formatting before the deadline
instead of losing marks for missing sections, broken numbering or
citations that do not match the reference list.

Built for **Cosmo Hacks 2026** (College/University division, Vietnam).
Build started 2026-12-22, inside the event build window
(2026-12-19 – 2027-01-18).

## Why rule-based at the core

The checker is deliberately rule-based: every finding has a stable
code (R01–R07 for reports, D01–D03 for petitions), a severity, the
line it points at and a one-sentence fix. That keeps it explainable,
deterministic and fully offline — no account, no document ever leaves
the student's machine. An optional AI summary layer is planned as a
clearly-labelled add-on; the core never grades academic content and
never claims to detect plagiarism.

## Quickstart (60 seconds, nothing to install)

```bash
python3 -m campusdoc check samples/bao-cao-mau.md
# Điểm sẵn sàng thể thức: 90/100 — warnings only (short sample)
python3 -m campusdoc check samples/don-mau.txt  # template auto-detected
# Điểm sẵn sàng thể thức: 100/100 — no findings
python3 app.py   # web UI at http://127.0.0.1:8765
```

## What works now

- Parser: paragraphs, numbered/chapter/keyword headings, sections
  (diacritic-insensitive matching, so "Ket luan" still matches).
- Report rules: title, required sections (mở đầu, nội dung, kết luận,
  tài liệu tham khảo), numbering continuity and level jumps, section
  and paragraph length, citation ↔ reference matching, total length,
  sentence/typing polish.
- Petition rules: national header, petition title, kính gửi, sender,
  request body, commitment, date wording, signature block.
- Readiness score: 100 − 15·errors − 5·warnings (format only).
- Web UI (`python3 app.py`, http://127.0.0.1:8765): paste text or open a
  .txt/.md file, pick report/petition, see score + findings by line.
  Analysis happens in memory; nothing is stored or sent anywhere.
- CLI (`python3 -m campusdoc check FILE [--template petition] [--json]`
  where FILE may be .txt/.md or a real .docx — paragraphs, heading
  styles and tables are extracted with the standard library only,
  with a zip-bomb size guard; `export` accepts .docx too,
  exit 2 when error-level findings exist, so it can gate a script).
- Clean export: renumbered Markdown (1 → 3 → 3.5 comes out 1 → 2 → 2.1,
  wording preserved verbatim) and printable A4 HTML, from the web UI
  download buttons or `python3 -m campusdoc export FILE --format md|html`.
  The reference list is reordered to first-citation order and in-text
  citations are remapped to match (uncited entries keep their order last).
- Extractive summary (`python3 -m campusdoc summary FILE
  [--sentences N] [--json]`): verbatim key sentences in original order
  plus folded keyword counts, scored by recurring content words with a
  lead bias; reference-list entries are excluded. No AI model — nothing
  is paraphrased, so the output is a safe abstract draft to edit.
- Deadline tracker: add course deadlines in the web UI or with
  `python3 -m campusdoc deadline add "Môn" 2027-01-18T17:00`; status is
  derived live (overdue / due within 48h / upcoming / done) and entries
  live in a local JSON file (`~/.campusdoc/deadlines.json`) — no
  account, nothing leaves the machine. Export open deadlines as an
  iCalendar file (`python3 -m campusdoc deadline export -o han-nop.ics`,
  reminders 24h and 2h ahead) to import into a phone or Google Calendar.

## Run the tests

```bash
python3 -m unittest discover -s tests -v
```

Python 3.12 standard library only — nothing to install.

## Demo

`docs/demo.mp4` (2:15, English on-screen text) walks through the
problem, a real checker run and the export/summary/deadline features;
`docs/demo-script.md` holds the narration. Regenerate with
`python3 tools/make_demo.py`. Gallery images (real runs on `samples/`,
regenerate with `python3 tools/make_gallery.py`):

![Report check](docs/gallery/01-report-check.png)
![Petition check](docs/gallery/02-petition-check.png)
![Extractive summary](docs/gallery/03-summary.png)
![Offline features](docs/gallery/04-offline-features.png)

## Roadmap

- Optional AI English-summary layer, clearly labelled AI-generated

## AI disclosure

This project was built with an AI coding assistant (Muse) during the
event build window, under the direction of the entrant. The product
itself contains no AI model or API in its core; any future AI summary
feature will be labelled in the UI and in the submission.

## License

MIT — see [LICENSE](LICENSE).
