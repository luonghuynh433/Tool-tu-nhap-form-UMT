"""Vietnamese text normalization and paper-to-Microsoft-Form field mapping."""

from __future__ import annotations

import re
import unicodedata
from typing import Iterable

from .config import AppSettings, today_vn_str
from .schema import (
    GENDERS,
    MAJORS,
    PROVINCES,
    SCHOLARSHIPS,
    AdmissionRecord,
    PaperExtractionPayload,
)

_SCHOOL_PREFIXES = (
    "TH-THCS-THPT",
    "THCS-THPT",
    "THPT",
    "THCS",
    "TT GDTX",
    "TT GDNN",
    "TRUNG TÂM GDTX",
    "TRUNG TÂM GDNN",
)

_PROVINCE_ALIASES: dict[str, str] = {
    "hcm": "TP. HCM",
    "tp hcm": "TP. HCM",
    "tp.hcm": "TP. HCM",
    "tp. hcm": "TP. HCM",
    "tphcm": "TP. HCM",
    "ho chi minh": "TP. HCM",
    "tp ho chi minh": "TP. HCM",
    "thanh pho ho chi minh": "TP. HCM",
    "sai gon": "TP. HCM",
    "dak lak": "Đắk Lắk",
    "daklak": "Đắk Lắk",
    "dong nai": "Đồng Nai",
    "khanh hoa": "Khánh Hòa",
    "long an": "Long An",
    "phu yen": "Phú Yên",
    "tay ninh": "Tây Ninh",
    "khac": "Khác",
}


def nfc(text: str | None) -> str:
    """Normalize Unicode to NFC and collapse internal whitespace."""
    if not text:
        return ""
    cleaned = unicodedata.normalize("NFC", str(text))
    return re.sub(r"\s+", " ", cleaned).strip()


def strip_accents(text: str) -> str:
    """Return lowercase ASCII-folded text for fuzzy Vietnamese option matching."""
    text = nfc(text).replace("đ", "d").replace("Đ", "D")
    nfkd = unicodedata.normalize("NFKD", text)
    ascii_str = "".join(ch for ch in nfkd if not unicodedata.combining(ch))
    return re.sub(r"[^a-z0-9]+", " ", ascii_str.lower()).strip()


def normalize_vietnamese_name(text: str | None) -> str:
    """Normalize Vietnamese full name to Title Case without all-caps."""
    cleaned = nfc(text)
    if not cleaned:
        return ""
    words = []
    for token in cleaned.split(" "):
        if "-" in token:
            parts = [p[:1].upper() + p[1:].lower() if p else "" for p in token.split("-")]
            words.append("-".join(parts))
        else:
            words.append(token[:1].upper() + token[1:].lower())
    return " ".join(words)


def normalize_date(text: str | None) -> str:
    """Normalize d/m/yyyy variants to dd/mm/yyyy when 4-digit year is present."""
    cleaned = nfc(text)
    if not cleaned:
        return ""
    m = re.fullmatch(r"(\d{1,2})\s*[/\-\.\s]\s*(\d{1,2})\s*[/\-\.\s]\s*(\d{4})", cleaned)
    if not m:
        return cleaned
    day, month, year = int(m.group(1)), int(m.group(2)), int(m.group(3))
    return f"{day:02d}/{month:02d}/{year:04d}"


def normalize_phone(text: str | None) -> str:
    """Normalize Vietnamese phone number characters (preserving digit count for validation)."""
    cleaned = nfc(text)
    if not cleaned:
        return ""
    digits = re.sub(r"[^\d+]", "", cleaned)
    if digits.startswith("+84") and len(digits) == 12:
        digits = "0" + digits[3:]
    elif digits.startswith("84") and len(digits) == 11:
        digits = "0" + digits[2:]
    return re.sub(r"\D", "", digits)


def normalize_cccd(text: str | None) -> str:
    """Keep digits only for CCCD."""
    cleaned = nfc(text)
    if not cleaned:
        return ""
    return re.sub(r"\D", "", cleaned)


def normalize_email(text: str | None) -> str:
    """Trim whitespace and lowercase email."""
    return nfc(text).replace(" ", "").lower()


def normalize_class_name(text: str | None) -> str:
    """Normalize high school class string like '12 a8' -> '12A8'."""
    cleaned = nfc(text)
    if not cleaned:
        return ""
    compact = re.sub(r"\s+", "", cleaned)
    return compact.upper()


def _format_school_core(core: str) -> str:
    if not core:
        return ""
    if core.isupper():
        return normalize_vietnamese_name(core)
    words = []
    for token in core.split(" "):
        if token[:1].islower():
            words.append(token[:1].upper() + token[1:].lower())
        else:
            words.append(token)
    return " ".join(words)


def normalize_high_school(text: str | None) -> tuple[str, bool]:
    """Normalize high school name and flag whether 'THPT ' prefix was inferred."""
    cleaned = nfc(text)
    if not cleaned:
        return "", False

    # Strip leading generic word "Trường" / "Truong" before standard prefix
    stripped = re.sub(r"^(?:trường|truong)\s+", "", cleaned, flags=re.IGNORECASE).strip()
    upper = stripped.upper()

    for prefix in _SCHOOL_PREFIXES:
        if upper.startswith(prefix + " ") or upper == prefix:
            rest = stripped[len(prefix):].strip()
            formatted_rest = _format_school_core(rest)
            return f"{prefix} {formatted_rest}".strip(), False
        # Handle missing space like "THPTVõ Văn Kiệt"
        if upper.startswith(prefix) and len(stripped) > len(prefix) and stripped[len(prefix)].isalpha():
            rest = stripped[len(prefix):].strip()
            formatted_rest = _format_school_core(rest)
            return f"{prefix} {formatted_rest}".strip(), False

    # No prefix found (e.g. student wrote "Tân Phong"): suggest "THPT ..." and flag inferred
    school_core = _format_school_core(stripped)
    return f"THPT {school_core}".strip(), True


