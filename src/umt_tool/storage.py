"""Local queue, submission audit log (JSONL), and UTF-8-BOM CSV export."""

from __future__ import annotations

import csv
import io
import json
import threading
import uuid
from datetime import datetime
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, Field

from .config import (
    QUEUE_PATH,
    SUBMISSIONS_PATH,
    VN_TZ,
    ensure_data_dirs,
)
from .schema import FORM_FIELDS, AdmissionRecord

_LOCK = threading.Lock()


def now_iso_vn() -> str:
    """Return current ISO timestamp in Vietnam timezone."""
    return datetime.now(VN_TZ).isoformat(timespec="seconds")


class QueueItem(BaseModel):
    """One uploaded sheet waiting for OCR, review, preview, or submission."""

    id: str = Field(default_factory=lambda: uuid.uuid4().hex[:12])
    created_at: str = Field(default_factory=now_iso_vn)
    filename: str
    image_path: str
    rotation_deg: int = 0
    status: Literal[
        "pending_ocr",
        "pending_review",
        "previewed",
        "submitted",
        "error",
    ] = "pending_review"
    extraction_source: str = "manual"
    record: AdmissionRecord = Field(default_factory=AdmissionRecord)
    inferred_fields: list[str] = Field(default_factory=list)
    uncertain_fields: list[str] = Field(default_factory=list)
    handwriting_notes: str = ""
    last_error: str = ""
    preview_screenshot: str = ""
    submit_screenshot: str = ""
    submitted_at: str = ""


def load_queue() -> list[QueueItem]:
    """Read queue items from data/queue.json."""
    ensure_data_dirs()
    with _LOCK:
        if not QUEUE_PATH.exists():
            return []
        try:
            raw = json.loads(QUEUE_PATH.read_text(encoding="utf-8"))
            return [QueueItem.model_validate(item) for item in raw]
        except Exception:
            return []


def save_queue(items: list[QueueItem]) -> None:
    """Write queue items atomically to data/queue.json."""
    ensure_data_dirs()
    with _LOCK:
        payload = [item.model_dump() for item in items]
        tmp_path = QUEUE_PATH.with_suffix(".json.tmp")
        tmp_path.write_text(
            json.dumps(payload, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
        tmp_path.replace(QUEUE_PATH)


def get_queue_item(item_id: str) -> QueueItem | None:
    """Fetch a single queue item by ID."""
    for item in load_queue():
        if item.id == item_id:
            return item
    return None


def upsert_queue_item(item: QueueItem) -> QueueItem:
    """Insert or update a queue item."""
    items = load_queue()
    for idx, existing in enumerate(items):
        if existing.id == item.id:
            items[idx] = item
            save_queue(items)
            return item
    items.append(item)
    save_queue(items)
    return item


def delete_queue_item(item_id: str) -> bool:
    """Delete a queue item by ID."""
    items = load_queue()
    remaining = [i for i in items if i.id != item_id]
    if len(remaining) == len(items):
        return False
    save_queue(remaining)
    return True


def load_submissions() -> list[dict]:
    """Load submitted audit log entries from data/submissions.jsonl."""
    ensure_data_dirs()
    with _LOCK:
        if not SUBMISSIONS_PATH.exists():
            return []
        rows: list[dict] = []
        for line in SUBMISSIONS_PATH.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if not line:
                continue
            try:
                rows.append(json.loads(line))
            except Exception:
                continue
        return rows


def append_submission(
    *,
    record: AdmissionRecord,
    item_id: str = "",
    image_path: str = "",
    screenshot_path: str = "",
    confirmation_text: str = "",
) -> dict:
    """Append a verified, submitted form record to data/submissions.jsonl."""
    ensure_data_dirs()
    entry = {
        "submitted_at": now_iso_vn(),
        "item_id": item_id,
        "image_path": image_path,
        "screenshot_path": screenshot_path,
        "confirmation_text": confirmation_text,
        "record": record.model_dump(),
    }
    with _LOCK:
        with SUBMISSIONS_PATH.open("a", encoding="utf-8") as fh:
            fh.write(json.dumps(entry, ensure_ascii=False) + "\n")
    return entry


def export_submissions_csv() -> bytes:
    """Export submission history as UTF-8-BOM CSV for Excel compatibility on Windows."""
    rows = load_submissions()
    buf = io.StringIO()
    headers = ["submitted_at", *[f.display_label for f in FORM_FIELDS], "image_path"]
    writer = csv.writer(buf)
    writer.writerow(headers)
    for row in rows:
        rec = row.get("record", {})
        writer.writerow(
            [
                row.get("submitted_at", ""),
                *[rec.get(f.key, "") for f in FORM_FIELDS],
                row.get("image_path", ""),
            ]
        )
    return buf.getvalue().encode("utf-8-sig")
