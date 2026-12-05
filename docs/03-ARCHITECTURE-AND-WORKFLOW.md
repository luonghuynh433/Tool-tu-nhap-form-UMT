# 03. Kiến Trúc Hệ Thống & Luồng Xử Lý (Architecture & Workflow)

## 1. Tổng Quan Luồng Dữ Liệu (Human-in-the-Loop Pipeline)

```mermaid
flowchart TD
    A["Ảnh chụp phiếu viết tay (JPG/PNG/WebP)"] --> B["Tiền xử lý ảnh (Auto-EXIF orient, xoay 90° thủ công nếu cần)"]
    B --> C{"Nguồn trích xuất"}
    C -- "Gemini API (google-genai)" --> D["Gemini 4 Hydrogen Vision + JSON Schema (store=False)"]
    C -- "Antigravity Chat / Thủ công" --> E["JSON từ Skill hoặc Nhập tay trên UI"]
    D --> F["Normalization & Validation Engine"]
    E --> F
    F --> G["Gắn cờ trạng thái: Hợp lệ / Suy luận cần kiểm tra / Thiếu bắt buộc / Trùng lặp"]
    G --> H{"CỔNG KIỂM TRA BẮT BUỘC: Người dùng đối chiếu ảnh & bấm xác nhận"}
    H -- "Chỉnh sửa lại" --> F
    H -- "Điền thử (Preview)" --> I["Playwright mở trình duyệt điền 15 trường, KHÔNG bấm Submit"]
    H -- "Xác nhận & Gửi (Approved=True)" --> J["Playwright điền 15 trường -> Verify DOM -> Bấm Submit"]
    J --> K["Chụp ảnh minh chứng + Ghi Audit Log cục bộ (JSONL/CSV)"]
```

## 2. Cấu Trúc Thư Mục Dự Án

```text
d:\Nhap-Data\
├── AGENTS.md                       # Luật chung bắt buộc mọi AI phải đọc trước
├── GEMINI.md                       # Luật Antigravity & chuẩn SDK Gemini API
├── README.md                       # Hướng dẫn cài đặt và sử dụng cho người dùng cuối
├── .agents/
│   ├── rules/                      # Các file rule chia nhỏ theo miền kiến thức
│   │   ├── 01-project-scope-and-guardrails.md
│   │   ├── 02-form-schema-and-normalization.md
│   │   └── 03-development-and-upgrade-rules.md
│   └── skills/
│       └── umt-form-entry/
│           └── SKILL.md            # Skill giúp dùng trực tiếp trong Antigravity Chat
├── docs/                           # Tài liệu thiết kế nền tảng (.md)
│   ├── 01-PRODUCT-SCOPE.md
│   ├── 02-FORM-SCHEMA-AND-MAPPING.md
│   ├── 03-ARCHITECTURE-AND-WORKFLOW.md
│   └── 04-SECURITY-AND-COMPLIANCE.md
├── src/
│   ├── cloudflare/
│   │   └── worker.js               # Cloudflare Worker stateless (/api/meta, /api/ocr, /api/normalize-json)
│   └── umt_tool/
│       ├── __init__.py
│       ├── config.py               # Cấu hình phiên (CTV mặc định, ngày, tỉnh mặc định, .env)
│       ├── schema.py               # Pydantic models, enums 10 ngành / 8 tỉnh / 5 học bổng
│       ├── normalizer.py           # Chuẩn hóa tên, ngày sinh, SĐT, CCCD, tên trường THPT
│       ├── validator.py            # Kiểm tra bắt buộc, cảnh báo suy luận, kiểm tra trùng lặp
│       ├── ocr_gemini.py           # Gọi Gemini Interactions API (google-genai) có schema
│       ├── form_filler.py          # Playwright tự động điền Microsoft Form (preview & submit)
│       ├── storage.py              # Lưu hồ sơ chờ duyệt, lịch sử đã gửi JSONL, xuất CSV
│       ├── cli.py                  # CLI dùng cho terminal hoặc Antigravity Skill
│       └── web/
│           ├── __init__.py
│           ├── __main__.py         # Launcher mở trình duyệt khi cổng 8765 sẵn sàng
│           ├── app.py              # FastAPI backend + cầu nối cục bộ cho Cloudflare Web
│           └── preview_page.py     # Render trang xem trước Microsoft Form có thể sửa (khóa Submit)
├── public/                         # Tài nguyên tĩnh dùng chung cho FastAPI & Cloudflare Workers
│   ├── index.html
│   └── static/
│       ├── app.js
│       ├── cloud_helpers.js
│       └── styles.css
├── wrangler.jsonc                  # Cấu hình triển khai Cloudflare Workers + Static Assets
├── tests/                          # Unit tests & kiểm thử an toàn (không gửi form thật)
├── data/                           # (Gitignored) ảnh đã upload, hàng đợi, lịch sử & screenshots
├── requirements.txt
├── .env.example
└── start_app.bat                   # Script 1-click khởi động Web UI trên Windows
```

## 3. Thiết Kế Cổng Kiểm Tra Con Người (Mandatory Approval Gate)

Để đảm bảo nguyên tắc *"trước khi tự động điền phải hỏi tôi trước để kiểm tra thông tin"*:
1. **Ở Web UI:**
   - Khi ảnh vừa OCR xong, hồ sơ nằm ở trạng thái `pending_review`.
   - Nút **"Xác nhận & Gửi Form"** bị khóa cho đến khi:
     - Toàn bộ 7 trường bắt buộc đều hợp lệ (không lỗi đỏ).
     - Người dùng đã tích chọn hộp xác nhận: *"Tôi đã đối chiếu ảnh gốc và xác nhận thông tin hoàn toàn chính xác"*.
   - Nếu phát hiện trùng SĐT hoặc CCCD trong lịch sử (`data/submissions.jsonl`), hiện banner cảnh báo đỏ yêu cầu xác nhận thêm.
   - Ngoài ra luôn có nút **"Điền thử trên trình duyệt (Không gửi)"** để mở cửa sổ trình duyệt thật, điền toàn bộ dữ liệu vào Microsoft Form và dừng lại cho người dùng tự kiểm tra trên giao diện Microsoft Form.
2. **Ở CLI (`src/umt_tool/cli.py`):**
   - Lệnh `fill` mặc định chạy chế độ `--preview-only` (điền nhưng không bấm Submit).
   - Muốn gửi thật bắt buộc phải truyền cờ `--approved` và dữ liệu phải vượt qua `validate_record()` không có lỗi đỏ.
3. **Ở Antigravity Chat Skill (`.agents/skills/umt-form-entry/SKILL.md`):**
   - Agent bắt buộc xuất bảng 15 trường + danh sách điểm cần lưu ý/thiếu và **dừng chờ người dùng phản hồi xác nhận** trước khi chạy lệnh điền/gửi.

## 4. Hướng Nâng Cấp Về Sau
- **Hỗ trợ nhiều mẫu phiếu giấy:** Tách phần mô tả mẫu phiếu thành cấu hình template (`TemplateDefinition`) để dễ thêm mẫu phiếu tuyển sinh thông thường / phiếu tư vấn sự kiện khác mà không đổi logic UI hay Playwright.
- **Nhận diện tự động hướng xoay ảnh:** Tiền xử lý ảnh hoặc dùng model vision kiểm tra góc xoay `0/90/180/270` trước khi hiển thị cho người dùng.
- **Xuất báo cáo cuối buổi:** Xuất file CSV/Excel tổng hợp theo ngày nhập liệu và tên CTV để nộp báo cáo cho Phòng Tuyển sinh.
