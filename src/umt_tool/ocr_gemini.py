"""Gemini Vision OCR extraction using the current google-genai Interactions API."""

from __future__ import annotations

import base64
import io
import json
import re
import time
from pathlib import Path

from PIL import Image, ImageOps

from .config import AppSettings, get_gemini_api_key
from .normalizer import payload_to_record
from .schema import (
    MAJORS,
    PROVINCES,
    SCHOLARSHIPS,
    AdmissionRecord,
    PaperExtractionPayload,
)

_OCR_SYSTEM_INSTRUCTION = (
    "Bạn là chuyên gia nhập liệu tuyển sinh Đại học UMT tại Việt Nam. "
    "Nhiệm vụ của bạn là đọc thật chính xác thông tin viết tay và các ô đánh dấu (✓, x, khoanh tròn) "
    "trên ảnh chụp 'Phiếu đăng ký dự tuyển học bổng năm 2027'. "
    "TUYỆT ĐỐI KHÔNG BỊA DỮ LIỆU: nếu ô nào để trống, không có chữ hoặc quá mờ không đọc chắc chắn, "
    "hãy để trống trường đó và đưa tên key trường vào `uncertain_fields`."
)


def _build_ocr_prompt() -> str:
    majors_text = ", ".join(MAJORS)
    provinces_text = ", ".join(PROVINCES)
    scholarships_text = ", ".join(SCHOLARSHIPS)
    return f"""
Hãy trích xuất toàn bộ dữ liệu từ ảnh chụp phiếu đăng ký tuyển sinh UMT này.

Quy tắc đọc chính xác:
1. Ảnh có thể bị xoay ngang (90°, 180°, 270°). Hãy xác định đúng `detected_rotation_deg` là góc cần xoay ảnh theo chiều kim đồng hồ để đọc xuôi bình thường (0, 90, 180 hoặc 270).
2. `student_name`: đọc chính xác họ tên tiếng Việt có dấu, viết Title Case (không viết IN HOA toàn bộ).
3. `dob`: ngày sinh viết tay (đưa về dd/mm/yyyy nếu đủ ngày/tháng/năm).
4. `cccd`: số CCCD nếu có viết, để trống nếu bỏ trống.
5. `gender`: chỉ trả `Nam` hoặc `Nữ` theo ô được tick, để trống nếu không tick.
6. `phone`: đọc thật cẩn thận từng chữ số điện thoại viết tay. Nếu chữ số nào mơ hồ/dễ nhầm (vd 0/6, 1/7, 3/8, 4/9), đưa `"phone"` vào `uncertain_fields` và ghi rõ trong `handwriting_notes`.
7. `email`: đọc chính xác nếu có, để trống nếu bỏ trống.
8. `raw_school_text`: đọc nguyên văn tên trường THPT học sinh viết tay (vd `Tân Phong` hoặc `THPT Võ Văn Kiệt`).
9. `suggested_province`: nếu tên trường THPT rất nổi tiếng và bạn biết chắc tỉnh/TP thuộc danh sách [{provinces_text}], gợi ý vào đây; nếu không chắc chắn 100%, để trống.
10. `class_name`: tên lớp (vd `12A8`), để trống nếu không ghi.
11. `checked_majors`: kiểm tra TẤT CẢ 10 ô ngành [{majors_text}]. Chỉ lấy các ô có dấu tick/chọn rõ ràng. Nếu học sinh đánh số 1, 2, 3 bên cạnh ô thì giữ đúng thứ tự số đó.
12. `scholarship`: kiểm tra các ô học bổng [{scholarships_text}] (trên phiếu thường in chữ hoa LIBERAL, UNIQUE, GLOBAL). Trả về tên khớp hoặc để trống nếu không tick.
13. Tuyệt đối bỏ qua các tờ giấy note rời nằm bên cạnh/phía sau không phải là nội dung của phiếu đăng ký chính.
""".strip()


def prepare_image_base64(image_path: Path, extra_rotation_deg: int = 0) -> tuple[str, str]:
    """Apply EXIF orientation + optional rotation, downscale if huge, and return (b64, mime_type)."""
    with Image.open(image_path) as img:
        img = ImageOps.exif_transpose(img)
        if extra_rotation_deg % 360 != 0:
            # PIL rotate is counter-clockwise; negative turns clockwise
            img = img.rotate(-(extra_rotation_deg % 360), expand=True)
        if img.mode not in ("RGB", "L"):
            img = img.convert("RGB")
        elif img.mode == "L":
            img = img.convert("RGB")

        max_side = 2048
        if max(img.size) > max_side:
            img.thumbnail((max_side, max_side), Image.Resampling.LANCZOS)

        buf = io.BytesIO()
        img.save(buf, format="JPEG", quality=92)
        b64 = base64.b64encode(buf.getvalue()).decode("utf-8")
        return b64, "image/jpeg"