def match_option(
    value: str | None,
    valid_options: Iterable[str],
    aliases: dict[str, str] | None = None,
) -> str:
    """Match an extracted option string against canonical Microsoft Form options."""
    cleaned = nfc(value)
    if not cleaned:
        return ""
    options = list(valid_options)
    if cleaned in options:
        return cleaned

    folded = strip_accents(cleaned)
    if aliases and folded in aliases:
        target = aliases[folded]
        if target in options:
            return target

    for opt in options:
        if strip_accents(opt) == folded:
            return opt

    return cleaned


def normalize_record(
    record: AdmissionRecord,
    settings: AppSettings | None = None,
    raw_school_text: str | None = None,
    *,
    apply_defaults: bool = True,
    infer_school_prefix: bool = True,
) -> tuple[AdmissionRecord, list[str]]:
    """Normalize all 15 fields and return (normalized_record, inferred_fields)."""
    inferred: list[str] = []

    entry_date = normalize_date(record.entry_date)
    if not entry_date and apply_defaults:
        entry_date = (
            normalize_date(settings.default_entry_date)
            if settings and settings.default_entry_date
            else today_vn_str()
        )
        inferred.append("entry_date")

    ctv_clean = nfc(record.ctv_name)
    if ctv_clean and ctv_clean.isupper():
        ctv_name = normalize_vietnamese_name(ctv_clean)
    else:
        ctv_name = ctv_clean
    if not ctv_name and apply_defaults and settings and settings.ctv_name:
        s_ctv = nfc(settings.ctv_name)
        ctv_name = normalize_vietnamese_name(s_ctv) if s_ctv.isupper() else s_ctv
        inferred.append("ctv_name")

    school_source = raw_school_text if raw_school_text is not None else record.high_school
    if infer_school_prefix:
        high_school, prefix_added = normalize_high_school(school_source)
        if prefix_added and high_school:
            inferred.append("high_school")
    else:
        high_school = nfc(school_source)

    province = match_option(record.province, PROVINCES, _PROVINCE_ALIASES)
    if not province and apply_defaults and settings and settings.default_province:
        province = match_option(settings.default_province, PROVINCES, _PROVINCE_ALIASES)
        if province:
            inferred.append("province")

    normalized = AdmissionRecord(
        entry_date=entry_date,
        ctv_name=ctv_name,
        student_name=normalize_vietnamese_name(record.student_name),
        dob=normalize_date(record.dob),
        cccd=normalize_cccd(record.cccd),
        gender=match_option(record.gender, GENDERS),
        phone=normalize_phone(record.phone),
        email=normalize_email(record.email),
        high_school=high_school,
        province=province,
        class_name=normalize_class_name(record.class_name),
        major_1=match_option(record.major_1, MAJORS),
        major_2=match_option(record.major_2, MAJORS),
        major_3=match_option(record.major_3, MAJORS),
        scholarship=match_option(record.scholarship, SCHOLARSHIPS),
    )
    return normalized, inferred


def payload_to_record(
    payload: PaperExtractionPayload,
    settings: AppSettings | None = None,
) -> tuple[AdmissionRecord, list[str], str]:
    """Convert raw OCR extraction payload into a normalized AdmissionRecord."""
    majors: list[str] = []
    for item in payload.checked_majors:
        matched = match_option(item, MAJORS)
        if matched and matched not in majors:
            majors.append(matched)

    extra_notes_parts: list[str] = []
    if payload.handwriting_notes.strip():
        extra_notes_parts.append(payload.handwriting_notes.strip())

    if len(majors) > 3:
        extra_notes_parts.append(
            f"Phiếu tích {len(majors)} ngành ({', '.join(majors)}). "
            "Microsoft Form chỉ nhận tối đa 3 nguyện vọng — vui lòng kiểm tra lại thứ tự."
        )
    elif len(majors) > 1:
        extra_notes_parts.append(
            "Phiếu tích nhiều ngành — vui lòng kiểm tra lại thứ tự Ngành 1 / 2 / 3."
        )

    province = match_option(payload.suggested_province, PROVINCES, _PROVINCE_ALIASES)
    province_inferred = False
    if province:
        province_inferred = True
    elif settings and settings.default_province:
        province = match_option(settings.default_province, PROVINCES, _PROVINCE_ALIASES)
        if province:
            province_inferred = True

    draft = AdmissionRecord(
        entry_date=(
            normalize_date(settings.default_entry_date)
            if settings and settings.default_entry_date
            else today_vn_str()
        ),
        ctv_name=normalize_vietnamese_name(settings.ctv_name) if settings else "",
        student_name=payload.student_name,
        dob=payload.dob,
        cccd=payload.cccd,
        gender=payload.gender,
        phone=payload.phone,
        email=payload.email,
        high_school=payload.raw_school_text,
        province=province,
        class_name=payload.class_name,
        major_1=majors[0] if len(majors) >= 1 else "",
        major_2=majors[1] if len(majors) >= 2 else "",
        major_3=majors[2] if len(majors) >= 3 else "",
        scholarship=payload.scholarship,
    )

    normalized, inferred = normalize_record(
        draft,
        settings=settings,
        raw_school_text=payload.raw_school_text,
    )
    if "entry_date" not in inferred:
        inferred.append("entry_date")
    if province_inferred and "province" not in inferred:
        inferred.append("province")

    # Preserve deterministic order without duplicates
    seen: set[str] = set()
    unique_inferred = [k for k in inferred if not (k in seen or seen.add(k))]
    return normalized, unique_inferred, " | ".join(extra_notes_parts)
