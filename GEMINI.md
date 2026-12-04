# GEMINI.md — Quy Tắc Antigravity & Gemini SDK Cho Workspace `Nhap-Data`

Tệp này bổ sung quy tắc chuyên biệt cho Antigravity và các script sử dụng Gemini API trong workspace này. Luôn đọc cùng với `AGENTS.md` và `.agents/rules/*.md`.

## 1. Quy Tắc Khi Người Dùng Gửi Ảnh Phiếu Trực Tiếp Trong Chat Antigravity

- Nếu người dùng gửi ảnh chụp phiếu viết tay (hoặc yêu cầu nhập liệu từ ảnh) trong chat:
  1. Kích hoạt và tuân thủ quy trình trong `.agents/skills/umt-form-entry/SKILL.md`.
  2. Trích xuất toàn bộ thông tin trên ảnh theo đúng 15 trường trong `docs/02-FORM-SCHEMA-AND-MAPPING.md`.
  3. **BẮT BUỘC** trình bày bảng kiểm tra rõ ràng cho người dùng đối chiếu trước, nêu bật các trường còn thiếu (`NGÀY NHẬP LIỆU`, `TÊN CTV NHẬP LIỆU`, `TỈNH/THÀNH PHỐ TRƯỜNG THPT`), trường đã chuẩn hóa (`THPT ...`), hoặc nét chữ nghi ngờ.
  4. **DỪNG LẠI VÀ HỎI XÁC NHẬN** trước khi mở form điền hoặc gửi. Chỉ điền thử (`preview`) hoặc gửi thật (`submit`) khi người dùng trả lời đồng ý và cung cấp đủ các trường bắt buộc còn thiếu.

## 2. Chuẩn Kỹ Thuật Gemini API Cho Code Trong Tool

- **SDK bắt buộc:** Dùng `google-genai` (>= 3.2.0) cho Python hoặc `@google/genai` (>= 3.2.0) cho JS/TS. **Cấm** dùng SDK cũ `google-generativeai` hoặc `@google/generative-ai`.
- **API & Model:** Dùng Interactions API (`client.interactions.create(...)`) với model mặc định `gemini-4-hydrogen` (tự dự phòng sang `gemini-3.5-flash-lite` / `gemini-3.1-flash-lite` khi quá tải hoặc giới hạn Free Tier). **Cấm** dùng các model cũ/deprecated như `gemini-2.5-*`, `gemini-2.0-*`, `gemini-1.5-*`.
- **Structured Output + Image:** Truyền ảnh qua inline base64 (với `mime_type` chính xác) kèm `response_format={"type": "text", "mime_type": "application/json", "schema": ...}` từ Pydantic model.
- **Quyền riêng tư:** Luôn truyền `store=False` khi gọi `client.interactions.create(...)` để dữ liệu thí sinh không bị lưu lại trên server Interactions.
