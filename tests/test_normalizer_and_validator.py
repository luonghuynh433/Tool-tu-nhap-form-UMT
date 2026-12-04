"""Tests for Vietnamese normalization, paper-to-form mapping, and validation."""

from umt_tool.config import AppSettings
from umt_tool.normalizer import (
    normalize_class_name,
    normalize_date,
    normalize_high_school,
    normalize_phone,
    normalize_vietnamese_name,
    payload_to_record,
)
from umt_tool.schema import AdmissionRecord, PaperExtractionPayload
from umt_tool.validator import validate_record


def test_field_normalizers():
    assert normalize_vietnamese_name("  PHẠM VĂN   ANH ") == "Phạm Văn Anh"
    assert normalize_date("9/10/2009") == "09/10/2009"
    assert normalize_date("9-10-2009") == "09/10/2009"
    assert normalize_phone("0900 000 123") == "0900000123"
    assert normalize_phone("+84900000123") == "0900000123"
    assert normalize_class_name("12 a2") == "12A2"

    school1, inferred1 = normalize_high_school("Võ văn kiệt")
    assert school1 == "THPT Võ Văn Kiệt"
    assert inferred1 is True

    school2, inferred2 = normalize_high_school("THCS-THPT Hoa Sen")
    assert school2 == "THCS-THPT Hoa Sen"
    assert inferred2 is False


def test_payload_mapping_sample_sheet():
    payload = PaperExtractionPayload(
        student_name="PHẠM VĂN ANH",
        dob="19/10/2009",
        cccd="",
        gender="Nam",
        phone="0900 000 123",
        email="",
        raw_school_text="Võ Văn Kiệt",
        suggested_province="tp hcm",
        class_name="12a2",
        checked_majors=["an ninh mang"],
        scholarship="LIBERAL",
        uncertain_fields=[],
    )
    settings = AppSettings(ctv_name="Nguyễn Thị Trúc", default_entry_date="04/12/2026")
    record, inferred, _ = payload_to_record(payload, settings=settings)

    assert record.entry_date == "04/12/2026"
    assert record.ctv_name == "Nguyễn Thị Trúc"
    assert record.student_name == "Phạm Văn Anh"
    assert record.dob == "19/10/2009"
    assert record.gender == "Nam"
    assert record.phone == "0900000123"
    assert record.high_school == "THPT Võ Văn Kiệt"
    assert record.province == "TP. HCM"
    assert record.class_name == "12A2"
    assert record.major_1 == "An ninh mạng"
    assert record.major_2 == ""
    assert record.scholarship == "Liberal"
    assert "high_school" in inferred
    assert "province" in inferred

    report = validate_record(record, inferred_fields=inferred)
    assert report.is_valid_to_submit is True


def test_validation_catches_errors_and_duplicates():
    bad = AdmissionRecord(
        entry_date="2026-12-04",  # wrong format
        ctv_name="",  # missing required
        student_name="NGUYEN VAN A",  # all caps
        cccd="12345",  # not 12 digits
        phone="090000012",  # 9 digits
        high_school="THPT ABC",
        province="",  # missing required
        major_1="",  # missing required
    )
    report = validate_record(bad)
    assert report.is_valid_to_submit is False
    err_fields = {i.field for i in report.issues if i.level == "error"}
    assert {"entry_date", "ctv_name", "student_name", "cccd", "phone", "province", "major_1"} <= err_fields

    # Duplicate check
    dup_rec = AdmissionRecord(
        entry_date="04/12/2026",
        ctv_name="Nguyễn Thị Trúc",
        student_name="Phạm Văn Anh",
        phone="0900000123",
        high_school="THPT Võ Văn Kiệt",
        province="TP. HCM",
        major_1="An ninh mạng",
    )
    dup_report = validate_record(
        dup_rec,
        existing_submissions=[
            {
                "submitted_at": "2026-12-04T10:00:00+07:00",
                "record": {"student_name": "Phạm Văn Anh", "phone": "0900000123"},
            }
        ],
    )
    assert len(dup_report.duplicate_matches) == 1
    assert dup_report.duplicate_matches[0]["matched_on"] == ["SĐT"]
