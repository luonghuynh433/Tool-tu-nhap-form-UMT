# Rule 03: Quy Tắc Phát Triển & Nâng Cấp Tool Cho AI

Khi phát triển tính năng mới hoặc nâng cấp tool trong workspace này, AI phải tuân thủ các quy tắc kỹ thuật sau:

1. **Schema là nguồn chân lý duy nhất (Single Source of Truth):**
   - Mọi danh sách lựa chọn (10 ngành, 8 tỉnh/thành, 5 học bổng), mapping câu hỏi 1–15, và quy tắc bắt buộc phải nằm tập trung tại module schema (`src/umt_tool/schema.py` và cấu hình mẫu phiếu nếu mở rộng).
   - Không hardcode rải rác danh sách ngành hoặc câu hỏi ở nhiều file UI/OCR/Playwright.
2. **Tách biệt 4 lớp rõ ràng:**
   - `schema & normalization` (mô hình dữ liệu, chuẩn hóa tiếng Việt, kiểm tra hợp lệ)
   - `extractor` (Gemini Vision API `google-genai` hoặc JSON import / manual fallback)
   - `automation` (Playwright điền Microsoft Form: tách hẳn chế độ `preview` không bấm Submit và `submit` chỉ chạy khi `approved=True`)
   - `ui / storage` (FastAPI web review UI + log lịch sử cục bộ JSONL/CSV)
3. **Mở rộng mẫu phiếu mới (Template Extensibility):**
   - Nếu nhà trường đổi mẫu phiếu giấy (ví dụ thêm mục ghi chú, đổi danh sách ngành/học bổng, hoặc đổi URL Microsoft Form mới), cập nhật tài liệu `docs/02-FORM-SCHEMA-AND-MAPPING.md` trước, sau đó cập nhật `schema.py` / `templates/` và kiểm tra lại selector Playwright thực tế ở chế độ `preview` (không Submit).
4. **An toàn Playwright:**
   - Định vị câu hỏi trên Microsoft Form theo `[data-automation-id="questionItem"]` kết hợp chuẩn hóa tiêu đề câu hỏi `[data-automation-id="questionTitle"]`, có fallback an toàn, và luôn verify giá trị đã điền (`input_value()` / `is_checked()`) trước khi cho phép hoàn tất.
   - Luôn tôn trọng timeout hợp lý, chụp ảnh minh chứng sau khi điền/gửi (lưu cục bộ trong `data/screenshots/`).
5. **Bắt buộc kiểm thử sau mỗi thay đổi:**
   - Chạy `pytest` cho toàn bộ test chuẩn hóa, validate, kiểm tra cổng chặn `approved=False` không thể gọi submit, và test API backend.
   - Chạy kiểm tra điền thử Playwright (`--preview-only`) trên form thật **mà không bấm Submit** nếu có thay đổi liên quan đến locator/automation.
