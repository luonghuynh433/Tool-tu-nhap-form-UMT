"""FastAPI backend for the UMT Admission Human-in-the-Loop Data Entry Tool."""

from __future__ import annotations

import io
import threading
import uuid
from pathlib import Path
from typing import Any

from fastapi import FastAPI, File, Form, HTTPException, Query, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, HTMLResponse, Response, StreamingResponse
from fastapi.staticfiles import StaticFiles
from PIL import Image, ImageOps
from pydantic import BaseModel, Field

from .preview_page import render_filled_ms_form_html
from ..config import (
    PROJECT_ROOT,
    SCREENSHOTS_DIR,
    UPLOADS_DIR,
    ensure_data_dirs,
    get_gemini_api_key,
    load_settings,
    save_gemini_api_key,
    save_settings,
    today_vn_str,
)
from ..form_filler import fill_microsoft_form
from ..normalizer import normalize_record
from ..ocr_gemini import extract_from_image, parse_manual_json
from ..schema import (
    FORM_FIELDS,
    GENDERS,
    MAJORS,
    MS_FORM_TITLE,
    MS_FORM_URL,
    PROVINCES,
    SCHOLARSHIPS,
    AdmissionRecord,
)
from ..storage import (
    QueueItem,
    append_submission,
    delete_queue_item,
    export_submissions_csv,
    get_queue_item,
    load_queue,
    load_submissions,
    now_iso_vn,
    upsert_queue_item,
)
from ..validator import validate_record

PUBLIC_DIR = PROJECT_ROOT / "public"
STATIC_DIR = PUBLIC_DIR / "static"
INDEX_PATH = PUBLIC_DIR / "index.html"

