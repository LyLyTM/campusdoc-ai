"""CLI: python3 -m campusdoc check FILE [--template report|petition] [--json]
       python3 -m campusdoc export FILE [--format md|html] [-o OUT]
       python3 -m campusdoc summary FILE [--sentences N] [--json]
       python3 -m campusdoc deadline add "Môn" 2027-01-18T17:00 [--note ...]
       python3 -m campusdoc deadline list|done ID|remove ID|export [-o FILE.ics]

check exits 0 when there are no error-level findings, 2 otherwise, so
the checker can gate a submission script. export writes the clean copy
(renumbered Markdown or printable HTML) to stdout or -o. Reads stdin
when FILE is '-'. Deadlines live in a local JSON file
(~/.campusdoc/deadlines.json, override with CAMPUSDOC_DEADLINES).
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from . import deadlines
from .docx import read_docx
from .export import to_html, to_markdown
from .rules import ReportConfig, analyze
from .summary import summarize

_ICON = {"error": "✗", "warn": "⚠", "info": "ℹ"}
_STATUS = {"overdue": "🔴 quá hạn", "due-soon": "🟡 sắp tới (<48h)",
           "upcoming": "🟢 còn hạn", "done": "✅ đã xong"}


def _deadline(args) -> int:
    try:
        if args.action == "add":
            entry = deadlines.add_deadline(args.title, args.due,
                                           note=args.note or "")
            print(f"Đã thêm [{entry['id']}] {entry['title']} — "
                  f"hạn {entry['due']}")
        elif args.action == "list":
            items = deadlines.list_deadlines()
            if not items:
                print("Chưa có hạn nộp nào.")
            for e in items:
                note = f" ({e['note']})" if e["note"] else ""
                print(f"[{e['id']}] {_STATUS[e['status']]}  {e['due']}  "
                      f"{e['title']}{note}")
        elif args.action == "done":
            entry = deadlines.set_done(args.id)
            print(f"✅ Đã đánh dấu xong: {entry['title']}")
        elif args.action == "export":
            ics = deadlines.to_ics()
            if args.output:
                Path(args.output).write_text(ics, encoding="utf-8", newline="")
                print(f"Đã xuất lịch hạn nộp: {args.output}")
            else:
                sys.stdout.write(ics)
        else:  # remove
            deadlines.remove_deadline(args.id)
            print(f"Đã xóa hạn nộp {args.id}.")
    except ValueError as exc:
        print(f"campusdoc: {exc}", file=sys.stderr)
        return 1
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="campusdoc")
    sub = parser.add_subparsers(dest="command", required=True)
    check = sub.add_parser("check", help="check a document's format")
    check.add_argument("file", help="UTF-8 text/Markdown/.docx file, or - for stdin")
    check.add_argument("--template", choices=("auto", "report", "petition"),
                       default="auto")
    check.add_argument("--min-words", type=int, default=800)
    check.add_argument("--max-words", type=int, default=5000)
    check.add_argument("--json", action="store_true", help="emit JSON")
    export = sub.add_parser("export", help="write the clean copy")
    export.add_argument("file", help="UTF-8 text/Markdown/.docx file, or - for stdin")
    export.add_argument("--template", choices=("auto", "report", "petition"),
                        default="auto")
    export.add_argument("--format", choices=("md", "html"), default="md")
    export.add_argument("-o", "--output", help="output file (default stdout)")
    summary = sub.add_parser("summary", help="extractive summary + keywords (offline, verbatim sentences)")
    summary.add_argument("file", help="UTF-8 text/Markdown/.docx file, or - for stdin")
    summary.add_argument("--sentences", type=int, default=5)
    summary.add_argument("--json", action="store_true", help="emit JSON")
    deadline = sub.add_parser("deadline", help="local deadline tracker")
    dsub = deadline.add_subparsers(dest="action", required=True)
    dadd = dsub.add_parser("add", help="add a deadline")
    dadd.add_argument("title", help="course/task name")
    dadd.add_argument("due", help="ISO datetime, e.g. 2027-01-18T17:00")
    dadd.add_argument("--note", help="optional note")
    dsub.add_parser("list", help="list deadlines by due time")
    ddone = dsub.add_parser("done", help="mark a deadline done")
    ddone.add_argument("id")
    dremove = dsub.add_parser("remove", help="remove a deadline")
    dremove.add_argument("id")
    dexport = dsub.add_parser("export", help="export open deadlines as .ics calendar")
    dexport.add_argument("-o", "--output", help="output .ics file (default stdout)")
    args = parser.parse_args(argv)

    if args.command == "deadline":
        return _deadline(args)

    try:
        if args.file == "-":
            text = sys.stdin.read()
        elif args.file.lower().endswith(".docx"):
            text = read_docx(args.file)
        else:
            text = Path(args.file).read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError, ValueError) as exc:
        print(f"campusdoc: cannot read {args.file}: {exc}", file=sys.stderr)
        return 1

    if args.command == "summary":
        try:
            result = summarize(text, max_sentences=args.sentences)
        except ValueError as exc:
            print(f"campusdoc: {exc}", file=sys.stderr)
            return 1
        if args.json:
            print(json.dumps(result, ensure_ascii=False, indent=2))
        else:
            print("Tóm tắt trích xuất (câu nguyên văn, không phải AI viết lại):")
            for sentence in result["sentences"]:
                print(f"- {sentence}")
            if result["keywords"]:
                print("Từ khóa: " + ", ".join(
                    f"{w} ({n})" for w, n in result["keywords"]))
        return 0

    if args.command == "export":
        rendered = (to_html(text, template=args.template)
                    if args.format == "html"
                    else to_markdown(text, template=args.template))
        if args.output:
            try:
                Path(args.output).write_text(rendered, encoding="utf-8")
            except OSError as exc:
                print(f"campusdoc: cannot write {args.output}: {exc}",
                      file=sys.stderr)
                return 1
        else:
            sys.stdout.write(rendered)
        return 0

    cfg = ReportConfig(min_words=args.min_words, max_words=args.max_words)
    result = analyze(text, template=args.template, cfg=cfg)

    if args.json:
        print(json.dumps(result, ensure_ascii=False, indent=2))
    else:
        print(f"Điểm sẵn sàng thể thức: {result['score']}/100 "
              f"({result['total_words']} từ, mẫu {result['template']})")
        if not result["findings"]:
            print("✅ Không phát hiện lỗi thể thức nào.")
        for f in result["findings"]:
            print(f"{_ICON.get(f['level'], '·')} [{f['code']}] "
                  f"dòng {f['line']}: {f['suggestion']}")
            if f["excerpt"]:
                print(f"    “{f['excerpt']}”")
    return 2 if any(f["level"] == "error" for f in result["findings"]) else 0


if __name__ == "__main__":
    raise SystemExit(main())
