# 01. Phạm Vi Sản Phẩm & Yêu Cầu Nghiệp Vụ (Product Scope)

## 1. Bối Cảnh & Vấn Đề
Nhân sự tư vấn tuyển sinh / CTV sinh viên (UMT) thu thập thông tin học sinh THPT qua **phiếu giấy điền tay** (ví dụ: *Phiếu đăng ký dự tuyển học bổng năm 2027*) tại các sự kiện hướng nghiệp hoặc tại trường THPT, sau đó phải nhập thủ công từng phiếu lên Microsoft Form `FORM NHẬP LIỆU TRƯỜNG NGUỒN NĂM 2027`.

Nhập tay thủ công gặp các vấn đề:
- Tốn nhiều thời gian khi số lượng phiếu lớn (hàng chục đến hàng trăm tờ mỗi đợt).
- Dễ gõ nhầm họ tên có dấu, số điện thoại 10 số, ngày sinh `dd/mm/yyyy`, tên trường THPT (`THPT ...`) hoặc chọn nhầm ngành trên form.
- Khó theo dõi phiếu nào đã nhập rồi dẫn đến nhập trùng hoặc bỏ sót.

## 2. Mục Tiêu Tool
Xây dựng công cụ tự động hóa quy trình từ **Ảnh chụp phiếu viết tay -> Trích xuất & Chuẩn hóa -> Con người kiểm tra & xác nhận -> Tự động điền Microsoft Form**:
1. **Đầu vào cực đơn giản:** Chỉ cần chụp ảnh tờ phiếu bằng điện thoại/máy tính và đưa vào tool (1 ảnh hoặc nhiều ảnh một lúc).
2. **Trích xuất thông minh:** AI đọc chữ viết tay tiếng Việt + nhận diện dấu tick/chọn trên ô ngành học, giới tính, học bổng; tự động chuẩn hóa đúng cú pháp yêu cầu của Microsoft Form.
3. **Bắt buộc hỏi & kiểm tra trước khi điền (Human-in-the-Loop):**
   - Tool hiển thị **ảnh gốc (hỗ trợ xoay/phóng to)** cạnh **bảng 15 trường đã trích xuất**.
   - Làm nổi bật rõ các trường bị thiếu, trường không có trên phiếu giấy (`Ngày nhập liệu`, `Tên CTV nhập liệu`, `Tỉnh/Thành phố trường THPT`), hoặc các trường AI suy luận/nghi ngờ nét chữ.
   - Người dùng chỉnh sửa trực tiếp (nếu cần) và bấm xác nhận tường minh mới được điền/gửi form.
4. **Tự động điền Microsoft Form tin cậy:**
   - Hỗ trợ **Điền thử để kiểm tra (`Preview`)**: Mở trình duyệt điền sẵn toàn bộ 15 trường trên Microsoft Form thật nhưng **không bấm Submit**, giúp người dùng kiểm tra tận mắt lần cuối.
   - Hỗ trợ **Xác nhận & Gửi (`Submit`)**: Tự động điền và bấm Submit, kiểm tra trang xác nhận của Microsoft Forms và lưu lịch sử đối chiếu cục bộ.
5. **Hoạt động linh hoạt 2 chế độ:**
   - **Chế độ Web App cục bộ (Local UI):** Dùng giao diện web `localhost` chạy bằng Python + FastAPI + Playwright + Gemini API (`google-genai`).
   - **Chế độ Antigravity Chat Skill:** Người dùng gửi ảnh trực tiếp vào khung chat Antigravity (không cần cấu hình `GEMINI_API_KEY` riêng); AI trích xuất, hỏi kiểm tra trong chat, rồi gọi script Playwright điền form sau khi người dùng đồng ý.

## 3. Ranh Giới Ngoài Phạm Vi (Non-Goals)
- **Không** chạy tự động gửi hàng loạt hoàn toàn không có sự kiểm duyệt của con người (`zero-touch auto-submit`).
- **Không** tự động đoán/bịa thông tin còn thiếu như số CCCD, Email, ngày sinh nếu trên phiếu giấy để trống hoặc không đọc được.
- **Không** xây dựng backend đám mây bên ngoài lưu dữ liệu học sinh; toàn bộ ảnh tạm, lịch sử đối chiếu và file cấu hình nằm trên máy cá nhân của CTV.
- **Không** can thiệp vào hệ thống quản trị bên trong của Microsoft 365 ngoài luồng điền form công khai hợp lệ.

## 4. Tiêu Chí Thành Công
- Thời gian nhập 1 phiếu giảm đáng kể nhưng độ chính xác đạt mức kiểm soát 100% nhờ bước kiểm tra có chủ đích.
- 100% trường hợp thiếu trường bắt buộc (`Q1`, `Q2`, `Q3`, `Q7`, `Q9`, `Q10`, `Q12`) hoặc sai định dạng (SĐT != 10 số, CCCD != 12 số) đều bị cảnh báo trước khi gửi.
- Không bao giờ xảy ra lỗi bấm `Submit` nhầm khi người dùng chưa xác nhận.
