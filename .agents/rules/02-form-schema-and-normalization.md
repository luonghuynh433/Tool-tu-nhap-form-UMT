# Rule 02: Schema Microsoft Form & Quy Tắc Chuẩn Hóa Dữ Liệu

## Form Đích
- **Tên form:** `FORM NHẬP LIỆU TRƯỜNG NGUỒN NĂM 2027`
- **URL:** `https://forms.cloud.microsoft/pages/responsepage.aspx?id=V44qZCYzFU-Q7LD4cLpTLBaIHPqpx3ROsI7lDq5vxCxUQUNVWDIyQ1BJMjcyUFhINFM5WDFSMzNTMi4u&route=shorturl`
- **Cấu trúc:** 1 trang duy nhất, 15 câu hỏi, 1 nút `Submit` (`button[data-automation-id="submitButton"]`).

## Bảng 15 Câu Hỏi & Chuẩn Hóa

| STT | Nhãn trên MS Form | Bắt buộc | Kiểu | Quy tắc trích xuất & chuẩn hóa |
|---|---|---|---|---|
| 1 | `1. NGÀY NHẬP LIỆU` | Có (`*`) | Text | Định dạng `dd/mm/yyyy`. Không có trên phiếu giấy -> mặc định ngày hiện tại theo múi giờ VN (`Asia/Ho_Chi_Minh`) hoặc ngày batch do CTV chọn, gắn cờ kiểm tra nếu chưa cài sẵn. |
| 2 | `2.TÊN CTV NHẬP LIỆU` | Có (`*`) | Text | Tiếng Việt có dấu, Title Case (`Nguyễn Thị Trúc`). Không có trên phiếu giấy -> lấy từ cấu hình CTV đang đăng nhập/làm việc trên tool; bắt buộc người dùng điền nếu trống. |
| 3 | `3.HỌ TÊN THÍ SINH` | Có (`*`) | Text | Tiếng Việt có dấu, Title Case, **không viết IN HOA toàn bộ** (`Phạm Văn Anh`). |
| 4 | `4.NGÀY SINH` | Không | Text | Chuẩn hóa về `dd/mm/yyyy` (`19/10/2009`). Nếu chỉ có năm hoặc bị mờ, giữ nguyên phần đọc được và gắn cờ vàng kiểm tra. |
| 5 | `5.SỐ CĂN CƯỚC CÔNG DÂN` | Không | Text | Chỉ giữ ký tự số. Nếu có giá trị, phải đủ đúng **12 chữ số**. Nếu sai độ dài -> cảnh báo đỏ/vàng. |
| 6 | `6.GIỚI TÍNH` | Không | Radio | Chỉ nhận `Nam`, `Nữ`, hoặc rỗng (`null`). Dựa vào dấu tick ô `Nam` / `Nữ` trên phiếu. |
| 7 | `7.SỐ ĐIỆN THOẠI` | Có (`*`) | Text | Bỏ khoảng trắng/dấu chấm/gạch ngang. Bắt buộc **10 chữ số** bắt đầu bằng `0`. Nếu viết thiếu số hoặc mờ chữ số -> bắt buộc đánh dấu cần kiểm tra lại. |
| 8 | `8.EMAIL` | Không | Text | Cắt khoảng trắng, chuyển chữ thường. Kiểm tra sơ bộ định dạng email nếu có giá trị. *(Lưu ý: form gốc có lỗi typo dòng lưu ý của Q8 ghi nhầm thành 10 số, tool vẫn xử lý Q8 là Email).* |
| 9 | `9.TÊN TRƯỜNG THPT` | Có (`*`) | Text | Chuẩn hóa theo cú pháp form (`THPT Võ Văn Kiệt`, `THCS-THPT Hoa Sen`, `TH-THCS-THPT Ngô Thời Nhiệm`, `TT GDTX & GDNN TP. Thủ Đức`). Nếu thí sinh chỉ viết tên riêng (vd `Tân Phong`), gợi ý `THPT Tân Phong` và **gắn cờ vàng** để CTV xác nhận lại. |
| 10 | `10.TỈNH/THÀNH PHỐ TRƯỜNG THPT` | Có (`*`) | Radio | Chỉ được chọn 1 trong 8 giá trị: `TP. HCM`, `Đắk Lắk`, `Đồng Nai`, `Khánh Hòa`, `Long An`, `Phú Yên`, `Tây Ninh`, `Khác`. Không có trên phiếu giấy -> lấy theo cấu hình đợt nhập liệu hoặc gợi ý từ tên trường kèm cờ vàng bắt buộc CTV xác nhận. |
| 11 | `11.LỚP` | Không | Text | Chuẩn hóa bỏ khoảng trắng thừa, viết hoa chữ cái lớp (`12A8`, `12A2`). |
| 12 | `12.NGÀNH DỰ TUYỂN THỨ NHẤT` | Có (`*`) | Radio | Chọn 1 trong 10 ngành đúng chính tả của form. Nếu thí sinh đánh dấu nhiều ngành, lấy ngành đầu tiên vào Q12 (ưu tiên thứ tự từ trên xuống / trái sang phải hoặc đánh số tay 1-2-3 nếu thí sinh có ghi số) và gắn cờ nếu >1 ngành để CTV kiểm tra thứ tự. |
| 13 | `13.NGÀNH DỰ TUYỂN THỨ HAI` | Không | Radio | Ngành được chọn thứ 2 (nếu thí sinh chọn >= 2 ngành). |
| 14 | `14.NGÀNH DỰ TUYỂN THỨ BA` | Không | Radio | Ngành được chọn thứ 3 (nếu thí sinh chọn >= 3 ngành). Nếu chọn > 3 ngành trên phiếu -> cảnh báo đỏ/vàng vì form chỉ hỗ trợ tối đa 3 nguyện vọng. |
| 15 | `15.LOẠI HỌC BỔNG DỰ TUYỂN` | Không | Radio | Ánh xạ đúng chính tả Pascal/Title Case: `Global`, `Unique`, `Liberal`, `Future`, `Sinh viên sáng lập`. (Trên phiếu có `LIBERAL` -> `Liberal`, `UNIQUE` -> `Unique`, `GLOBAL` -> `Global`). |

## Danh Sách 10 Ngành Hợp Lệ Tuyệt Đối (Q12–Q14)
1. `Công nghệ thông tin`
2. `Khoa học máy tính`
3. `An ninh mạng`
4. `Truyền thông đa phương tiện`
5. `Thiết kế đồ họa`
6. `Quản lý thể dục thể thao`
7. `Marketing`
8. `Quản trị kinh doanh`
9. `Kinh doanh quốc tế`
10. `Logistics và Quản lý chuỗi cung ứng`
