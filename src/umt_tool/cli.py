"""Command-line interface for OCR extraction, validation, and safe Playwright filling."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from .config import load_settings
from .form_filler import fill_microsoft_form
from .normalizer import normalize_record
from .ocr_gemini import extract_from_image, parse_manual_json
from .schema import AdmissionRecord
from .storage import append_submission, load_submissions
from .validator import validate_record


def _load_record_from_json_arg(json_arg: str) -> tuple[AdmissionRecord, list[str], list[str], str]:
    path = Path(json_arg)
    raw = path.read_text(encoding="utf-8") if path.exists() else json_arg
    settings = load_settings()
    return parse_manual_json(raw, settings=settings)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="umt-tool",
        description="UMT Admission Data Entry Automation CLI",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    # ocr
    p_ocr = sub.add_parser("ocr", help="Đọc ảnh phiếu viết tay bằng Gemini API")
    p_ocr.add_argument("image", help="Đường dẫn ảnh phiếu chụp")
    p_ocr.add_argument("--rotate", type=int, default=0, help="Xoay thêm (0/90/180/270)")

    # validate
    p_val = sub.add_parser("validate", help="Chuẩn hóa & kiểm tra hợp lệ JSON")
    p_val.add_argument("--json", required=True, help="Chuỗi JSON hoặc đường dẫn file .json")

    # fill
    p_fill = sub.add_parser("fill", help="Điền Microsoft Form bằng Playwright")
    p_fill.add_argument("--json", required=True, help="Chuỗi JSON hoặc đường dẫn file .json")
    mode_group = p_fill.add_mutually_exclusive_group()
    mode_group.add_argument(
        "--preview-only",
        action="store_true",
        default=True,
        help="Điền thử lên form để kiểm tra, KHÔNG bấm Submit (mặc định)",
    )
    mode_group.add_argument(
        "--approved",
        action="store_true",
        help="Xác nhận người dùng đã duyệt và cho phép bấm Submit",
    )
    p_fill.add_argument("--headless", action="store_true", help="Chạy ẩn không hiện cửa sổ trình duyệt")
    p_fill.add_argument(
        "--keep-open",
        action="store_true",
        help="Giữ cửa sổ trình duyệt mở ở chế độ preview cho tới khi bạn đóng",
    )
    p_fill.add_argument("--channel", default="", help="auto | chromium | msedge | chrome")

    args = parser.parse_args(argv)
    settings = load_settings()

    if args.command == "ocr":
        record, payload, inferred, notes = extract_from_image(
            args.image,
            settings=settings,
            extra_rotation_deg=args.rotate,
        )
        report = validate_record(
            record,
            inferred_fields=inferred,
            uncertain_fields=payload.uncertain_fields,
            existing_submissions=load_submissions(),
        )
        print(
            json.dumps(
                {
                    "record": record.model_dump(),
                    "inferred_fields": inferred,
                    "uncertain_fields": payload.uncertain_fields,
                    "detected_rotation_deg": payload.detected_rotation_deg,
                    "handwriting_notes": notes,
                    "validation": report.model_dump(),
                },
                ensure_ascii=False,
                indent=2,
            )
        )
        return 0

    if args.command == "validate":
        record, inferred, uncertain, notes = _load_record_from_json_arg(args.json)
        record, more_inferred = normalize_record(record, settings=settings)
        combined_inferred = list(dict.fromkeys([*inferred, *more_inferred]))
        report = validate_record(
            record,
            inferred_fields=combined_inferred,
            uncertain_fields=uncertain,
            existing_submissions=load_submissions(),
        )
        print(
            json.dumps(
                {
                    "record": record.model_dump(),
                    "inferred_fields": combined_inferred,
                    "uncertain_fields": uncertain,
                    "handwriting_notes": notes,
                    "validation": report.model_dump(),
                },
                ensure_ascii=False,
                indent=2,
            )
        )
        return 0 if report.is_valid_to_submit else 2

    if args.command == "fill":
        record, inferred, uncertain, _ = _load_record_from_json_arg(args.json)
        record, _ = normalize_record(record, settings=settings)
        submit_mode = bool(args.approved)
        channel = args.channel or settings.browser_channel or "auto"

        if not submit_mode:
            res = fill_microsoft_form(
                record,
                submit=False,
                approved_by_user=False,
                headless=args.headless,
                browser_channel=channel,
                keep_open_for_preview=args.keep_open,
            )
            print(json.dumps(res.__dict__, ensure_ascii=False, indent=2))
            return 0

        res = fill_microsoft_form(
            record,
            submit=True,
            approved_by_user=True,
            headless=args.headless,
            browser_channel=channel,
        )
        append_submission(
            record=record,
            screenshot_path=res.screenshot_path,
            confirmation_text=res.confirmation_text,
        )
        print(json.dumps(res.__dict__, ensure_ascii=False, indent=2))
        return 0

    return 1


if __name__ == "__main__":
    sys.exit(main())
