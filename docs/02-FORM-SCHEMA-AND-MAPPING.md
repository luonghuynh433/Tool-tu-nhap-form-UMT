# 02. Đặc Tả Schema Microsoft Form & Ánh Xạ Phiếu Giấy

## 1. Thông Tin Microsoft Form Đích
- **URL:** `https://forms.cloud.microsoft/pages/responsepage.aspx?id=V44qZCYzFU-Q7LD4cLpTLBaIHPqpx3ROsI7lDq5vxCxUQUNVWDIyQ1BJMjcyUFhINFM5WDFSMzNTMi4u&route=shorturl`
- **Tiêu đề trên form:** `FORM NHẬP LIỆU TRƯỜNG NGUỒN NĂM 2027`
- **Quyền truy cập:** Công khai (không yêu cầu đăng nhập tài khoản Microsoft).
- **Cấu trúc trang:** 1 trang duy nhất gồm **15 câu hỏi** và 1 nút gửi (`button[data-automation-id="submitButton"]`).

## 2. Chi Tiết 15 Trường Trên Microsoft Form

| # | Key nội bộ | Tiêu đề câu hỏi trên MS Form | Bắt buộc | Kiểu nhập | DOM / Selector gợi ý |
|---|---|---|---|---|---|
| 1 | `entry_date` | `1. NGÀY NHẬP LIỆU` | Có (`*`) | Short text | `[data-automation-id="questionItem"]` khớp tiêu đề -> `[data-automation-id="textInput"]` |
| 2 | `ctv_name` | `2.TÊN CTV NHẬP LIỆU` | Có (`*`) | Short text | `[data-automation-id="questionItem"]` khớp tiêu đề -> `[data-automation-id="textInput"]` |
| 3 | `student_name` | `3.HỌ TÊN THÍ SINH` | Có (`*`) | Short text | `[data-automation-id="questionItem"]` khớp tiêu đề -> `[data-automation-id="textInput"]` |
| 4 | `dob` | `4.NGÀY SINH` | Không | Short text | `[data-automation-id="questionItem"]` khớp tiêu đề -> `[data-automation-id="textInput"]` |
| 5 | `cccd` | `5.SỐ CĂN CƯỚC CÔNG DÂN` | Không | Short text | `[data-automation-id="questionItem"]` khớp tiêu đề -> `[data-automation-id="textInput"]` |
| 6 | `gender` | `6.GIỚI TÍNH` | Không | Radio | `input[type="radio"][name="r87e3ae6ad33e4ad5ba4fce73a186082e"]` hoặc theo label |
| 7 | `phone` | `7.SỐ ĐIỆN THOẠI` | Có (`*`) | Short text | `[data-automation-id="questionItem"]` khớp tiêu đề -> `[data-automation-id="textInput"]` |
| 8 | `email` | `8.EMAIL` | Không | Short text | `[data-automation-id="questionItem"]` khớp tiêu đề -> `[data-automation-id="textInput"]` |
| 9 | `high_school` | `9.TÊN TRƯỜNG THPT` | Có (`*`) | Short text | `[data-automation-id="questionItem"]` khớp tiêu đề -> `[data-automation-id="textInput"]` |
| 10 | `province` | `10.TỈNH/THÀNH PHỐ TRƯỜNG THPT` | Có (`*`) | Radio | `input[type="radio"][name="r9daf0dacce844fe683844685068aa075"]` hoặc theo label |
| 11 | `class_name` | `11.LỚP` | Không | Short text | `[data-automation-id="questionItem"]` khớp tiêu đề -> `[data-automation-id="textInput"]` |
| 12 | `major_1` | `12.NGÀNH DỰ TUYỂN THỨ NHẤT` | Có (`*`) | Radio | `input[type="radio"][name="r2453c2b914d44783965a7b84a11705a7"]` hoặc theo label |
| 13 | `major_2` | `13.NGÀNH DỰ TUYỂN THỨ HAI` | Không | Radio | `input[type="radio"][name="r0a4151881acc4acbb6da4b4eb7f0be25"]` hoặc theo label |
| 14 | `major_3` | `14.NGÀNH DỰ TUYỂN THỨ BA` | Không | Radio | `input[type="radio"][name="r5ba6ccd515844ae4a03169b6c7d19bd1"]` hoặc theo label |
| 15 | `scholarship` | `15.LOẠI HỌC BỔNG DỰ TUYỂN` | Không | Radio | `input[type="radio"][name="r4769510d149744f4b600bf6ae6742da0"]` hoặc theo label |

> **Lưu ý về selector Playwright:** Ưu tiên tìm `[data-automation-id="questionItem"]` theo tiêu đề câu hỏi (đã chuẩn hóa bỏ khoảng trắng thừa sau số thứ tự như `2.TÊN...` vs `2. TÊN...`), sau đó mới fallback sang `name="r..."` để chống gãy nếu form chỉ chỉnh nhẹ thứ tự hoặc khoảng trắng.

## 3. Danh Mục Giá Trị Hợp Lệ Của Các Trường Radio

### Q6. Giới tính
- `Nam`
- `Nữ`

### Q10. Tỉnh/Thành phố trường THPT
- `TP. HCM`
- `Đắk Lắk`
- `Đồng Nai`
- `Khánh Hòa`
- `Long An`
- `Phú Yên`
- `Tây Ninh`
- `Khác`

### Q12, Q13, Q14. Ngành dự tuyển (10 ngành)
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

### Q15. Loại học bổng dự tuyển (5 loại)
1. `Global`
2. `Unique`
3. `Liberal`
4. `Future`
5. `Sinh viên sáng lập`

