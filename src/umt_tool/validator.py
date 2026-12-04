"""Validation rules and duplicate detection for AdmissionRecord."""

from __future__ import annotations

import re
from datetime import datetime
from typing import Iterable

from .schema import (
    FIELD_BY_KEY,
    GENDERS,
    MAJORS,
    PROVINCES,
    SCHOLARSHIPS,
    AdmissionRecord,
    ValidationIssue,
    ValidationReport,
)

_EMAIL_RE = re.compile(r"^[a-zA-Z0-9._%+\-]+@[a-zA-Z0-9.\-]+\.[a-zA-Z]{2,}$")


def _is_valid_ddmmyyyy(value: str) -> bool:
    if not re.fullmatch(r"\d{2}/\d{2}/\d{4}", value):
        return False
    try:
        datetime.strptime(value, "%d/%m/%Y")
        return True
    except ValueError:
        return False


def find_duplicates(
    record: AdmissionRecord,
    existing_submissions: Iterable[dict] | None,
) -> list[dict]:
    """Find prior local submissions sharing the same phone number or CCCD."""
    if not existing_submissions:
        return []
    matches: list[dict] = []
    phone = record.phone.strip()
    cccd = record.cccd.strip()
    for row in existing_submissions:
        prev = row.get("record", row)
        prev_phone = str(prev.get("phone", "")).strip()
        prev_cccd = str(prev.get("cccd", "")).strip()
        reasons: list[str] = []
        if phone and prev_phone and phone == prev_phone:
            reasons.append("SĐT")
        if cccd and prev_cccd and cccd == prev_cccd:
            reasons.append("CCCD")
        if reasons:
            matches.append(
                {
                    "matched_on": reasons,
                    "student_name": prev.get("student_name", ""),
                    "phone": prev_phone,
                    "cccd": prev_cccd,
                    "submitted_at": row.get("submitted_at", ""),
                }
            )
    return matches


