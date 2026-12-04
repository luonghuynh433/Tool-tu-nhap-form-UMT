# Rule 01: Phạm Vi Dự Án & Hàng Rào Bảo Vệ (Guardrails)

## Mục Tiêu Phạm Vi
Tool này phục vụ công tác **nhập liệu tuyển sinh** từ ảnh chụp phiếu đăng ký viết tay của học sinh (hiện tại là mẫu *Phiếu đăng ký dự tuyển học bổng năm 2027 - UMT*) lên hệ thống Microsoft Form đích (`FORM NHẬP LIỆU TRƯỜNG NGUỒN NĂM 2027`).

## Ranh Giới Phạm Vi (In-Scope vs Out-of-Scope)
- **Trong phạm vi (In-Scope):**
  - Tiếp nhận ảnh chụp phiếu đăng ký (đơn lẻ hoặc hàng loạt), hỗ trợ xoay/zoom ảnh để kiểm tra nét chữ.
  - Trích xuất dữ liệu có cấu trúc bằng Gemini Vision API (`google-genai`) hoặc nhập/dán JSON từ trợ lý AI.
  - Chuẩn hóa và kiểm tra hợp lệ dữ liệu theo đúng 15 câu hỏi của Microsoft Form.
  - Bắt buộc qua bước **Human Review & Confirmation** (hiển thị song song ảnh gốc và bảng dữ liệu đã điền) trước khi tự động điền lên Microsoft Form bằng Playwright.
  - Ghi log cục bộ để đối chiếu, xuất CSV/Excel và cảnh báo trùng lặp (SĐT / CCCD).
- **Ngoài phạm vi (Out-of-Scope):**
  - Tự động gửi ngầm (background auto-submit) không có bước kiểm tra của con người.
  - Tự động tạo tài khoản, vượt CAPTCHA, hay can thiệp vào hệ thống quản trị nội bộ của nhà trường ngoài giao diện công khai của Microsoft Form.
  - Đồng bộ dữ liệu thí sinh lên máy chủ bên thứ ba không được cấu hình rõ ràng.

## Luật Chặn Tuyệt Đối (Hard Stops)
1. **Không gửi khi chưa duyệt:** Hàm tự động điền form (`submit_form`) chỉ được phép bấm nút `Submit` khi nhận cờ xác nhận tường minh (`confirmed_by_human=True` / `--approved`) và toàn bộ 7 trường bắt buộc đều hợp lệ.
2. **Không tự chế trường còn thiếu:** Nếu ảnh không có `Ngày nhập liệu`, `Tên CTV nhập liệu`, hoặc `Tỉnh/TP trường THPT`, hệ thống phải lấy từ cấu hình người dùng đã nhập hoặc yêu cầu người dùng điền/xác nhận — không tự ý bịa ngày khác hay tên người khác.
3. **Cảnh báo trùng lặp:** Trước khi cho phép xác nhận gửi, kiểm tra SĐT và CCCD (nếu có) trong `data/submissions.jsonl` để cảnh báo nếu thí sinh đã được nhập trước đó.
