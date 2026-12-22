"""CLI: python3 -m campusdoc check FILE [--template report|petition] [--json]

Exit code 0 when there are no error-level findings, 2 otherwise, so the
checker can gate a submission script. Reads stdin when FILE is '-'.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from .rules import ReportConfig, analyze

_ICON = {"error": "✗", "warn": "⚠", "info": "ℹ"}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="campusdoc")
    sub = parser.add_subparsers(dest="command", required=True)
    check = sub.add_parser("check", help="check a document's format")
    check.add_argument("file", help="UTF-8 text/Markdown file, or - for stdin")
    check.add_argument("--template", choices=("report", "petition"),
                       default="report")
    check.add_argument("--min-words", type=int, default=800)
    check.add_argument("--max-words", type=int, default=5000)
    check.add_argument("--json", action="store_true", help="emit JSON")
    args = parser.parse_args(argv)

    try:
        text = (sys.stdin.read() if args.file == "-"
                else Path(args.file).read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError) as exc:
        print(f"campusdoc: cannot read {args.file}: {exc}", file=sys.stderr)
        return 1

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
