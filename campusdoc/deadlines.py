"""Local deadline tracker: JSON file on the student's own machine.

No account, nothing leaves the device. Each entry is a course/task
name, a due datetime, an optional note and a done flag. Status is
derived, never stored: overdue, due-soon (<48h) or upcoming, so it is
always correct against the current clock. Writes are atomic (temp file
+ rename) so a crash mid-write cannot corrupt the list.
"""
from __future__ import annotations

import json
import os
import secrets
from datetime import datetime, timedelta, timezone
from pathlib import Path

DUE_SOON = timedelta(hours=48)
MAX_ENTRIES = 500


def default_path() -> Path:
    override = os.environ.get("CAMPUSDOC_DEADLINES")
    if override:
        return Path(override)
    return Path.home() / ".campusdoc" / "deadlines.json"


def parse_due(value: str) -> datetime:
    """Parse an ISO datetime; a naive value is read as local time."""
    text = value.strip().replace("Z", "+00:00")
    try:
        due = datetime.fromisoformat(text)
    except ValueError:
        raise ValueError(
            "Thời điểm hạn phải dạng ISO, ví dụ 2027-01-18T17:00") from None
    if due.tzinfo is None:
        due = due.astimezone()
    return due


def _load(path: Path) -> list[dict]:
    try:
        raw = path.read_text(encoding="utf-8")
    except FileNotFoundError:
        return []
    try:
        data = json.loads(raw)
    except ValueError:
        raise ValueError(f"File hạn nộp hỏng JSON: {path}") from None
    if not isinstance(data, list):
        raise ValueError(f"File hạn nộp không phải danh sách: {path}")
    return [e for e in data if isinstance(e, dict) and "id" in e and "due" in e]


def _save(path: Path, entries: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".json.tmp")
    tmp.write_text(json.dumps(entries, ensure_ascii=False, indent=2) + "\n",
                   encoding="utf-8")
    tmp.replace(path)


def status_of(entry: dict, now: datetime | None = None) -> str:
    if entry.get("done"):
        return "done"
    now = now or datetime.now(timezone.utc)
    due = parse_due(entry["due"])
    if due < now:
        return "overdue"
    if due - now <= DUE_SOON:
        return "due-soon"
    return "upcoming"


def _public(entry: dict, now: datetime | None = None) -> dict:
    return {**entry, "status": status_of(entry, now)}


def list_deadlines(path: Path | None = None,
                   now: datetime | None = None) -> list[dict]:
    """Entries sorted by due time, each with its derived status."""
    entries = _load(path or default_path())
    entries.sort(key=lambda e: parse_due(e["due"]))
    return [_public(e, now) for e in entries]


def add_deadline(title: str, due: str, note: str = "",
                 path: Path | None = None) -> dict:
    title = title.strip()
    if not title:
        raise ValueError("Tên môn/việc không được để trống.")
    if len(title) > 200 or len(note) > 500:
        raise ValueError("Tên tối đa 200 ký tự, ghi chú tối đa 500 ký tự.")
    path = path or default_path()
    entries = _load(path)
    if len(entries) >= MAX_ENTRIES:
        raise ValueError(f"Đã đạt giới hạn {MAX_ENTRIES} hạn nộp.")
    entry = {
        "id": secrets.token_hex(4),
        "title": title,
        "due": parse_due(due).isoformat(),
        "note": note.strip(),
        "done": False,
    }
    entries.append(entry)
    _save(path, entries)
    return _public(entry)


def _mutate(entry_id: str, path: Path | None, change) -> dict:
    path = path or default_path()
    entries = _load(path)
    for entry in entries:
        if entry["id"] == entry_id:
            change(entry)
            _save(path, entries)
            return _public(entry)
    raise ValueError(f"Không tìm thấy hạn nộp mã {entry_id}.")


def set_done(entry_id: str, done: bool = True,
             path: Path | None = None) -> dict:
    return _mutate(entry_id, path, lambda e: e.update(done=done))


def remove_deadline(entry_id: str, path: Path | None = None) -> dict:
    path = path or default_path()
    entries = _load(path)
    kept = [e for e in entries if e["id"] != entry_id]
    if len(kept) == len(entries):
        raise ValueError(f"Không tìm thấy hạn nộp mã {entry_id}.")
    _save(path, kept)
    return {"removed": entry_id}