def validate_record(
    record: AdmissionRecord,
    inferred_fields: Iterable[str] | None = None,
    uncertain_fields: Iterable[str] | None = None,
    existing_submissions: Iterable[dict] | None = None,
) -> ValidationReport:
    """Validate all 15 fields against Microsoft Form rules and flag review items."""
    issues: list[ValidationIssue] = []
    inferred_set = set(inferred_fields or ())
    uncertain_set = set(uncertain_fields or ())

    data = record.model_dump()

    # 1. Required fields check
    for key, spec in FIELD_BY_KEY.items():
        val = str(data.get(key, "")).strip()
        if spec.required and not val:
            issues.append(
                ValidationIssue(
                    field=key,
                    level="error",
                    message=f"Trường bắt buộc '{spec.display_label}' chưa có dữ liệu.",
                )
            )

    # 2. Entry date format
    if record.entry_date and not _is_valid_ddmmyyyy(record.entry_date):
        issues.append(
            ValidationIssue(
                field="entry_date",
                level="error",
                message="Ngày nhập liệu phải đúng định dạng dd/mm/yyyy (vd: 26/11/2026).",
            )
        )

    # 3. Student name casing (must not be ALL CAPS)
    if record.student_name:
        alpha_chars = [c for c in record.student_name if c.isalpha()]
        if len(alpha_chars) >= 2 and record.student_name == record.student_name.upper():
            issues.append(
                ValidationIssue(
                    field="student_name",
                    level="error",
                    message="Họ tên thí sinh không được viết IN HOA toàn bộ (quy định của form).",
                )
            )

    # 4. DOB format (optional)
    if record.dob:
        if not _is_valid_ddmmyyyy(record.dob):
            issues.append(
                ValidationIssue(
                    field="dob",
                    level="error",
                    message="Ngày sinh phải đúng định dạng dd/mm/yyyy (vd: 19/10/2009).",
                )
            )
        else:
            year = int(record.dob.split("/")[2])
            if year < 1995 or year > 2015:
                issues.append(
                    ValidationIssue(
                        field="dob",
                        level="warning",
                        message=f"Năm sinh {year} hơi khác thường với học sinh THPT 2027 — vui lòng kiểm tra lại.",
                    )
                )

    # 5. CCCD (optional, 12 digits if provided)
    if record.cccd and not re.fullmatch(r"\d{12}", record.cccd):
        issues.append(
            ValidationIssue(
                field="cccd",
                level="error",
                message=f"Số CCCD phải gồm đúng 12 chữ số (hiện có {len(record.cccd)} số).",
            )
        )

    # 6. Gender
    if record.gender and record.gender not in GENDERS:
        issues.append(
            ValidationIssue(
                field="gender",
                level="error",
                message="Giới tính chỉ nhận 'Nam', 'Nữ' hoặc để trống.",
            )
        )

    # 7. Phone (required, 10 digits starting with 0)
    if record.phone and not re.fullmatch(r"0\d{9}", record.phone):
        issues.append(
            ValidationIssue(
                field="phone",
                level="error",
                message=f"Số điện thoại phải đủ 10 số và bắt đầu bằng 0 (hiện có: '{record.phone}').",
            )
        )

    # 8. Email (optional)
    if record.email and not _EMAIL_RE.fullmatch(record.email):
        issues.append(
            ValidationIssue(
                field="email",
                level="warning",
                message="Định dạng Email có thể chưa hợp lệ — vui lòng kiểm tra lại nét chữ.",
            )
        )

    # 9. Province & Majors & Scholarship enum checks
    if record.province and record.province not in PROVINCES:
        issues.append(
            ValidationIssue(
                field="province",
                level="error",
                message=f"Tỉnh/TP '{record.province}' không nằm trong danh sách của Microsoft Form.",
            )
        )

    chosen_majors: list[str] = []
    for major_key in ("major_1", "major_2", "major_3"):
        val = str(data.get(major_key, "")).strip()
        if not val:
            continue
        if val not in MAJORS:
            issues.append(
                ValidationIssue(
                    field=major_key,
                    level="error",
                    message=f"Ngành '{val}' không khớp danh sách 10 ngành trên form.",
                )
            )
        elif val in chosen_majors:
            issues.append(
                ValidationIssue(
                    field=major_key,
                    level="warning",
                    message=f"Ngành '{val}' bị chọn trùng với nguyện vọng trước.",
                )
            )
        else:
            chosen_majors.append(val)

    if record.scholarship and record.scholarship not in SCHOLARSHIPS:
        issues.append(
            ValidationIssue(
                field="scholarship",
                level="error",
                message=f"Học bổng '{record.scholarship}' không khớp 5 lựa chọn trên form.",
            )
        )

    # 10. Inferred / uncertain review warnings
    for field_key in sorted(inferred_set):
        if field_key in FIELD_BY_KEY:
            issues.append(
                ValidationIssue(
                    field=field_key,
                    level="warning",
                    message=f"'{FIELD_BY_KEY[field_key].display_label}' được gợi ý/chuẩn hóa tự động — vui lòng xác nhận.",
                )
            )

    for field_key in sorted(uncertain_set):
        if field_key in FIELD_BY_KEY:
            issues.append(
                ValidationIssue(
                    field=field_key,
                    level="warning",
                    message=f"AI không chắc chắn chữ viết tay ở '{FIELD_BY_KEY[field_key].display_label}' — vui lòng soi kỹ ảnh.",
                )
            )

    # 11. Duplicate detection
    dups = find_duplicates(record, existing_submissions)
    if dups:
        desc = ", ".join(
            f"{d['student_name'] or 'Thí sinh'} (trùng {'/'.join(d['matched_on'])})"
            for d in dups[:3]
        )
        issues.append(
            ValidationIssue(
                field="phone",
                level="warning",
                message=f"Cảnh báo trùng lịch sử đã nộp: {desc}.",
            )
        )

    has_errors = any(issue.level == "error" for issue in issues)
    return ValidationReport(
        is_valid_to_submit=not has_errors,
        issues=issues,
        duplicate_matches=dups,
    )
