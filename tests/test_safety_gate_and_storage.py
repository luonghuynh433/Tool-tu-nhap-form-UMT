"""Tests for the mandatory Human-in-the-Loop safety gate and local storage."""

import pytest

from umt_tool import config, storage
from umt_tool.form_filler import fill_microsoft_form
from umt_tool.schema import AdmissionRecord


def test_submit_blocked_without_explicit_approval():
    valid_rec = AdmissionRecord(
        entry_date="04/12/2026",
        ctv_name="Nguyễn Thị Trúc",
        student_name="Phạm Văn Anh",
        phone="0900000123",
        high_school="THPT Võ Văn Kiệt",
        province="TP. HCM",
        major_1="An ninh mạng",
    )
    with pytest.raises(PermissionError):
        fill_microsoft_form(valid_rec, submit=True, approved_by_user=False)


def test_submit_blocked_when_required_fields_invalid():
    invalid_rec = AdmissionRecord(student_name="Phạm Văn Anh")
    with pytest.raises(ValueError):
        fill_microsoft_form(invalid_rec, submit=True, approved_by_user=True)


def test_queue_and_csv_export(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "DATA_DIR", tmp_path)
    monkeypatch.setattr(config, "UPLOADS_DIR", tmp_path / "uploads")
    monkeypatch.setattr(config, "SCREENSHOTS_DIR", tmp_path / "screenshots")
    monkeypatch.setattr(config, "QUEUE_PATH", tmp_path / "queue.json")
    monkeypatch.setattr(config, "SUBMISSIONS_PATH", tmp_path / "submissions.jsonl")

    monkeypatch.setattr(storage, "QUEUE_PATH", tmp_path / "queue.json")
    monkeypatch.setattr(storage, "SUBMISSIONS_PATH", tmp_path / "submissions.jsonl")

    item = storage.QueueItem(
        filename="sheet1.jpg",
        image_path=str(tmp_path / "sheet1.jpg"),
        record=AdmissionRecord(
            entry_date="04/12/2026",
            ctv_name="Nguyễn Thị Trúc",
            student_name="Phạm Văn Anh",
            phone="0900000123",
            high_school="THPT Võ Văn Kiệt",
            province="TP. HCM",
            major_1="An ninh mạng",
            scholarship="Liberal",
        ),
    )
    storage.upsert_queue_item(item)
    loaded = storage.load_queue()
    assert len(loaded) == 1
    assert loaded[0].record.student_name == "Phạm Văn Anh"

    storage.append_submission(record=item.record, item_id=item.id)
    csv_bytes = storage.export_submissions_csv()
    assert csv_bytes.startswith(b"\xef\xbb\xbf")
    csv_text = csv_bytes.decode("utf-8-sig")
    assert "Phạm Văn Anh" in csv_text
    assert "An ninh mạng" in csv_text
