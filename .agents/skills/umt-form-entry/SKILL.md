---
name: umt-form-entry
description: >-
  Use this skill whenever the user uploads or points to a photo of a handwritten UMT admissions/scholarship registration sheet and asks to extract data or fill the UMT Microsoft Form. Enforces mandatory human verification before any browser filling or submission.
---

# UMT Handwritten Form Data Entry Workflow

Before starting, make sure your extraction and normalization strictly obey:
- [AGENTS.md](../../../AGENTS.md)
- [docs/02-FORM-SCHEMA-AND-MAPPING.md](../../../docs/02-FORM-SCHEMA-AND-MAPPING.md)

## Step-by-Step Procedure

1. **Read & Extract From Image Without Fabricating:**
   - Read every handwritten field and checked box on the sheet.
   - Ignore sticky notes or unrelated papers beside/behind the main registration sheet.
   - Never invent unreadable digits, CCCD, email, or birth dates; mark uncertain fields explicitly.

2. **Normalize Into the 15 Microsoft Form Fields:**
   - `1. NGÀY NHẬP LIỆU`: Default to today (`dd/mm/yyyy`) unless the user gave a specific batch date.
   - `2.TÊN CTV NHẬP LIỆU`: Ask the user or check `data/settings.json` if configured.
   - `3.HỌ TÊN THÍ SINH`: Title Case Vietnamese with diacritics (never all-caps).
   - `4.NGÀY SINH`: `dd/mm/yyyy` (blank if omitted).
   - `5.SỐ CĂN CƯỚC CÔNG DÂN`: 12 digits (blank if omitted).
   - `6.GIỚI TÍNH`: `Nam` or `Nữ` or blank.
   - `7.SỐ ĐIỆN THOẠI`: 10 digits starting with `0` (required).
   - `8.EMAIL`: lowercase trimmed (blank if omitted).
   - `9.TÊN TRƯỜNG THPT`: Standardize prefix (`THPT ...`, `THCS-THPT ...`, etc.). Flag if prefix was inferred from a bare school name.
   - `10.TỈNH/THÀNH PHỐ TRƯỜNG THPT`: Must be one of `TP. HCM`, `Đắk Lắk`, `Đồng Nai`, `Khánh Hòa`, `Long An`, `Phú Yên`, `Tây Ninh`, `Khác`. Always flag for user confirmation when not explicitly written.
   - `11.LỚP`: Uppercase compact (e.g. `12A8`).
   - `12`, `13`, `14`: Up to 3 checked majors mapped to exact MS Form option names.
   - `15.LOẠI HỌC BỔNG DỰ TUYỂN`: `Global`, `Unique`, `Liberal`, `Future`, or `Sinh viên sáng lập`.

3. **MANDATORY HUMAN VERIFICATION GATE (STOP AND ASK):**
   - Present a clear Markdown table of all 15 fields showing extracted/inferred values and clearly highlighting:
     - Required fields missing from the paper (`NGÀY NHẬP LIỆU`, `TÊN CTV NHẬP LIỆU`, `TỈNH/THÀNH PHỐ TRƯỜNG THPT`)
     - Any normalized/inferred values (e.g. `THPT Tân Phong`)
     - Any blurry handwriting or multiple checked majors
   - Also output a clean JSON block matching `AdmissionRecord` in case the user wants to paste it into the Web UI.
   - **STOP HERE.** Ask the user to confirm or correct the values and explicitly specify whether they want:
     1. Preview only (`--preview-only`: fill the form visibly without clicking Submit), OR
     2. Approved submit (`--approved`: fill and click Submit).

4. **Execute Playwright Filling Only After Explicit Confirmation:**
   - Write the confirmed JSON to a temporary file under `data/` (never commit it) and run:
     - Preview: `python -m src.umt_tool.cli fill --json <file.json> --preview-only --keep-open`
     - Approved submit (ONLY when user explicitly says to submit): `python -m src.umt_tool.cli fill --json <file.json> --approved`
   - Report the resulting screenshot path and confirmation status back to the user.
