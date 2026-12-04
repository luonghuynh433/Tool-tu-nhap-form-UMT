"""Multi-dataset end-to-end integration tests for UMT admission tool."""

import io
import json
from types import SimpleNamespace

from fastapi.testclient import TestClient
from PIL import Image

from umt_tool import config, form_filler, storage
from umt_tool.web import app as web_app


def _isolate(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "DATA_DIR", tmp_path)
    monkeypatch.setattr(config, "UPLOADS_DIR", tmp_path / "uploads")
    monkeypatch.setattr(config, "SCREENSHOTS_DIR", tmp_path / "screenshots")
    monkeypatch.setattr(config, "QUEUE_PATH", tmp_path / "queue.json")
    monkeypatch.setattr(config, "SUBMISSIONS_PATH", tmp_path / "submissions.jsonl")
    monkeypatch.setattr(config, "SETTINGS_PATH", tmp_path / "settings.json")
    monkeypatch.setattr(config, "ENV_PATH", tmp_path / ".env")

    monkeypatch.setattr(storage, "QUEUE_PATH", tmp_path / "queue.json")
    monkeypatch.setattr(storage, "SUBMISSIONS_PATH", tmp_path / "submissions.jsonl")
    monkeypatch.setattr(web_app, "UPLOADS_DIR", tmp_path / "uploads")
    monkeypatch.setattr(web_app, "SCREENSHOTS_DIR", tmp_path / "screenshots")


def _make_jpeg_bytes(color=(240, 240, 240)) -> io.BytesIO:
    buf = io.BytesIO()
    Image.new("RGB", (320, 200), color=color).save(buf, format="JPEG")
    buf.seek(0)
    return buf


