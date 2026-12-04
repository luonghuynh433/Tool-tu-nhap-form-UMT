"""Tests for Gemini OCR fast timeout and model fallback logic."""

import json
from types import SimpleNamespace

from PIL import Image

from umt_tool import ocr_gemini
from umt_tool.config import AppSettings


def test_ocr_falls_back_on_503_high_demand(tmp_path, monkeypatch):
    img_path = tmp_path / "sheet.jpg"
    Image.new("RGB", (100, 100), color=(255, 255, 255)).save(img_path, format="JPEG")

    calls: list[dict] = []
    client_inits: list[dict] = []

    class FakeInteractions:
        def create(self, **kwargs):
            calls.append(kwargs)
            if kwargs["model"] == "gemini-4-hydrogen":
                raise RuntimeError("Error code: 503 - {'error': {'code': 'service_unavailable'}}")
            payload = {
                "student_name": "Phạm Văn Anh",
                "dob": "19/10/2009",
                "cccd": "",
                "gender": "Nam",
                "phone": "0900000123",
                "email": "",
                "raw_school_text": "Võ Văn Kiệt",
                "suggested_province": "TP. HCM",
                "class_name": "12A2",
                "checked_majors": ["An ninh mạng"],
                "scholarship": "LIBERAL",
                "uncertain_fields": [],
                "detected_rotation_deg": 0,
                "handwriting_notes": "",
            }
            return SimpleNamespace(output_text=json.dumps(payload, ensure_ascii=False))

    class FakeClient:
        def __init__(self, api_key=None, http_options=None):
            client_inits.append({"api_key": api_key, "http_options": http_options})
            self.interactions = FakeInteractions()

    import google.genai as real_genai

    monkeypatch.setattr(real_genai, "Client", FakeClient)

    record, _, _, notes = ocr_gemini.extract_from_image(
        img_path,
        settings=AppSettings(ctv_name="Nguyễn Thị Trúc", gemini_model="gemini-4-hydrogen"),
        api_key="test-key",
    )

    assert client_inits[0]["http_options"]["retry_options"]["attempts"] == 1
    assert [c["model"] for c in calls] == [
        "gemini-4-hydrogen",
        "gemini-3.5-flash-lite",
    ]
    assert all(c["store"] is False for c in calls)
    assert record.student_name == "Phạm Văn Anh"
    assert record.major_1 == "An ninh mạng"
    assert "gemini-3.5-flash-lite" in notes
