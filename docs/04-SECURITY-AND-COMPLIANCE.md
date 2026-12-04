# 04. Bảo Mật Dữ Liệu & Tuân Thủ (Security & Compliance)

## 1. Phân Loại Dữ Liệu Nhạy Cảm (PII)
Phiếu đăng ký chứa thông tin cá nhân trực tiếp của học sinh vị thành niên / sắp tốt nghiệp THPT:
- Họ và tên thí sinh (`Q3`)
- Ngày sinh (`Q4`)
- Số Căn cước công dân 12 số (`Q5`)
- Số điện thoại (`Q7`)
- Địa chỉ Email (`Q8`)
- Trường THPT & Lớp (`Q9`, `Q11`)

## 2. Quy Tắc Bảo Mật Bắt Buộc

1. **Lưu trữ hoàn toàn cục bộ (Local-First):**
   - Toàn bộ ảnh phiếu chụp (`data/uploads/`), hàng đợi chưa gửi (`data/queue.json`), ảnh chụp màn hình xác nhận (`data/screenshots/`) và lịch sử đã gửi (`data/submissions.jsonl`) chỉ lưu trên ổ đĩa cục bộ của người vận hành.
   - Tuyệt đối không gửi dữ liệu thí sinh tới dịch vụ log bên thứ ba.
2. **Tắt lưu trữ phía máy chủ Gemini (`store=False`):**
   - Khi sử dụng `google-genai` `client.interactions.create(...)`, bắt buộc truyền `store=False` để API không lưu lại ảnh phiếu hay thông tin CCCD/SĐT của thí sinh trên server Interactions.
3. **Bảo vệ khóa API & Dữ liệu khi dùng Git:**
   - File `.gitignore` bắt buộc chặn: `.env`, `data/`, `*.jpg`, `*.jpeg`, `*.png`, `*.jsonl`, `*.csv`, `.venv/`, `__pycache__/`.
   - Không bao giờ ghi `GEMINI_API_KEY` trực tiếp vào mã nguồn hoặc file `.md`.
4. **Kiểm soát chống gửi nhầm & chống spam form:**
   - Kiểm tra trùng lặp dựa trên Số điện thoại hoặc CCCD trước khi gửi.
   - Ghi lại timestamp, tên CTV, ảnh gốc (đường dẫn cục bộ), dữ liệu đã gửi và trạng thái xác nhận từ Microsoft Forms trong `data/submissions.jsonl` để dễ đối soát nếu Phòng Tuyển sinh cần kiểm tra.
5. **Quy tắc kiểm thử an toàn cho AI:**
   - Khi chạy test tự động hoặc Playwright kiểm tra giao diện form, chỉ dùng dữ liệu giả định ở chế độ `preview` (không bấm Submit) và tuyệt đối không gửi dữ liệu giả lên Microsoft Form thật của trường.