def test_multi_dataset_workflows_and_duplicate_detection(tmp_path, monkeypatch):
    _isolate(tmp_path, monkeypatch)
    client = TestClient(web_app.app)

    # Set session defaults
    res = client.post(
        "/api/settings",
        json={
            "ctv_name": "Lương Minh Anh",
            "default_entry_date": "05/12/2026",
            "default_province": "Khánh Hòa",
            "gemini_model": "gemini-3.5-flash-lite",
        },
    )
    assert res.status_code == 200

    # 1. Batch upload 3 synthetic sheets
    up = client.post(
        "/api/items/upload",
        files=[
            ("files", ("sheet_full.jpg", _make_jpeg_bytes((235, 245, 255)), "image/jpeg")),
            ("files", ("sheet_messy.jpg", _make_jpeg_bytes((245, 235, 245)), "image/jpeg")),
            ("files", ("sheet_bad.jpg", _make_jpeg_bytes((245, 245, 235)), "image/jpeg")),
        ],
        data={"auto_ocr": "false"},
    )
    assert up.status_code == 200
    created = up.json()["created"]
    assert len(created) == 3
    id_full, id_messy, id_bad = [c["id"] for c in created]

    # Dataset 1: All 15 fields populated (Female, 12-digit CCCD, Email, 3 majors, Global)
    payload_1 = {
        "entry_date": "05/12/2026",
        "ctv_name": "Lương Minh Anh",
        "student_name": "Trần Thị Minh Thư",
        "dob": "15/08/2009",
        "cccd": "056309001122",
        "gender": "Nữ",
        "phone": "0918765432",
        "email": "minhthu@example.com",
        "high_school": "THCS-THPT Nguyễn Khuyến",
        "province": "Khánh Hòa",
        "class_name": "12A1",
        "major_1": "Truyền thông đa phương tiện",
        "major_2": "Thiết kế đồ họa",
        "major_3": "Marketing",
        "scholarship": "Global",
    }
    r1 = client.post(f"/api/items/{id_full}/import-json", json={"raw_json": json.dumps(payload_1)})
    assert r1.status_code == 200
    item_1 = r1.json()["item"]
    assert item_1["validation"]["is_valid_to_submit"] is True
    assert item_1["validation"]["issues"] == []

    # Preview HTML reflects all 15 fields & remains editable with Submit locked
    p1 = client.get(f"/api/items/{id_full}/preview-web")
    assert p1.status_code == 200
    assert "Trần Thị Minh Thư" in p1.text
    assert "056309001122" in p1.text
    assert "Thiết kế đồ họa" in p1.text
    assert 'id="lockedSubmitBtn" disabled' in p1.text

    # Dataset 2: Messy handwriting (>3 majors, ALL CAPS, +84 phone, unprefixed school, d-m-yyyy)
    payload_2 = {
        "student_name": "NGUYỄN BẢO NGỌC",
        "dob": "5-2-2009",
        "cccd": "",
        "gender": "Nữ",
        "phone": "+84912345678",
        "email": "  BaoNgoc@Example.COM ",
        "raw_school_text": "lê quý đôn",
        "suggested_province": "",
        "class_name": "12 c5",
        "checked_majors": [
            "Marketing",
            "Quản trị kinh doanh",
            "Kinh doanh quốc tế",
            "Logistics và Quản lý chuỗi cung ứng",
        ],
        "scholarship": "UNIQUE",
        "uncertain_fields": ["phone"],
    }
    r2 = client.post(f"/api/items/{id_messy}/import-json", json={"raw_json": json.dumps(payload_2)})
    assert r2.status_code == 200
    item_2 = r2.json()["item"]
    rec_2 = item_2["record"]
    assert rec_2["student_name"] == "Nguyễn Bảo Ngọc"
    assert rec_2["dob"] == "05/02/2009"
    assert rec_2["phone"] == "0912345678"
    assert rec_2["email"] == "baongoc@example.com"
    assert rec_2["high_school"] == "THPT Lê Quý Đôn"
    assert rec_2["province"] == "Khánh Hòa"  # defaulted from session
    assert rec_2["class_name"] == "12C5"
    assert rec_2["major_1"] == "Marketing"
    assert rec_2["major_2"] == "Quản trị kinh doanh"
    assert rec_2["major_3"] == "Kinh doanh quốc tế"
    assert rec_2["scholarship"] == "Unique"
    assert "tối đa 3 nguyện vọng" in item_2["handwriting_notes"]
    assert "high_school" in item_2["inferred_fields"]
    assert "phone" in item_2["uncertain_fields"]

    # Manual edit clears AI review flags and updates record cleanly
    rec_2["class_name"] = "12C6"
    upd_2 = client.put(f"/api/items/{id_messy}", json={"record": rec_2})
    assert upd_2.status_code == 200
    assert upd_2.json()["item"]["record"]["class_name"] == "12C6"
    assert upd_2.json()["item"]["inferred_fields"] == []
    assert upd_2.json()["item"]["uncertain_fields"] == []

    # Dataset 3: Invalid data blocked even if confirmed_by_user=True
    payload_3 = {
        "entry_date": "2026/12/05",
        "ctv_name": "",
        "student_name": "LE VAN C",
        "dob": "31/02/2009",
        "cccd": "12345",
        "phone": "090123",
        "email": "invalid-email",
        "high_school": "THPT Test",
        "province": "",
        "major_1": "An ninh mạng",
        "major_2": "An ninh mạng",
    }
    r3 = client.post(f"/api/items/{id_bad}/import-json", json={"raw_json": json.dumps(payload_3)})
    assert r3.status_code == 200
    assert r3.json()["item"]["validation"]["is_valid_to_submit"] is False
    bad_submit = client.post(f"/api/items/{id_bad}/submit", json={"confirmed_by_user": True})
    assert bad_submit.status_code == 400

    # Mocked submit on Dataset 1 to verify audit log, CSV export, and duplicate detection
    monkeypatch.setattr(
        web_app,
        "fill_microsoft_form",
        lambda rec, **kw: form_filler.FormFillResult(
            success=True,
            mode="submitted",
            screenshot_path="",
            confirmation_text="Mocked submission OK",
            filled_fields=rec.model_dump(),
            browser_used="mock",
        ),
    )
    ok_submit = client.post(f"/api/items/{id_full}/submit", json={"confirmed_by_user": True})
    assert ok_submit.status_code == 200
    assert ok_submit.json()["item"]["status"] == "submitted"

    # Duplicate check: create another item sharing the same phone/CCCD
    dup_create = client.post("/api/items/new-manual").json()["item"]
    dup_id = dup_create["id"]
    client.post(f"/api/items/{dup_id}/import-json", json={"raw_json": json.dumps(payload_1)})
    items_list = client.get("/api/items").json()["items"]
    dup_item = next(i for i in items_list if i["id"] == dup_id)
    assert len(dup_item["validation"]["duplicate_matches"]) == 1
    assert set(dup_item["validation"]["duplicate_matches"][0]["matched_on"]) == {"SĐT", "CCCD"}

    # Submissions history + CSV download
    hist = client.get("/api/submissions").json()["submissions"]
    assert len(hist) == 1
    assert hist[0]["record"]["student_name"] == "Trần Thị Minh Thư"

    csv_resp = client.get("/api/submissions/export.csv")
    assert csv_resp.status_code == 200
    assert "Trần Thị Minh Thư" in csv_resp.content.decode("utf-8-sig")

    # Delete temporary manual item
    assert client.delete(f"/api/items/{dup_id}").status_code == 200
