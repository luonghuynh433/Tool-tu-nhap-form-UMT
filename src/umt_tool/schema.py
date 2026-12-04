"""Single source of truth for the Microsoft Form schema, options, and data models."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Literal
from pydantic import BaseModel, Field

MS_FORM_URL = (
    "https://forms.cloud.microsoft/pages/responsepage.aspx"
    "?id=V44qZCYzFU-Q7LD4cLpTLBaIHPqpx3ROsI7lDq5vxCxUQUNVWDIyQ1BJMjcyUFhINFM5WDFSMzNTMi4u"
    "&route=shorturl"
)
MS_FORM_TITLE = "FORM NHẬP LIỆU TRƯỜNG NGUỒN NĂM 2027"

GENDERS: tuple[str, ...] = ("Nam", "Nữ")

PROVINCES: tuple[str, ...] = (
    "TP. HCM",
    "Đắk Lắk",
    "Đồng Nai",
    "Khánh Hòa",
    "Long An",
    "Phú Yên",
    "Tây Ninh",
    "Khác",
)

MAJORS: tuple[str, ...] = (
    "Công nghệ thông tin",
    "Khoa học máy tính",
    "An ninh mạng",
    "Truyền thông đa phương tiện",
    "Thiết kế đồ họa",
    "Quản lý thể dục thể thao",
    "Marketing",
    "Quản trị kinh doanh",
    "Kinh doanh quốc tế",
    "Logistics và Quản lý chuỗi cung ứng",
)

SCHOLARSHIPS: tuple[str, ...] = (
    "Global",
    "Unique",
    "Liberal",
    "Future",
    "Sinh viên sáng lập",
)


@dataclass(frozen=True)
class FormFieldSpec:
    """Metadata describing one question on the target Microsoft Form."""

    number: int
    key: str
    ms_title: str
    display_label: str
    required: bool
    field_type: Literal["text", "radio"]
    hint: str
    options: tuple[str, ...] = ()
    radio_group_name: str = ""
    on_paper_form: bool = True


FORM_FIELDS: tuple[FormFieldSpec, ...] = (
    FormFieldSpec(
        number=1,
        key="entry_date",
        ms_title="1. NGÀY NHẬP LIỆU",
        display_label="1. Ngày nhập liệu",
        required=True,
        field_type="text",
        hint="Định dạng ngày/tháng/năm, ví dụ: 26/11/2026",
        on_paper_form=False,
    ),
    FormFieldSpec(
        number=2,
        key="ctv_name",
        ms_title="2.TÊN CTV NHẬP LIỆU",
        display_label="2. Tên CTV nhập liệu",
        required=True,
        field_type="text",
        hint="Họ tên đầy đủ có dấu, ví dụ: Nguyễn Thị Trúc",
        on_paper_form=False,
    ),
    FormFieldSpec(
        number=3,
        key="student_name",
        ms_title="3.HỌ TÊN THÍ SINH",
        display_label="3. Họ tên thí sinh",
        required=True,
        field_type="text",
        hint="Tiếng Việt có dấu, không viết in hoa toàn bộ, ví dụ: Phạm Văn Anh",
    ),
    FormFieldSpec(
        number=4,
        key="dob",
        ms_title="4.NGÀY SINH",
        display_label="4. Ngày sinh",
        required=False,
        field_type="text",
        hint="Ngày/Tháng/Năm, ví dụ: 19/10/2009",
    ),
    FormFieldSpec(
        number=5,
        key="cccd",
        ms_title="5.SỐ CĂN CƯỚC CÔNG DÂN",
        display_label="5. Số CCCD",
        required=False,
        field_type="text",
        hint="Đủ 12 số nếu có, ví dụ: 040308002264",
    ),
    FormFieldSpec(
        number=6,
        key="gender",
        ms_title="6.GIỚI TÍNH",
        display_label="6. Giới tính",
        required=False,
        field_type="radio",
        hint="Chọn Nam hoặc Nữ",
        options=GENDERS,
        radio_group_name="r87e3ae6ad33e4ad5ba4fce73a186082e",
    ),
    FormFieldSpec(
        number=7,
        key="phone",
        ms_title="7.SỐ ĐIỆN THOẠI",
        display_label="7. Số điện thoại",
        required=True,
        field_type="text",
        hint="Đầy đủ 10 số, ví dụ: 0900000123",
    ),
    FormFieldSpec(
        number=8,
        key="email",
        ms_title="8.EMAIL",
        display_label="8. Email",
        required=False,
        field_type="text",
        hint="Email thí sinh (để trống nếu không ghi)",
    ),
    FormFieldSpec(
        number=9,
        key="high_school",
        ms_title="9.TÊN TRƯỜNG THPT",
        display_label="9. Tên trường THPT",
        required=True,
        field_type="text",
        hint="Ví dụ: THPT Võ Văn Kiệt / THCS-THPT Hoa Sen / TT GDTX & GDNN TP. Thủ Đức",
    ),
    FormFieldSpec(
        number=10,
        key="province",
        ms_title="10.TỈNH/THÀNH PHỐ TRƯỜNG THPT",
        display_label="10. Tỉnh/Thành phố trường THPT",
        required=True,
        field_type="radio",
        hint="Chọn tỉnh/thành phố của trường THPT",
        options=PROVINCES,
        radio_group_name="r9daf0dacce844fe683844685068aa075",
        on_paper_form=False,
    ),
    FormFieldSpec(
        number=11,
        key="class_name",
        ms_title="11.LỚP",
        display_label="11. Lớp",
        required=False,
        field_type="text",
        hint="Ví dụ: 12A2, 12A8",
    ),
    FormFieldSpec(
        number=12,
        key="major_1",
        ms_title="12.NGÀNH DỰ TUYỂN THỨ NHẤT",
        display_label="12. Ngành dự tuyển thứ nhất",
        required=True,
        field_type="radio",
        hint="Chọn 1 ngành ưu tiên đầu tiên",
        options=MAJORS,
        radio_group_name="r2453c2b914d44783965a7b84a11705a7",
    ),
    FormFieldSpec(
        number=13,
        key="major_2",
        ms_title="13.NGÀNH DỰ TUYỂN THỨ HAI",
        display_label="13. Ngành dự tuyển thứ hai",
        required=False,
        field_type="radio",
        hint="Tùy chọn (nếu thí sinh chọn từ 2 ngành)",
        options=MAJORS,
        radio_group_name="r0a4151881acc4acbb6da4b4eb7f0be25",
    ),
    FormFieldSpec(
        number=14,
        key="major_3",
        ms_title="14.NGÀNH DỰ TUYỂN THỨ BA",
        display_label="14. Ngành dự tuyển thứ ba",
        required=False,
        field_type="radio",
        hint="Tùy chọn (nếu thí sinh chọn từ 3 ngành)",
        options=MAJORS,
        radio_group_name="r5ba6ccd515844ae4a03169b6c7d19bd1",
    ),
    FormFieldSpec(
        number=15,
        key="scholarship",
        ms_title="15.LOẠI HỌC BỔNG DỰ TUYỂN",
        display_label="15. Loại học bổng dự tuyển",
        required=False,
        field_type="radio",
        hint="Global / Unique / Liberal / Future / Sinh viên sáng lập",
        options=SCHOLARSHIPS,
        radio_group_name="r4769510d149744f4b600bf6ae6742da0",
    ),
)

FIELD_BY_KEY: dict[str, FormFieldSpec] = {f.key: f for f in FORM_FIELDS}
REQUIRED_KEYS: tuple[str, ...] = tuple(f.key for f in FORM_FIELDS if f.required)


class AdmissionRecord(BaseModel):
    """Structured record corresponding 1-to-1 to the 15 Microsoft Form fields."""

    entry_date: str = Field(default="", description="Q1: Ngày nhập liệu dd/mm/yyyy")
    ctv_name: str = Field(default="", description="Q2: Tên CTV nhập liệu có dấu")
    student_name: str = Field(default="", description="Q3: Họ tên thí sinh (Title Case có dấu)")
    dob: str = Field(default="", description="Q4: Ngày sinh dd/mm/yyyy")
    cccd: str = Field(default="", description="Q5: Số CCCD 12 chữ số")
    gender: str = Field(default="", description="Q6: Nam hoặc Nữ hoặc rỗng")
    phone: str = Field(default="", description="Q7: Số điện thoại 10 chữ số")
    email: str = Field(default="", description="Q8: Email thí sinh")
    high_school: str = Field(default="", description="Q9: Tên trường THPT có tiền tố chuẩn")
    province: str = Field(default="", description="Q10: Tỉnh/Thành phố trường THPT")
    class_name: str = Field(default="", description="Q11: Lớp (vd 12A8)")
    major_1: str = Field(default="", description="Q12: Ngành dự tuyển thứ nhất")
    major_2: str = Field(default="", description="Q13: Ngành dự tuyển thứ hai")
    major_3: str = Field(default="", description="Q14: Ngành dự tuyển thứ ba")
    scholarship: str = Field(default="", description="Q15: Loại học bổng dự tuyển")


class PaperExtractionPayload(BaseModel):
    """Schema returned by Gemini Vision OCR before normalization and review."""

    student_name: str = Field(default="", description="Họ và tên viết tay trên phiếu, giữ nguyên dấu tiếng Việt.")
    dob: str = Field(default="", description="Ngày sinh viết tay trên phiếu (dd/mm/yyyy), để trống nếu không ghi.")
    cccd: str = Field(default="", description="Số CCCD viết tay trên phiếu, để trống nếu không ghi.")
    gender: str = Field(default="", description="Nam hoặc Nữ theo ô được tick; để trống nếu không tick.")
    phone: str = Field(default="", description="Số điện thoại viết tay trên phiếu.")
    email: str = Field(default="", description="Email viết tay trên phiếu, để trống nếu không ghi.")
    raw_school_text: str = Field(default="", description="Nguyên văn chữ viết tay ở mục Trường THPT.")
    suggested_province: str = Field(
        default="",
        description=(
            "Nếu biết chắc tỉnh/TP của trường THPT trong danh sách "
            "(TP. HCM, Đắk Lắk, Đồng Nai, Khánh Hòa, Long An, Phú Yên, Tây Ninh, Khác) thì gợi ý, nếu không chắc để trống."
        ),
    )
    class_name: str = Field(default="", description="Lớp viết tay trên phiếu, để trống nếu không ghi.")
    checked_majors: list[str] = Field(
        default_factory=list,
        description="Danh sách tên các ngành được tick/đánh dấu trên phiếu theo thứ tự ưu tiên.",
    )
    scholarship: str = Field(
        default="",
        description="Tên loại học bổng được tick (LIBERAL/UNIQUE/GLOBAL/...), để trống nếu không tick.",
    )
    uncertain_fields: list[str] = Field(
        default_factory=list,
        description="Tên key các trường có nét chữ mờ, tẩy xóa hoặc không chắc chắn.",
    )
    detected_rotation_deg: int = Field(
        default=0,
        description="Góc cần xoay theo chiều kim đồng hồ (0, 90, 180, 270) để ảnh phiếu đứng thẳng dễ đọc.",
    )
    handwriting_notes: str = Field(
        default="",
        description="Ghi chú ngắn gọn bằng tiếng Việt về điểm cần người nhập kiểm tra lại.",
    )


class ValidationIssue(BaseModel):
    """Single validation error or review warning."""

    field: str
    level: Literal["error", "warning", "info"]
    message: str


class ValidationReport(BaseModel):
    """Validation result controlling whether the record can be submitted."""

    is_valid_to_submit: bool
    issues: list[ValidationIssue] = Field(default_factory=list)
    duplicate_matches: list[dict] = Field(default_factory=list)