## 4. Ánh Xạ Từ Phiếu Giấy UMT Sang Microsoft Form

Mẫu phiếu giấy hiện tại: **`PHIẾU ĐĂNG KÝ DỰ TUYỂN HỌC BỔNG NĂM 2027` (UMT)**

| Mục trên phiếu giấy | Ánh xạ sang MS Form | Ghi chú / Xử lý đặc biệt |
|---|---|---|
| *(Không có trên phiếu)* | `1. NGÀY NHẬP LIỆU` | Lấy theo ngày hiện tại (`dd/mm/yyyy`) hoặc ngày batch do CTV chọn. |
| *(Không có trên phiếu)* | `2.TÊN CTV NHẬP LIỆU` | Lấy theo tên CTV cấu hình sẵn trong tool; bắt buộc điền trước khi gửi. |
| `Họ và tên` | `3.HỌ TÊN THÍ SINH` | Chuẩn hóa Title Case có dấu, không viết IN HOA toàn bộ. |
| `Ngày sinh` | `4.NGÀY SINH` | Chuẩn hóa `dd/mm/yyyy` (vd `9/10/2009` -> `09/10/2009`). |
| `CCCD` | `5.SỐ CĂN CƯỚC CÔNG DÂN` | Nếu để trống -> `""`; nếu có phải đủ 12 số. |
| `Giới tính: Nam [ ] Nữ [ ]` | `6.GIỚI TÍNH` | Đọc ô có dấu tick (`✓`, `x`, tô đậm, khoanh tròn). |
| `Số điện thoại` | `7.SỐ ĐIỆN THOẠI` | Loại bỏ ký tự phân cách; cảnh báo nếu không đủ 10 số hoặc không bắt đầu bằng `0`. |
| `Email` | `8.EMAIL` | Nếu để trống -> `""`; kiểm tra hợp lệ cơ bản nếu có. |
| `Trường THPT` | `9.TÊN TRƯỜNG THPT` | Trên phiếu hay viết tắt phần đầu (vd chỉ ghi `Võ Văn Kiệt`). Chuẩn hóa thành `THPT Võ Văn Kiệt` (trừ khi đã có `THPT`, `THCS-THPT`, `TH-THCS-THPT`, `TT GDTX...`) và **gắn cờ vàng để CTV xác nhận**. |
| *(Không có trên phiếu)* | `10.TỈNH/THÀNH PHỐ TRƯỜNG THPT` | Bắt buộc trên MS Form! Lấy từ cấu hình tỉnh mặc định của đợt đi trường hoặc gợi ý theo tên trường, luôn **gắn cờ vàng yêu cầu CTV xác nhận**. |
| `Lớp` | `11.LỚP` | Chuẩn hóa viết hoa chữ cái, bỏ khoảng trắng thừa (vd `12 a8` -> `12A8`). |
| `NGÀNH ĐÀO TẠO NĂM 2027` (10 ô checkbox) | `12`, `13`, `14` | Nếu thí sinh đánh số `1, 2, 3`, xếp đúng thứ tự số. Nếu thí sinh chỉ tick dấu `✓`: lấy tối đa 3 ngành theo thứ tự đọc trên phiếu vào Ngành 1, Ngành 2, Ngành 3. Nếu chọn >= 2 ngành hoặc > 3 ngành, gắn cờ để CTV kiểm tra lại thứ tự ưu tiên. |
| `HỌC BỔNG` (`LIBERAL`, `UNIQUE`, `GLOBAL`) | `15.LOẠI HỌC BỔNG DỰ TUYỂN` | Ánh xạ chữ hoa sang đúng lựa chọn MS Form (`LIBERAL` -> `Liberal`, `UNIQUE` -> `Unique`, `GLOBAL` -> `Global`). |

## 5. Ví Dụ Tham Chiếu (Dữ Liệu Giả Định)
Với ảnh phiếu mẫu giả định (`Phạm Văn Anh`), kết quả trích xuất & chuẩn hóa mong đợi trước khi hỏi người dùng:
- `1. NGÀY NHẬP LIỆU`: *(Thiếu trên phiếu -> mặc định ngày hôm nay hoặc chờ CTV xác nhận)*
- `2.TÊN CTV NHẬP LIỆU`: *(Thiếu trên phiếu -> lấy từ cấu hình CTV hoặc hỏi người dùng)*
- `3.HỌ TÊN THÍ SINH`: `Phạm Văn Anh`
- `4.NGÀY SINH`: `19/10/2009`
- `5.SỐ CĂN CƯỚC CÔNG DÂN`: `""` *(trống)*
- `6.GIỚI TÍNH`: `Nam`
- `7.SỐ ĐIỆN THOẠI`: `0900000123`
- `8.EMAIL`: `""` *(trống)*
- `9.TÊN TRƯỜNG THPT`: `THPT Võ Văn Kiệt` *(nếu phiếu chỉ ghi `Võ Văn Kiệt` -> gợi ý thêm `THPT `, gắn cờ cần xác nhận)*
- `10.TỈNH/THÀNH PHỐ TRƯỜNG THPT`: *(Thiếu trên phiếu -> gợi ý tỉnh tương ứng hoặc lấy theo đợt, gắn cờ bắt buộc xác nhận)*
- `11.LỚP`: `12A2`
- `12.NGÀNH DỰ TUYỂN THỨ NHẤT`: `An ninh mạng`
- `13.NGÀNH DỰ TUYỂN THỨ HAI`: `""`
- `14.NGÀNH DỰ TUYỂN THỨ BA`: `""`
- `15.LOẠI HỌC BỔNG DỰ TUYỂN`: `Liberal`
