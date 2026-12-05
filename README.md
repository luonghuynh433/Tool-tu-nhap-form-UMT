# UMT Admission Auto-Entry Tool (`Nhap-Data`)

Công cụ hỗ trợ CTV / chuyên viên tư vấn tuyển sinh **chụp ảnh phiếu đăng ký viết tay của thí sinh -> AI đọc & chuẩn hóa dữ liệu -> Hiển thị cho bạn kiểm tra và xác nhận -> Tự động điền lên Microsoft Form** (`FORM NHẬP LIỆU TRƯỜNG NGUỒN NĂM 2027`).

> **Nguyên tắc cốt lõi:** Tool **KHÔNG BAO GIỜ** tự động bấm gửi (Submit) khi bạn chưa kiểm tra và xác nhận thông tin.

---

## 1. Tài Liệu Luật & Phạm Vi Dành Cho AI (Đọc Trước Khi Phát Triển / Nâng Cấp)

Trước khi chỉnh sửa hoặc nâng cấp tool, mọi AI cần đọc:
- [AGENTS.md](AGENTS.md) & [GEMINI.md](GEMINI.md)
- [.agents/rules/](.agents/rules/01-project-scope-and-guardrails.md)
- [docs/01-PRODUCT-SCOPE.md](docs/01-PRODUCT-SCOPE.md)
- [docs/02-FORM-SCHEMA-AND-MAPPING.md](docs/02-FORM-SCHEMA-AND-MAPPING.md)
- [docs/03-ARCHITECTURE-AND-WORKFLOW.md](docs/03-ARCHITECTURE-AND-WORKFLOW.md)
- [docs/04-SECURITY-AND-COMPLIANCE.md](docs/04-SECURITY-AND-COMPLIANCE.md)

---

## 2. Hai Cách Sử Dụng Công Cụ

### Cách A: Chạy Web App Giao Diện Trực Quan (Khuyên Dùng Hàng Ngày)
Giao diện Web chạy cục bộ trên máy tính (`http://127.0.0.1:8765`), cho phép:
- Tải lên 1 hoặc nhiều ảnh chụp phiếu viết tay cùng lúc.
- Xem **ảnh gốc (xoay trái/phải, phóng to)** ngay bên cạnh **15 trường dữ liệu**.
- Cài đặt sẵn **Tên CTV nhập liệu**, **Ngày nhập liệu**, **Tỉnh/TP mặc định** cho cả đợt nhập để không phải gõ lại nhiều lần.
- Tự động đọc ảnh bằng Gemini Vision (`GEMINI_API_KEY`) **hoặc** dán JSON / nhập nhanh nếu không dùng API key.
- Cảnh báo màu đỏ/vàng cho trường thiếu, trường AI suy luận (`THPT ...`, `Tỉnh/TP`), số điện thoại khác 10 số, CCCD khác 12 số, hoặc thí sinh bị trùng.
- Bấm **"Điền thử (Không gửi)"** để xem trình duyệt điền sẵn trên Microsoft Form, hoặc tích xác nhận rồi bấm **"Xác nhận & Gửi Form"**.

### Cách B: Dùng Trực Tiếp Trong Antigravity Chat (Không Cần API Key Riêng)
Chỉ cần gửi ảnh phiếu chụp vào khung chat Antigravity kèm câu lệnh kiểu *"Đọc phiếu này để nhập liệu"* (Skill `.agents/skills/umt-form-entry/SKILL.md`):
1. AI đọc ảnh, chuẩn hóa 15 trường và hỏi bạn kiểm tra lại các thông tin còn thiếu/nghi ngờ.
2. Sau khi bạn xác nhận, AI gọi script Playwright điền thử hoặc gửi form cho bạn.

---

## 3. Hướng Dẫn Cài Đặt & Chạy Nhanh (Windows)

### Bước 1: Tạo môi trường ảo và cài thư viện
Mở PowerShell tại `d:\Nhap-Data`:
```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python -m playwright install chromium
```
*(Nếu dùng Edge/Chrome đã có sẵn trên Windows, tool cũng có thể tự fallback dùng Edge/Chrome nếu chưa tải Chromium).*

### Bước 2: Cấu hình `.env` (tùy chọn cho OCR tự động)
```powershell
Copy-Item .env.example .env
```
Mở `.env` và điền `GEMINI_API_KEY=...` (nếu muốn tool tự đọc ảnh bằng nút **AI Đọc Ảnh**; bạn cũng có thể nhập trực tiếp API key ngay trong mục Cài đặt của Web UI).

### Bước 3: Khởi động Tool
Chạy file `start_app.bat` (nhấp đúp) hoặc chạy lệnh:
```powershell
.\.venv\Scripts\python.exe -m uvicorn src.umt_tool.web.app:app --host 127.0.0.1 --port 8765
```
Sau đó mở trình duyệt tại `http://127.0.0.1:8765`.

### Triển khai lên Cloudflare Workers (Tùy chọn dùng online)
Repo đã có sẵn [wrangler.jsonc](wrangler.jsonc), thư mục tĩnh [public/](public/index.html) và [src/cloudflare/worker.js](src/cloudflare/worker.js):
- Khi chạy trên Cloudflare (`npx wrangler deploy`), mọi ảnh chụp, hàng đợi và lịch sử thí sinh lưu cục bộ ngay trên trình duyệt của người dùng (không lưu PII lên máy chủ Cloudflare); gọi OCR qua Worker dùng `store=false` (cài Secret `GEMINI_API_KEY` trên Cloudflare hoặc nhập key trực tiếp trong Cài đặt).
- Để bấm **Xác nhận & Gửi Form** tự động qua Playwright Edge/Chrome từ trang web Cloudflare, hãy bật song song `start_app.bat` trên máy Windows để làm cầu nối cục bộ (`127.0.0.1:8765`).
