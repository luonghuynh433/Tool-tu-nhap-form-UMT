"""Server-rendered 1:1 editable web preview of the UMT Microsoft Form (Submit strictly locked)."""

from __future__ import annotations

import html
import json

from ..schema import FORM_FIELDS, MS_FORM_TITLE, MS_FORM_URL, AdmissionRecord

_MS_FORM_SUBTITLE_HTML = (
    "<p>Chào Quý Anh, Chị và các bạn sinh viên UMT,</p>"
    "<p>Nhằm phục vụ tốt cho công tác tư vấn tuyển sinh năm 2027, Bộ phận Tuyển sinh "
    "lưu trữ thông tin thí sinh quan tâm đến ngành học của UMT, các chương trình học bổng, "
    "ưu đãi học phí trong quá trình tham gia tư vấn tuyển sinh, đồng hành cùng các sự kiện "
    "tại các Trường THPT. Phòng Tuyển sinh xin nhờ các Anh, Chị tư vấn và các bạn CTV sinh viên "
    "hỗ trợ nhập liệu và bảo mật thông tin của thí sinh.</p>"
    "<p>Cảm ơn Quý Anh, Chị, các bạn CTV sinh viên đã nhiệt tình hỗ trợ!</p>"
)

_EXACT_MS_NOTES: dict[str, str] = {
    "entry_date": "LƯU Ý: Ghi đúng cú pháp ngày/tháng/năm, ví dụ: 26/11/2026",
    "ctv_name": "LƯU Ý: Ghi rõ họ tên có dấu, ví dụ: Nguyễn Thị Trúc",
    "student_name": "LƯU Ý: Nhập tiếng Việt có dấu, không viết in, ví dụ: Phạm Văn Anh,.....",
    "dob": "LƯU Ý: Định dạng ngày sinh theo Ngày/Tháng/Năm, ví dụ: 19/10/2009",
    "cccd": "LƯU Ý: Nhập đúng cú pháp với 12 số, ví dụ: 040308002264",
    "phone": "LƯU Ý: Nhập đúng cú pháp đầy đủ 10 số",
    "email": "LƯU Ý: Nhập đúng cú pháp email thí sinh (tùy chọn)",
    "high_school": "LƯU Ý: Nhập đúng cú pháp ví dụ: THPT Võ Văn Kiệt/ THCS-THPT Hoa Sen/ TH-THCS-THPT Ngô Thời Nhiệm/ TT GDTX & GDNN TP. Thủ Đức..",
    "class_name": "LƯU Ý: Nhập đúng cú pháp, ví dụ: 12A2",
}