app = FastAPI(title="UMT Admission Auto-Entry Tool", version="0.1.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.middleware("http")
async def _ui_headers_middleware(request, call_next):
    response = await call_next(request)
    if request.url.path == "/" or request.url.path.startswith("/static/"):
        response.headers["Cache-Control"] = "no-store, must-revalidate"
    if request.headers.get("access-control-request-private-network") == "true":
        response.headers["Access-Control-Allow-Private-Network"] = "true"
    return response


app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")


class SettingsUpdateRequest(BaseModel):
    ctv_name: str = ""
    default_entry_date: str = ""
    default_province: str = ""
    gemini_model: str = "gemini-4-hydrogen"
    browser_channel: str = "auto"
    gemini_api_key: str | None = None


class ImportJsonRequest(BaseModel):
    raw_json: str


class UpdateItemRequest(BaseModel):
    record: AdmissionRecord
    clear_warnings: list[str] = Field(default_factory=list)
    handwriting_notes: str | None = None


class RotateRequest(BaseModel):
    delta: int = 90


class SubmitRequest(BaseModel):
    confirmed_by_user: bool = False
    headless: bool = False


class PreviewRequest(BaseModel):
    headless: bool = False
    keep_open: bool = True


def _serialize_item(item: QueueItem, submissions: list[dict] | None = None) -> dict[str, Any]:
    subs = submissions if submissions is not None else load_submissions()
    report = validate_record(
        item.record,
        inferred_fields=item.inferred_fields,
        uncertain_fields=item.uncertain_fields,
        existing_submissions=subs,
    )
    payload = item.model_dump()
    payload["validation"] = report.model_dump()
    payload["preview_screenshot_url"] = (
        f"/api/screenshots/{Path(item.preview_screenshot).name}"
        if item.preview_screenshot
        else ""
    )
    payload["preview_web_url"] = f"/api/items/{item.id}/preview-web"
    payload["submit_screenshot_url"] = (
        f"/api/screenshots/{Path(item.submit_screenshot).name}"
        if item.submit_screenshot
        else ""
    )
    return payload


@app.get("/")
def index() -> FileResponse:
    return FileResponse(INDEX_PATH)


@app.get("/api/meta")
def get_meta() -> dict[str, Any]:
    settings = load_settings()
    return {
        "mode": "local",
        "form_title": MS_FORM_TITLE,
        "form_url": MS_FORM_URL,
        "today_vn": today_vn_str(),
        "has_api_key": bool(get_gemini_api_key()),
        "settings": settings.model_dump(),
        "fields": [
            {
                "number": f.number,
                "key": f.key,
                "ms_title": f.ms_title,
                "display_label": f.display_label,
                "required": f.required,
                "field_type": f.field_type,
                "hint": f.hint,
                "options": list(f.options),
                "on_paper_form": f.on_paper_form,
            }
            for f in FORM_FIELDS
        ],
        "options": {
            "genders": list(GENDERS),
            "provinces": list(PROVINCES),
            "majors": list(MAJORS),
            "scholarships": list(SCHOLARSHIPS),
        },
    }


@app.post("/api/settings")
def update_settings(body: SettingsUpdateRequest) -> dict[str, Any]:
    current = load_settings()
    current.ctv_name = body.ctv_name.strip()
    current.default_entry_date = body.default_entry_date.strip()
    current.default_province = body.default_province.strip()
    current.gemini_model = body.gemini_model.strip() or "gemini-4-hydrogen"
    current.browser_channel = body.browser_channel.strip() or "auto"
    saved = save_settings(current)
    if body.gemini_api_key is not None and body.gemini_api_key.strip():
        save_gemini_api_key(body.gemini_api_key)
    return {
        "settings": saved.model_dump(),
        "has_api_key": bool(get_gemini_api_key()),
    }


@app.get("/api/items")
def list_items() -> dict[str, Any]:
    items = load_queue()
    subs = load_submissions()
    return {"items": [_serialize_item(item, subs) for item in items]}


@app.post("/api/items/upload")
async def upload_items(
    files: list[UploadFile] = File(...),
    auto_ocr: bool = Form(default=True),
) -> dict[str, Any]:
    ensure_data_dirs()
    settings = load_settings()
    has_key = bool(get_gemini_api_key())
    subs = load_submissions()
    created: list[dict[str, Any]] = []

    for up in files:
        suffix = Path(up.filename or "sheet.jpg").suffix.lower() or ".jpg"
        if suffix not in (".jpg", ".jpeg", ".png", ".webp", ".bmp"):
            suffix = ".jpg"
        item_id = uuid.uuid4().hex[:12]
        dest = UPLOADS_DIR / f"{item_id}{suffix}"
        content = await up.read()
        dest.write_bytes(content)

        draft = AdmissionRecord(
            entry_date=settings.default_entry_date or today_vn_str(),
            ctv_name=settings.ctv_name,
            province=settings.default_province,
        )
        normalized, inferred = normalize_record(draft, settings=settings)

        item = QueueItem(
            id=item_id,
            filename=up.filename or dest.name,
            image_path=str(dest),
            status="pending_review",
            extraction_source="manual",
            record=normalized,
            inferred_fields=inferred,
        )

        if auto_ocr and has_key:
            try:
                rec, payload, ocr_inferred, notes = extract_from_image(
                    dest,
                    settings=settings,
                    extra_rotation_deg=0,
                )
                item.record = rec
                item.inferred_fields = ocr_inferred
                item.uncertain_fields = list(payload.uncertain_fields)
                item.handwriting_notes = notes
                item.rotation_deg = payload.detected_rotation_deg % 360
                item.extraction_source = "gemini_ocr"
                item.last_error = ""
            except Exception as exc:
                item.last_error = f"Lỗi OCR: {exc}"

        upsert_queue_item(item)
        created.append(_serialize_item(item, subs))

    return {"created": created}


@app.post("/api/items/new-manual")
def create_manual_item() -> dict[str, Any]:
    settings = load_settings()
    draft = AdmissionRecord(
        entry_date=settings.default_entry_date or today_vn_str(),
        ctv_name=settings.ctv_name,
        province=settings.default_province,
    )
    normalized, inferred = normalize_record(draft, settings=settings)
    item = QueueItem(
        filename="Nhập thủ công / Dán JSON",
        image_path="",
        status="pending_review",
        extraction_source="manual",
        record=normalized,
        inferred_fields=inferred,
    )
    upsert_queue_item(item)
    return {"item": _serialize_item(item)}


@app.post("/api/items/{item_id}/ocr")
def run_ocr_for_item(item_id: str) -> dict[str, Any]:
    item = get_queue_item(item_id)
    if not item:
        raise HTTPException(status_code=404, detail="Không tìm thấy phiếu trong hàng đợi.")
    if not item.image_path or not Path(item.image_path).exists():
        raise HTTPException(status_code=400, detail="Phiếu này chưa có file ảnh đính kèm.")

    settings = load_settings()
    try:
        rec, payload, ocr_inferred, notes = extract_from_image(
            item.image_path,
            settings=settings,
            extra_rotation_deg=item.rotation_deg,
        )
    except Exception as exc:
        item.last_error = str(exc)
        upsert_queue_item(item)
        raise HTTPException(status_code=400, detail=str(exc))

    item.record = rec
    item.inferred_fields = ocr_inferred
    item.uncertain_fields = list(payload.uncertain_fields)
    item.handwriting_notes = notes
    item.rotation_deg = (item.rotation_deg + payload.detected_rotation_deg) % 360
    item.extraction_source = "gemini_ocr"
    item.last_error = ""
    if item.status == "error":
        item.status = "pending_review"
    upsert_queue_item(item)
    return {"item": _serialize_item(item)}


@app.post("/api/items/{item_id}/rotate")
def rotate_item_image(item_id: str, body: RotateRequest) -> dict[str, Any]:
    item = get_queue_item(item_id)
    if not item:
        raise HTTPException(status_code=404, detail="Không tìm thấy phiếu.")
    item.rotation_deg = (item.rotation_deg + body.delta) % 360
    upsert_queue_item(item)
    return {"item": _serialize_item(item)}


@app.post("/api/items/{item_id}/import-json")
def import_json_for_item(item_id: str, body: ImportJsonRequest) -> dict[str, Any]:
    item = get_queue_item(item_id)
    if not item:
        raise HTTPException(status_code=404, detail="Không tìm thấy phiếu.")
    settings = load_settings()
    try:
        rec, inferred, uncertain, notes = parse_manual_json(body.raw_json, settings=settings)
    except Exception as exc:
        raise HTTPException(status_code=400, detail=f"JSON không hợp lệ: {exc}")

    item.record = rec
    item.inferred_fields = inferred
    item.uncertain_fields = uncertain
    if notes:
        item.handwriting_notes = notes
    item.extraction_source = "json_import"
    item.last_error = ""
    upsert_queue_item(item)
    return {"item": _serialize_item(item)}


@app.put("/api/items/{item_id}")
def update_item(item_id: str, body: UpdateItemRequest) -> dict[str, Any]:
    item = get_queue_item(item_id)
    if not item:
        raise HTTPException(status_code=404, detail="Không tìm thấy phiếu.")
    settings = load_settings()
    normalized, _ = normalize_record(
        body.record,
        settings=settings,
        raw_school_text=body.record.high_school,
        apply_defaults=False,
        infer_school_prefix=False,
    )
    # Keep only explicit user-supplied values for empty optional fields; do not re-override cleared optional fields
    item.record = normalized
    cleared = set(body.clear_warnings)
    if cleared:
        item.inferred_fields = [k for k in item.inferred_fields if k not in cleared]
        item.uncertain_fields = [k for k in item.uncertain_fields if k not in cleared]
    else:
        # User manually saved edits — clear prior AI uncertain/inferred flags
        item.inferred_fields = []
        item.uncertain_fields = []
    if body.handwriting_notes is not None:
        item.handwriting_notes = body.handwriting_notes
    item.last_error = ""
    upsert_queue_item(item)
    return {"item": _serialize_item(item)}


@app.delete("/api/items/{item_id}")
def remove_item(item_id: str) -> dict[str, bool]:
    deleted = delete_queue_item(item_id)
    if not deleted:
        raise HTTPException(status_code=404, detail="Không tìm thấy phiếu.")
    return {"deleted": True}


@app.get("/api/items/{item_id}/image")
def get_item_image(item_id: str, rot: int | None = Query(default=None)) -> Response:
    item = get_queue_item(item_id)
    if not item or not item.image_path:
        raise HTTPException(status_code=404, detail="Không có ảnh cho phiếu này.")
    path = Path(item.image_path)
    if not path.exists():
        raise HTTPException(status_code=404, detail="Không tìm thấy file ảnh trên đĩa.")

    angle = (item.rotation_deg if rot is None else rot) % 360
    with Image.open(path) as img:
        img = ImageOps.exif_transpose(img)
        if angle != 0:
            img = img.rotate(-angle, expand=True)
        if img.mode != "RGB":
            img = img.convert("RGB")
        buf = io.BytesIO()
        img.save(buf, format="JPEG", quality=90)
        return Response(
            content=buf.getvalue(),
            media_type="image/jpeg",
            headers={"Cache-Control": "no-store"},
        )


@app.get("/api/screenshots/{filename}")
def get_screenshot(filename: str) -> FileResponse:
    safe_name = Path(filename).name
    target = SCREENSHOTS_DIR / safe_name
    if not target.exists():
        raise HTTPException(status_code=404, detail="Không tìm thấy ảnh chụp màn hình.")
    return FileResponse(target)


@app.get("/api/items/{item_id}/preview-web", response_class=HTMLResponse)
def get_preview_web_page(item_id: str) -> HTMLResponse:
    item = get_queue_item(item_id)
    if not item:
        raise HTTPException(status_code=404, detail="Không tìm thấy phiếu.")
    status_label = (
        "Điền thử & Chỉnh sửa trên Microsoft Form (KHÔNG cho Submit)"
        if item.status == "previewed"
        else "Xem trước & Chỉnh sửa Microsoft Form (KHÔNG cho Submit)"
    )
    return HTMLResponse(
        content=render_filled_ms_form_html(
            item.record,
            item_id=item.id,
            status_label=status_label,
        ),
        headers={"Cache-Control": "no-store"},
    )


@app.post("/api/items/{item_id}/preview")
def preview_form_fill(item_id: str, body: PreviewRequest) -> dict[str, Any]:
    item = get_queue_item(item_id)
    if not item:
        raise HTTPException(status_code=404, detail="Không tìm thấy phiếu.")

    settings = load_settings()
    channel = settings.browser_channel or "auto"
    ready_event = threading.Event()
    holder: dict[str, Any] = {}

    def _runner() -> None:
        try:
            res = fill_microsoft_form(
                item.record,
                submit=False,
                approved_by_user=False,
                headless=body.headless,
                browser_channel=channel,
                item_id=item.id,
                keep_open_for_preview=body.keep_open and not body.headless,
                on_preview_ready=ready_event,
                preview_holder=holder,
            )
            holder["result"] = res
        except Exception as exc:
            holder["error"] = str(exc)
            ready_event.set()

    thread = threading.Thread(target=_runner, daemon=True)
    thread.start()
    finished = ready_event.wait(timeout=55)
    if not finished:
        raise HTTPException(status_code=504, detail="Quá thời gian mở và điền thử Microsoft Form.")
    if "error" in holder:
        item.last_error = holder["error"]
        upsert_queue_item(item)
        raise HTTPException(status_code=500, detail=holder["error"])

    res = holder.get("result")
    if not res or not res.success:
        raise HTTPException(status_code=500, detail="Điền thử form không thành công.")

    item.status = "previewed"
    item.preview_screenshot = res.screenshot_path
    item.last_error = ""
    upsert_queue_item(item)
    return {
        "item": _serialize_item(item),
        "browser_used": res.browser_used,
        "filled_fields": res.filled_fields,
    }


@app.post("/api/items/{item_id}/submit")
def submit_form(item_id: str, body: SubmitRequest) -> dict[str, Any]:
    if not body.confirmed_by_user:
        raise HTTPException(
            status_code=400,
            detail="Bị từ chối: Bạn phải xác nhận đã kiểm tra thông tin trước khi gửi form.",
        )

    item = get_queue_item(item_id)
    if not item:
        raise HTTPException(status_code=404, detail="Không tìm thấy phiếu.")

    subs = load_submissions()
    report = validate_record(item.record, existing_submissions=subs)
    if not report.is_valid_to_submit:
        err_msgs = " | ".join(i.message for i in report.issues if i.level == "error")
        raise HTTPException(status_code=400, detail=f"Dữ liệu chưa hợp lệ: {err_msgs}")

    settings = load_settings()
    channel = settings.browser_channel or "auto"

    try:
        res = fill_microsoft_form(
            item.record,
            submit=True,
            approved_by_user=True,
            headless=body.headless,
            browser_channel=channel,
            item_id=item.id,
        )
    except Exception as exc:
        item.status = "error"
        item.last_error = str(exc)
        upsert_queue_item(item)
        raise HTTPException(status_code=500, detail=f"Lỗi khi gửi Microsoft Form: {exc}")

    append_submission(
        record=item.record,
        item_id=item.id,
        image_path=item.image_path,
        screenshot_path=res.screenshot_path,
        confirmation_text=res.confirmation_text,
    )
    item.status = "submitted"
    item.submit_screenshot = res.screenshot_path
    item.submitted_at = now_iso_vn()
    item.last_error = ""
    upsert_queue_item(item)
    return {
        "item": _serialize_item(item),
        "confirmation_text": res.confirmation_text,
        "browser_used": res.browser_used,
    }


@app.get("/api/submissions")
def list_submissions() -> dict[str, Any]:
    return {"submissions": list(reversed(load_submissions()))}


@app.get("/api/submissions/export.csv")
def download_submissions_csv() -> StreamingResponse:
    data = export_submissions_csv()
    return StreamingResponse(
        io.BytesIO(data),
        media_type="text/csv; charset=utf-8",
        headers={
            "Content-Disposition": 'attachment; filename="umt_submissions.csv"',
        },
    )


class BridgePayload(BaseModel):
    record: AdmissionRecord
    confirmed_by_user: bool = False
    headless: bool = False
    keep_open: bool = True


@app.get("/api/bridge/status")
def bridge_status() -> dict[str, Any]:
    return {"ok": True, "mode": "local_playwright_bridge"}


@app.post("/api/bridge/preview")
def bridge_preview(body: BridgePayload) -> dict[str, Any]:
    settings = load_settings()
    channel = settings.browser_channel or "auto"
    ready_event = threading.Event()
    holder: dict[str, Any] = {}

    def _runner() -> None:
        try:
            holder["result"] = fill_microsoft_form(
                body.record,
                submit=False,
                approved_by_user=False,
                headless=body.headless,
                browser_channel=channel,
                item_id="bridge",
                keep_open_for_preview=body.keep_open and not body.headless,
                on_preview_ready=ready_event,
                preview_holder=holder,
            )
        except Exception as exc:
            holder["error"] = str(exc)
            ready_event.set()

    threading.Thread(target=_runner, daemon=True).start()
    if not ready_event.wait(timeout=55):
        raise HTTPException(status_code=504, detail="Quá thời gian mở Microsoft Form.")
    if "error" in holder:
        raise HTTPException(status_code=500, detail=holder["error"])
    res = holder.get("result")
    return {
        "success": bool(res and res.success),
        "browser_used": res.browser_used if res else "",
        "filled_fields": res.filled_fields if res else {},
    }


@app.post("/api/bridge/submit")
def bridge_submit(body: BridgePayload) -> dict[str, Any]:
    if not body.confirmed_by_user:
        raise HTTPException(
            status_code=400,
            detail="Bị từ chối: Phải có xác nhận của người dùng trước khi gửi.",
        )
    subs = load_submissions()
    report = validate_record(body.record, existing_submissions=subs)
    if not report.is_valid_to_submit:
        err_msgs = " | ".join(i.message for i in report.issues if i.level == "error")
        raise HTTPException(status_code=400, detail=f"Dữ liệu chưa hợp lệ: {err_msgs}")

    settings = load_settings()
    channel = settings.browser_channel or "auto"
    res = fill_microsoft_form(
        body.record,
        submit=True,
        approved_by_user=True,
        headless=body.headless,
        browser_channel=channel,
        item_id="bridge",
    )
    append_submission(
        record=body.record,
        screenshot_path=res.screenshot_path,
        confirmation_text=res.confirmation_text,
    )
    return {
        "success": res.success,
        "confirmation_text": res.confirmation_text,
        "browser_used": res.browser_used,
    }