def _parse_payload_json(raw_text: str) -> PaperExtractionPayload:
    cleaned = raw_text.strip()
    try:
        return PaperExtractionPayload.model_validate_json(cleaned)
    except Exception:
        match = re.search(r"\{.*\}", cleaned, flags=re.DOTALL)
        if match:
            return PaperExtractionPayload.model_validate_json(match.group(0))
        raise


_FALLBACK_MODELS: tuple[str, ...] = (
    "gemini-4-hydrogen",
    "gemini-3.5-flash-lite",
    "gemini-3.1-flash-lite",
)

_FALLBACK_MARKERS: tuple[str, ...] = (
    "503",
    "429",
    "404",
    "service_unavailable",
    "unavailable",
    "high demand",
    "overloaded",
    "resource_exhausted",
    "too_many_requests",
    "rate limit",
    "not_found",
    "no longer available",
    "timeout",
    "timed out",
)


def _should_fallback_error(exc: Exception) -> bool:
    msg = str(exc).lower()
    return any(marker in msg for marker in _FALLBACK_MARKERS)


def extract_from_image(
    image_path: str | Path,
    *,
    settings: AppSettings | None = None,
    api_key: str | None = None,
    extra_rotation_deg: int = 0,
) -> tuple[AdmissionRecord, PaperExtractionPayload, list[str], str]:
    """Run Gemini Vision OCR on an image with fast timeout and model fallback."""
    resolved_key = (api_key or get_gemini_api_key()).strip()
    if not resolved_key:
        raise RuntimeError(
            "Chưa cấu hình GEMINI_API_KEY. Hãy thêm key trong Cài đặt / file .env, "
            "hoặc dùng tính năng Dán JSON / Antigravity Chat."
        )

    from google import genai

    path = Path(image_path)
    if not path.exists():
        raise FileNotFoundError(f"Không tìm thấy file ảnh: {path}")

    b64_image, mime_type = prepare_image_base64(path, extra_rotation_deg=extra_rotation_deg)
    primary_model = (
        settings.gemini_model
        if settings and settings.gemini_model
        else "gemini-4-hydrogen"
    )
    candidate_models = [
        primary_model,
        *[m for m in _FALLBACK_MODELS if m != primary_model],
    ]

    # Disable SDK's 5-attempt exponential backoff so fallback switches models in ~1s
    client = genai.Client(
        api_key=resolved_key,
        http_options={
            "retry_options": {"attempts": 1},
            "timeout": 30000,
        },
    )
    interaction = None
    model_used = primary_model
    last_exc: Exception | None = None

    for candidate in candidate_models:
        try:
            interaction = client.interactions.create(
                model=candidate,
                system_instruction=_OCR_SYSTEM_INSTRUCTION,
                input=[
                    {"type": "text", "text": _build_ocr_prompt()},
                    {"type": "image", "data": b64_image, "mime_type": mime_type},
                ],
                response_format={
                    "type": "text",
                    "mime_type": "application/json",
                    "schema": PaperExtractionPayload.model_json_schema(),
                },
                store=False,
                timeout=30.0,
            )
            model_used = candidate
            break
        except Exception as exc:
            last_exc = exc
            if not _should_fallback_error(exc):
                raise
            continue

    if interaction is None:
        raise last_exc or RuntimeError("Không thể gọi Gemini API.")

    if not interaction.output_text:
        raise RuntimeError("Gemini API không trả về nội dung JSON.")

    payload = _parse_payload_json(interaction.output_text)
    record, inferred_fields, notes = payload_to_record(payload, settings=settings)
    if model_used != primary_model:
        prefix_note = f"[Đã tự động chuyển sang model dự phòng: {model_used}]"
        notes = f"{prefix_note} {notes}".strip()
    return record, payload, inferred_fields, notes


def parse_manual_json(
    raw_json: str,
    *,
    settings: AppSettings | None = None,
) -> tuple[AdmissionRecord, list[str], list[str], str]:
    """Parse JSON extracted externally (e.g. from Antigravity chat) into a normalized record."""
    data = json.loads(raw_json)
    if "checked_majors" in data or "raw_school_text" in data:
        payload = PaperExtractionPayload.model_validate(data)
        record, inferred, notes = payload_to_record(payload, settings=settings)
        return record, inferred, list(payload.uncertain_fields), notes

    # Direct AdmissionRecord-shaped JSON
    from .normalizer import normalize_record

    draft = AdmissionRecord.model_validate(data)
    record, inferred = normalize_record(draft, settings=settings)
    return record, inferred, [], ""
