# AGENTS.md — Luật Bắt Buộc Cho AI Khi Phát Triển & Nâng Cấp Tool

> **Mục đích:** Mọi AI coding agent hoặc trợ lý AI làm việc trong workspace `d:\Nhap-Data` **BẮT BUỘC** đọc và tuân thủ bộ luật này cùng các tài liệu trong `docs/` trước khi viết code, sửa schema, hay thêm tính năng mới.

## 1. Tài Liệu Bắt Buộc Đọc Trước Khi Phát Triển / Nâng Cấp

1. [docs/01-PRODUCT-SCOPE.md](docs/01-PRODUCT-SCOPE.md) — Phạm vi bài toán, mục tiêu, ranh giới không được vượt quá (non-goals).
2. [docs/02-FORM-SCHEMA-AND-MAPPING.md](docs/02-FORM-SCHEMA-AND-MAPPING.md) — Đặc tả 15 trường của Microsoft Form đích, ánh xạ từ phiếu giấy UMT và quy tắc chuẩn hóa dữ liệu.
3. [docs/03-ARCHITECTURE-AND-WORKFLOW.md](docs/03-ARCHITECTURE-AND-WORKFLOW.md) — Kiến trúc hệ thống, luồng Human-in-the-Loop, cấu trúc module và hướng nâng cấp.
4. [docs/04-SECURITY-AND-COMPLIANCE.md](docs/04-SECURITY-AND-COMPLIANCE.md) — Quy tắc bảo mật dữ liệu cá nhân (PII) của thí sinh và nhật ký kiểm tra.
5. Chi tiết bổ sung trong `.agents/rules/`:
   - `.agents/rules/01-project-scope-and-guardrails.md`
   - `.agents/rules/02-form-schema-and-normalization.md`
   - `.agents/rules/03-development-and-upgrade-rules.md`

## 2. Năm Nguyên Tắc Bất Biến (Không Bao Giờ Vi Phạm)

1. **Bắt buộc hỏi & chờ người dùng kiểm tra trước khi điền/gửi (Human-in-the-Loop Gate):**
   - KHÔNG BAO GIỜ tự động bấm `Submit` trên Microsoft Form khi chưa có xác nhận tường minh từ người dùng (`approved_by_user == True` trong app, hoặc người dùng xác nhận rõ ràng trong chat).
   - Mọi luồng xử lý hàng loạt (batch) cũng phải cho phép người dùng đối chiếu ảnh gốc từng phiếu và xác nhận trước khi gửi.
2. **Không bịa dữ liệu (Zero Fabrication):**
   - Nếu chữ viết tay mờ, bị che, gạch xóa hoặc thiếu thông tin (ví dụ: không ghi CCCD, Email, Ngày sinh, Tỉnh/TP, hoặc không tích ngành/học bổng), để trống hoặc đánh dấu trạng thái cần xác nhận (`needs_review`), tuyệt đối không tự đoán bừa.
   - Các trường không có trên phiếu giấy (`1. NGÀY NHẬP LIỆU`, `2. TÊN CTV NHẬP LIỆU`, `10. TỈNH/THÀNH PHỐ TRƯỜNG THPT`) phải lấy từ cấu hình phiên làm việc hoặc suy luận có gắn cờ cảnh báo vàng để người dùng kiểm tra lại.
3. **Chuẩn hóa đúng ngữ cảnh Microsoft Form UMT 2027:**
   - Tên thí sinh viết **Title Case có dấu, không viết IN HOA toàn bộ** (`Phạm Văn Anh`).
   - Tên trường THPT chuẩn hóa tiền tố (`THPT ...`, `THCS-THPT ...`, `TT GDTX & GDNN ...`) khi hợp lệ và luôn gắn cờ để người dùng xác nhận nếu tiền tố được AI thêm vào.
   - Số điện thoại phải đủ 10 số; CCCD (nếu có) phải đủ 12 số; ngày tháng định dạng `dd/mm/yyyy`.
4. **Bảo mật dữ liệu thí sinh (PII Protection):**
   - Khi gọi Gemini API từ tool, luôn đặt `store=False` để không lưu trữ thông tin cá nhân thí sinh (CCCD, SĐT, ngày sinh) trên server lưu hội thoại.
   - Không commit `.env`, API key, ảnh phiếu chụp (`uploads/`, `data/`) hoặc log thí sinh lên Git.
5. **Kiểm chứng an toàn (Safe Verification Only):**
   - Khi phát triển hoặc nâng cấp, chỉ được chạy unit test và Playwright **chế độ điền thử không bấm Submit (`preview` / `dry_run`)**. Không bao giờ gửi dữ liệu test lên Microsoft Form thật của trường.
