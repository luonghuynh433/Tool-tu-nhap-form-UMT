"""API integration tests for the FastAPI review backend."""

import io
import json

from fastapi.testclient import TestClient
from PIL import Image

from umt_tool import config, storage
from umt_tool.web import app as web_app


def _isolate_storage(tmp_path, monkeypatch):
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


def test_upload_json_import_and_submit_gate(tmp_path, monkeypatch):
    _isolate_storage(tmp_path, monkeypatch)
    client = TestClient(web_app.app)

    meta = client.get("/api/meta")
    assert meta.status_code == 200
    assert meta.json()["mode"] == "local"
    assert len(meta.json()["fields"]) == 15

    home = client.get("/")
    assert home.status_code == 200
    assert "UMT Nhập Liệu Tuyển Sinh 2027" in home.text

    bridge_status = client.get("/api/bridge/status")
    assert bridge_status.status_code == 200
    assert bridge_status.json()["ok"] is True

    bridge_blocked = client.post(
        "/api/bridge/submit",
        json={"record": {"student_name": "Phạm Văn Anh"}, "confirmed_by_user": False},
    )
    assert bridge_blocked.status_code == 400

    # Configure default CTV
    res_set = client.post(
        "/api/settings",
        json={"ctv_name": "Nguyễn Thị Trúc", "default_province": "TP. HCM"},
    )
    assert res_set.status_code == 200
    assert res_set.json()["settings"]["ctv_name"] == "Nguyễn Thị Trúc"

    # Upload synthetic image
    img = Image.new("RGB", (200, 120), color=(240, 240, 240))
    buf = io.BytesIO()
    img.save(buf, format="JPEG")
    buf.seek(0)

    up = client.post(
        "/api/items/upload",
        files={"files": ("test_sheet.jpg", buf, "image/jpeg")},
        data={"auto_ocr": "false"},
    )
    assert up.status_code == 200
    item_id = up.json()["created"][0]["id"]

    # Import JSON extracted from chat/OCR
    sample_json = json.dumps(
        {
            "student_name": "Phạm Văn Anh",
            "dob": "19/10/2009",
            "gender": "Nam",
            "phone": "0900000123",
            "raw_school_text": "Võ Văn Kiệt",
            "class_name": "12A2",
            "checked_majors": ["An ninh mạng"],
            "scholarship": "LIBERAL",
        },
        ensure_ascii=False,
    )
    imp = client.post(f"/api/items/{item_id}/import-json", json={"raw_json": sample_json})
    assert imp.status_code == 200
    imported = imp.json()["item"]
    assert imported["record"]["high_school"] == "THPT Võ Văn Kiệt"
    assert imported["record"]["province"] == "TP. HCM"
    assert imported["validation"]["is_valid_to_submit"] is True

    # Submit MUST fail if confirmed_by_user is False
    sub_blocked = client.post(
        f"/api/items/{item_id}/submit",
        json={"confirmed_by_user": False},
    )
    assert sub_blocked.status_code == 400
    assert "xác nhận" in sub_blocked.json()["detail"].lower()

    # Rotate & fetch image endpoint
    rot = client.post(f"/api/items/{item_id}/rotate", json={"delta": 90})
    assert rot.status_code == 200
    assert rot.json()["item"]["rotation_deg"] == 90

    img_res = client.get(f"/api/items/{item_id}/image")
    assert img_res.status_code == 200
    assert img_res.headers["content-type"] == "image/jpeg"

    web_preview = client.get(f"/api/items/{item_id}/preview-web")
    assert web_preview.status_code == 200
    assert "text/html" in web_preview.headers["content-type"]
    assert "FORM NHẬP LIỆU TRƯỜNG NGUỒN NĂM 2027" in web_preview.text
    assert "Phạm Văn Anh" in web_preview.text
    assert "THPT Võ Văn Kiệt" in web_preview.text
    assert "An ninh mạng" in web_preview.text
    assert 'id="lockedSubmitBtn" disabled' in web_preview.text
    assert "readonly" not in web_preview.text
    assert 'type="radio"' in web_preview.text and 'disabled />' not in web_preview.text