def render_filled_ms_form_html(
    record: AdmissionRecord,
    *,
    item_id: str = "",
    status_label: str = "Chế độ điền thử (Cho phép chỉnh sửa, KHÔNG cho Submit)",
) -> str:
    """Render an editable 1:1 web mirror of the Microsoft Form with Submit strictly disabled."""
    data = record.model_dump()
    question_blocks: list[str] = []

    for spec in FORM_FIELDS:
        val = str(data.get(spec.key, "")).strip()
        req_mark = '<span class="req">*</span>' if spec.required else ""
        note_text = _EXACT_MS_NOTES.get(spec.key, "")
        note_html = (
            f'<div class="q-note">{html.escape(note_text)}</div>' if note_text else ""
        )

        if spec.field_type == "text":
            filled_cls = " is-filled" if val else " is-empty"
            input_html = (
                f'<input class="ms-text-input{filled_cls}" type="text" '
                f'data-field-key="{html.escape(spec.key)}" '
                f'value="{html.escape(val)}" placeholder="Enter your answer" />'
            )
        else:
            choices_html: list[str] = []
            for opt in spec.options:
                checked = val == opt
                checked_attr = " checked" if checked else ""
                selected_cls = " is-selected" if checked else ""
                choices_html.append(
                    f'<label class="ms-choice{selected_cls}">'
                    f'<input type="radio" name="q_{spec.number}" '
                    f'data-field-key="{html.escape(spec.key)}" '
                    f'value="{html.escape(opt)}"{checked_attr} />'
                    f'<span class="ms-radio-dot"></span>'
                    f'<span>{html.escape(opt)}</span>'
                    f"</label>"
                )
            clear_btn = ""
            if not spec.required:
                clear_btn = (
                    f'<button type="button" class="ms-clear-radio" '
                    f'data-clear-key="{html.escape(spec.key)}">Bỏ chọn</button>'
                )
            input_html = (
                f'<div class="ms-radio-group" data-radio-group="{html.escape(spec.key)}">'
                f'{"".join(choices_html)}{clear_btn}</div>'
            )

        missing_req_cls = " missing-required" if (spec.required and not val) else ""
        question_blocks.append(
            f'<div class="q-item{missing_req_cls}" id="q{spec.number}" '
            f'data-question-key="{html.escape(spec.key)}" '
            f'data-required="{"true" if spec.required else "false"}">'
            f'<div class="q-title">{html.escape(spec.ms_title)} {req_mark}</div>'
            f"{note_html}"
            f"{input_html}"
            f"</div>"
        )

    item_id_js = json.dumps(item_id)
    return f"""<!DOCTYPE html>
<html lang="vi">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>{html.escape(MS_FORM_TITLE)} — Điền thử &amp; Chỉnh sửa</title>
  <style>
    * {{ box-sizing: border-box; }}
    body {{
      margin: 0;
      padding: 0 10px 28px;
      font-family: "Segoe UI", system-ui, -apple-system, sans-serif;
      background: linear-gradient(135deg, #dff1f6 0%, #ebf7f2 50%, #cde7f0 100%);
      color: #242424;
      min-height: 100vh;
    }}
    .preview-ribbon {{
      position: sticky;
      top: 0;
      z-index: 20;
      background: #03787c;
      color: #fff;
      padding: 7px 12px;
      margin: 0 -10px 12px;
      display: flex;
      justify-content: space-between;
      align-items: center;
      gap: 8px;
      font-size: 12px;
      flex-wrap: wrap;
      box-shadow: 0 2px 8px rgba(0,0,0,0.12);
    }}
    .ribbon-actions {{
      display: flex;
      align-items: center;
      gap: 6px;
      flex-wrap: wrap;
    }}
    .save-status {{
      font-size: 11.5px;
      background: rgba(255,255,255,0.16);
      padding: 3px 8px;
      border-radius: 999px;
    }}
    .ribbon-btn, .preview-ribbon a {{
      color: #fff;
      background: rgba(255,255,255,0.22);
      border: 1px solid rgba(255,255,255,0.3);
      padding: 4px 10px;
      border-radius: 5px;
      text-decoration: none;
      font-weight: 600;
      font-size: 12px;
      cursor: pointer;
      white-space: nowrap;
    }}
    .ribbon-btn:hover, .preview-ribbon a:hover {{
      background: rgba(255,255,255,0.32);
    }}
    .form-card {{
      max-width: 720px;
      margin: 0 auto;
      background: #ffffff;
      border-radius: 6px;
      box-shadow: 0 2px 14px rgba(0,0,0,0.09);
      overflow: hidden;
    }}
    .form-header {{
      background: linear-gradient(180deg, #eff8fa 0%, #ffffff 100%);
      padding: 18px 22px 12px;
      border-bottom: 1px solid #eef2f5;
    }}
    .form-header h1 {{
      margin: 0 0 8px;
      font-size: 19px;
      font-weight: 700;
      color: #1f1f1f;
    }}
    .form-subtitle-toggle {{
      font-size: 12.5px;
      color: #334155;
      margin-bottom: 6px;
    }}
    .form-subtitle-toggle summary {{
      cursor: pointer;
      color: #03787c;
      font-weight: 600;
    }}
    .form-subtitle {{
      font-size: 12.5px;
      line-height: 1.5;
      color: #333;
      margin-top: 6px;
    }}
    .form-subtitle p {{ margin: 0 0 8px; }}
    .req-legend {{
      margin-top: 6px;
      font-size: 12px;
      color: #555;
    }}
    .req {{ color: #c4314b; font-weight: 700; }}
    .form-body {{
      padding: 8px 22px 22px;
      display: flex;
      flex-direction: column;
      gap: 14px;
    }}
    .q-item {{
      padding: 12px 14px;
      border-radius: 6px;
      border: 1px solid transparent;
    }}
    .q-item.missing-required {{
      background: #fff8f8;
      border-color: #f3b5b5;
    }}
    .q-title {{
      font-size: 14.5px;
      font-weight: 600;
      margin-bottom: 4px;
      color: #242424;
    }}
    .q-note {{
      font-size: 12.5px;
      font-style: italic;
      color: #a4262c;
      margin-bottom: 10px;
    }}
    .ms-text-input {{
      width: 100%;
      padding: 9px 12px;
      border: 1px solid #cbd5e1;
      border-bottom: 2px solid #03787c;
      border-radius: 4px;
      font-size: 14px;
      background: #f5fbfb;
      color: #111827;
      font-weight: 500;
      font-family: inherit;
    }}
    .ms-text-input:focus {{
      outline: none;
      background: #ffffff;
      border-color: #03787c;
      box-shadow: 0 0 0 2px rgba(3, 120, 124, 0.18);
    }}
    .ms-text-input.is-empty {{
      border-bottom-color: #cbd5e1;
      background: #f8fafc;
    }}
    .ms-radio-group {{
      display: flex;
      flex-direction: column;
      gap: 6px;
      margin-top: 6px;
    }}
    .ms-choice {{
      display: flex;
      align-items: center;
      gap: 10px;
      font-size: 14px;
      padding: 6px 8px;
      border-radius: 5px;
      color: #242424;
      cursor: pointer;
      user-select: none;
    }}
    .ms-choice:hover {{
      background: #f1f5f9;
    }}
    .ms-choice.is-selected {{
      background: #e6f4f4;
      font-weight: 600;
      color: #025c60;
    }}
    .ms-choice input[type="radio"] {{
      position: absolute;
      opacity: 0;
      pointer-events: none;
    }}
    .ms-radio-dot {{
      width: 18px;
      height: 18px;
      border-radius: 50%;
      border: 2px solid #6b7280;
      display: inline-flex;
      align-items: center;
      justify-content: center;
      flex-shrink: 0;
      background: #fff;
    }}
    .ms-choice.is-selected .ms-radio-dot {{
      border-color: #03787c;
    }}
    .ms-choice.is-selected .ms-radio-dot::after {{
      content: "";
      width: 10px;
      height: 10px;
      border-radius: 50%;
      background: #03787c;
    }}
    .ms-clear-radio {{
      align-self: flex-start;
      margin-top: 2px;
      background: transparent;
      border: 1px dashed #cbd5e1;
      color: #64748b;
      font-size: 11.5px;
      padding: 2px 8px;
      border-radius: 4px;
      cursor: pointer;
    }}
    .ms-clear-radio:hover {{
      color: #b91c1c;
      border-color: #fca5a5;
    }}
    .form-footer {{
      padding: 0 22px 24px;
      display: flex;
      align-items: center;
      gap: 14px;
      flex-wrap: wrap;
    }}
    .ms-submit-btn {{
      background: #03787c;
      color: #fff;
      border: none;
      border-radius: 4px;
      padding: 10px 24px;
      font-size: 14px;
      font-weight: 600;
      opacity: 0.55;
      cursor: not-allowed;
    }}
    .footer-hint {{
      font-size: 12px;
      color: #b91c1c;
      font-weight: 600;
    }}
  </style>
</head>
<body>
  <div class="preview-ribbon">
    <span><strong>{html.escape(status_label)}</strong></span>
    <div class="ribbon-actions">
      <span class="save-status" id="saveStatus">Sẵn sàng chỉnh sửa</span>
      <button type="button" class="ribbon-btn" id="btnPreviewSave">Lưu chỉnh sửa</button>
      <a href="{html.escape(MS_FORM_URL)}" target="_blank" rel="noopener">Mở MS Form gốc</a>
    </div>
  </div>
  <form class="form-card" id="previewEditForm" onsubmit="return false;">
    <div class="form-header">
      <h1>{html.escape(MS_FORM_TITLE)}</h1>
      <details class="form-subtitle-toggle">
        <summary>Xem lời giới thiệu Phòng Tuyển sinh UMT</summary>
        <div class="form-subtitle">{_MS_FORM_SUBTITLE_HTML}</div>
      </details>
      <div class="req-legend"><span class="req">*</span> Required</div>
    </div>
    <div class="form-body">
      {"".join(question_blocks)}
    </div>
    <div class="form-footer">
      <button type="button" class="ms-submit-btn" id="lockedSubmitBtn" disabled aria-disabled="true" title="Nút Submit bị khóa ở chế độ điền thử">Submit (Đã khóa)</button>
      <span class="footer-hint">Không cho phép Submit trên form điền thử. Để gửi thật, quay lại bảng chính và tích xác nhận.</span>
    </div>
  </form>

  <script>
    const ITEM_ID = {item_id_js};
    const saveStatus = document.getElementById("saveStatus");
    const btnSave = document.getElementById("btnPreviewSave");
    let saveTimer = null;

    function collectRecord() {{
      const rec = {{}};
      document.querySelectorAll("input.ms-text-input[data-field-key]").forEach((inp) => {{
        rec[inp.dataset.fieldKey] = inp.value.trim();
      }});
      document.querySelectorAll("[data-radio-group]").forEach((grp) => {{
        const key = grp.dataset.radioGroup;
        const checked = grp.querySelector('input[type="radio"]:checked');
        rec[key] = checked ? checked.value : "";
      }});
      return rec;
    }}

    function refreshVisualState() {{
      const rec = collectRecord();
      document.querySelectorAll(".q-item[data-question-key]").forEach((qEl) => {{
        const key = qEl.dataset.questionKey;
        const val = rec[key] || "";
        const req = qEl.dataset.required === "true";
        qEl.classList.toggle("missing-required", req && !val);
      }});
      document.querySelectorAll("input.ms-text-input[data-field-key]").forEach((inp) => {{
        const hasVal = inp.value.trim() !== "";
        inp.classList.toggle("is-filled", hasVal);
        inp.classList.toggle("is-empty", !hasVal);
      }});
      document.querySelectorAll("[data-radio-group]").forEach((grp) => {{
        grp.querySelectorAll(".ms-choice").forEach((lbl) => {{
          const r = lbl.querySelector('input[type="radio"]');
          lbl.classList.toggle("is-selected", Boolean(r && r.checked));
        }});
      }});
    }}

    async function persistChanges(applyNormalizedInputs = false) {{
      if (!ITEM_ID) return;
      saveStatus.textContent = "Đang lưu...";
      try {{
        const res = await fetch(`/api/items/${{ITEM_ID}}`, {{
          method: "PUT",
          headers: {{ "Content-Type": "application/json" }},
          body: JSON.stringify({{ record: collectRecord() }}),
        }});
        const data = await res.json();
        if (!res.ok) throw new Error(data.detail || "Lưu thất bại");

        if (applyNormalizedInputs && data.item && data.item.record) {{
          document.querySelectorAll("input.ms-text-input[data-field-key]").forEach((inp) => {{
            const k = inp.dataset.fieldKey;
            if (k in data.item.record) inp.value = data.item.record[k] || "";
          }});
          refreshVisualState();
        }}

        saveStatus.textContent = "Đã lưu ✓";
        if (window.parent && window.parent !== window) {{
          window.parent.postMessage({{ type: "umt-preview-saved", item: data.item }}, window.location.origin);
        }}
      }} catch (err) {{
        saveStatus.textContent = `Lỗi: ${{err.message}}`;
      }}
    }}

    document.querySelectorAll("input.ms-text-input[data-field-key]").forEach((inp) => {{
      inp.addEventListener("input", () => {{
        refreshVisualState();
        saveStatus.textContent = "Đang chỉnh sửa...";
        clearTimeout(saveTimer);
        saveTimer = setTimeout(() => persistChanges(false), 450);
      }});
      inp.addEventListener("blur", () => {{
        clearTimeout(saveTimer);
        persistChanges(false);
      }});
    }});

    document.querySelectorAll('[data-radio-group] input[type="radio"]').forEach((radio) => {{
      radio.addEventListener("change", () => {{
        refreshVisualState();
        persistChanges(false);
      }});
    }});

    document.querySelectorAll("[data-clear-key]").forEach((btn) => {{
      btn.addEventListener("click", () => {{
        const key = btn.dataset.clearKey;
        const grp = document.querySelector(`[data-radio-group="${{key}}"]`);
        if (!grp) return;
        grp.querySelectorAll('input[type="radio"]').forEach((r) => {{
          r.checked = false;
        }});
        refreshVisualState();
        persistChanges(false);
      }});
    }});

    btnSave.addEventListener("click", () => {{
      clearTimeout(saveTimer);
      persistChanges(true);
    }});
  </script>
</body>
</html>"""
