/* Helpers for running the UMT tool seamlessly on Cloudflare Workers (stateless Worker + browser local storage) */

const CF_KEYS = {
  settings: "umt_cf_settings_v1",
  queue: "umt_cf_queue_v1",
  submissions: "umt_cf_submissions_v1",
};

const IDB_NAME = "umt_admission_images_db";
const IDB_STORE = "images";
const LOCAL_BRIDGE_URL = "http://127.0.0.1:8765";

function openImageDb() {
  return new Promise((resolve, reject) => {
    const req = indexedDB.open(IDB_NAME, 1);
    req.onupgradeneeded = () => {
      if (!req.result.objectStoreNames.contains(IDB_STORE)) {
        req.result.createObjectStore(IDB_STORE);
      }
    };
    req.onsuccess = () => resolve(req.result);
    req.onerror = () => reject(req.error);
  });
}

async function idbPutImage(id, dataUrl) {
  const db = await openImageDb();
  return new Promise((resolve, reject) => {
    const tx = db.transaction(IDB_STORE, "readwrite");
    tx.objectStore(IDB_STORE).put(dataUrl, id);
    tx.oncomplete = () => resolve();
    tx.onerror = () => reject(tx.error);
  });
}

async function idbGetImage(id) {
  const db = await openImageDb();
  return new Promise((resolve, reject) => {
    const tx = db.transaction(IDB_STORE, "readonly");
    const req = tx.objectStore(IDB_STORE).get(id);
    req.onsuccess = () => resolve(req.result || "");
    req.onerror = () => reject(req.error);
  });
}

async function idbDeleteImage(id) {
  const db = await openImageDb();
  return new Promise((resolve, reject) => {
    const tx = db.transaction(IDB_STORE, "readwrite");
    tx.objectStore(IDB_STORE).delete(id);
    tx.oncomplete = () => resolve();
    tx.onerror = () => reject(tx.error);
  });
}

function fileToJpegDataUrl(file, maxSide = 1600) {
  return new Promise((resolve, reject) => {
    const reader = new FileReader();
    reader.onload = () => {
      const img = new Image();
      img.onload = () => {
        let w = img.naturalWidth;
        let h = img.naturalHeight;
        if (Math.max(w, h) > maxSide) {
          const ratio = maxSide / Math.max(w, h);
          w = Math.round(w * ratio);
          h = Math.round(h * ratio);
        }
        const canvas = document.createElement("canvas");
        canvas.width = w;
        canvas.height = h;
        const ctx = canvas.getContext("2d");
        ctx.drawImage(img, 0, 0, w, h);
        resolve(canvas.toDataURL("image/jpeg", 0.9));
      };
      img.onerror = () => reject(new Error("Không đọc được file ảnh."));
      img.src = reader.result;
    };
    reader.onerror = () => reject(reader.error);
    reader.readAsDataURL(file);
  });
}

function rotateDataUrl(dataUrl, rotationDeg) {
  const angle = ((rotationDeg % 360) + 360) % 360;
  if (angle === 0) return Promise.resolve(dataUrl);
  return new Promise((resolve, reject) => {
    const img = new Image();
    img.onload = () => {
      const swap = angle === 90 || angle === 270;
      const canvas = document.createElement("canvas");
      canvas.width = swap ? img.naturalHeight : img.naturalWidth;
      canvas.height = swap ? img.naturalWidth : img.naturalHeight;
      const ctx = canvas.getContext("2d");
      ctx.translate(canvas.width / 2, canvas.height / 2);
      ctx.rotate((angle * Math.PI) / 180);
      ctx.drawImage(img, -img.naturalWidth / 2, -img.naturalHeight / 2);
      resolve(canvas.toDataURL("image/jpeg", 0.92));
    };
    img.onerror = () => reject(new Error("Không xoay được ảnh."));
    img.src = dataUrl;
  });
}

function loadCfSettings(metaDefaults) {
  try {
    const raw = JSON.parse(localStorage.getItem(CF_KEYS.settings) || "{}");
    return { ...metaDefaults, ...raw };
  } catch {
    return { ...metaDefaults, api_key: "" };
  }
}

function saveCfSettings(settings) {
  localStorage.setItem(CF_KEYS.settings, JSON.stringify(settings));
}

function loadCfQueue() {
  try {
    return JSON.parse(localStorage.getItem(CF_KEYS.queue) || "[]");
  } catch {
    return [];
  }
}

function saveCfQueue(items) {
  localStorage.setItem(CF_KEYS.queue, JSON.stringify(items));
}

function loadCfSubmissions() {
  try {
    return JSON.parse(localStorage.getItem(CF_KEYS.submissions) || "[]");
  } catch {
    return [];
  }
}

function appendCfSubmission(entry) {
  const list = loadCfSubmissions();
  list.push(entry);
  localStorage.setItem(CF_KEYS.submissions, JSON.stringify(list));
}

function isValidDdMmYyyy(val) {
  if (!/^\d{2}\/\d{2}\/\d{4}$/.test(val)) return false;
  const [d, m, y] = val.split("/").map(Number);
  const dt = new Date(y, m - 1, d);
  return dt.getFullYear() === y && dt.getMonth() === m - 1 && dt.getDate() === d;
}

function validateRecordClient(record, meta, inferred = [], uncertain = [], submissions = []) {
  const issues = [];
  const byKey = Object.fromEntries(meta.fields.map((f) => [f.key, f]));

  for (const f of meta.fields) {
    const val = String(record[f.key] || "").trim();
    if (f.required && !val) {
      issues.push({
        field: f.key,
        level: "error",
        message: `Trường bắt buộc '${f.display_label}' chưa có dữ liệu.`,
      });
    }
  }
  if (record.entry_date && !isValidDdMmYyyy(record.entry_date)) {
    issues.push({ field: "entry_date", level: "error", message: "Ngày nhập liệu phải đúng định dạng dd/mm/yyyy." });
  }
  if (record.student_name) {
    const letters = record.student_name.replace(/[^A-Za-zÀ-ỹ]/g, "");
    if (letters.length >= 2 && record.student_name === record.student_name.toUpperCase()) {
      issues.push({ field: "student_name", level: "error", message: "Họ tên thí sinh không được viết IN HOA toàn bộ." });
    }
  }
  if (record.dob) {
    if (!isValidDdMmYyyy(record.dob)) {
      issues.push({ field: "dob", level: "error", message: "Ngày sinh phải đúng định dạng dd/mm/yyyy." });
    } else {
      const y = Number(record.dob.split("/")[2]);
      if (y < 1995 || y > 2015) {
        issues.push({ field: "dob", level: "warning", message: `Năm sinh ${y} hơi khác thường — vui lòng kiểm tra lại.` });
      }
    }
  }
  if (record.cccd && !/^\d{12}$/.test(record.cccd)) {
    issues.push({ field: "cccd", level: "error", message: `Số CCCD phải gồm đúng 12 chữ số (hiện có ${record.cccd.length} số).` });
  }
  if (record.gender && !meta.options.genders.includes(record.gender)) {
    issues.push({ field: "gender", level: "error", message: "Giới tính chỉ nhận 'Nam', 'Nữ' hoặc để trống." });
  }
  if (record.phone && !/^0\d{9}$/.test(record.phone)) {
    issues.push({ field: "phone", level: "error", message: `Số điện thoại phải đủ 10 số bắt đầu bằng 0 (hiện có: '${record.phone}').` });
  }
  if (record.email && !/^[a-zA-Z0-9._%+\-]+@[a-zA-Z0-9.\-]+\.[a-zA-Z]{2,}$/.test(record.email)) {
    issues.push({ field: "email", level: "warning", message: "Định dạng Email có thể chưa hợp lệ — vui lòng kiểm tra lại." });
  }
  if (record.province && !meta.options.provinces.includes(record.province)) {
    issues.push({ field: "province", level: "error", message: "Tỉnh/TP không nằm trong danh sách của Microsoft Form." });
  }

  const chosen = [];
  for (const mk of ["major_1", "major_2", "major_3"]) {
    const v = String(record[mk] || "").trim();
    if (!v) continue;
    if (!meta.options.majors.includes(v)) {
      issues.push({ field: mk, level: "error", message: `Ngành '${v}' không khớp danh sách trên form.` });
    } else if (chosen.includes(v)) {
      issues.push({ field: mk, level: "warning", message: `Ngành '${v}' bị chọn trùng với nguyện vọng trước.` });
    } else {
      chosen.push(v);
    }
  }
  if (record.scholarship && !meta.options.scholarships.includes(record.scholarship)) {
    issues.push({ field: "scholarship", level: "error", message: "Học bổng không khớp 5 lựa chọn trên form." });
  }

  for (const k of inferred || []) {
    if (byKey[k]) {
      issues.push({ field: k, level: "warning", message: `'${byKey[k].display_label}' được gợi ý tự động — vui lòng xác nhận.` });
    }
  }
  for (const k of uncertain || []) {
    if (byKey[k]) {
      issues.push({ field: k, level: "warning", message: `AI không chắc chắn chữ viết tay ở '${byKey[k].display_label}' — vui lòng soi kỹ.` });
    }
  }

  const dups = [];
  for (const row of submissions || []) {
    const prev = row.record || {};
    const matched = [];
    if (record.phone && prev.phone && record.phone === prev.phone) matched.push("SĐT");
    if (record.cccd && prev.cccd && record.cccd === prev.cccd) matched.push("CCCD");
    if (matched.length) {
      dups.push({
        matched_on: matched,
        student_name: prev.student_name || "",
        phone: prev.phone || "",
        cccd: prev.cccd || "",
        submitted_at: row.submitted_at || "",
      });
    }
  }
  if (dups.length) {
    issues.push({
      field: "phone",
      level: "warning",
      message: `Cảnh báo trùng lịch sử đã nộp: ${dups[0].student_name || "Thí sinh"} (trùng ${dups[0].matched_on.join("/")}).`,
    });
  }

  return {
    is_valid_to_submit: !issues.some((i) => i.level === "error"),
    issues,
    duplicate_matches: dups,
  };
}

function escapeHtmlAttr(s) {
  return String(s || "")
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;");
}

function buildEditableMsFormHtmlClient(record, meta) {
  const notesMap = {
    entry_date: "LƯU Ý: Ghi đúng cú pháp ngày/tháng/năm, ví dụ: 26/11/2026",
    ctv_name: "LƯU Ý: Ghi rõ họ tên có dấu, ví dụ: Nguyễn Thị Trúc",
    student_name: "LƯU Ý: Nhập tiếng Việt có dấu, không viết in, ví dụ: Phạm Văn Anh,.....",
    dob: "LƯU Ý: Định dạng ngày sinh theo Ngày/Tháng/Năm, ví dụ: 19/10/2009",
    cccd: "LƯU Ý: Nhập đúng cú pháp với 12 số, ví dụ: 040308002264",
    phone: "LƯU Ý: Nhập đúng cú pháp đầy đủ 10 số",
    email: "LƯU Ý: Nhập đúng cú pháp email thí sinh (tùy chọn)",
    high_school: "LƯU Ý: Nhập đúng cú pháp ví dụ: THPT Võ Văn Kiệt/ THCS-THPT Hoa Sen/ TT GDTX & GDNN TP. Thủ Đức..",
    class_name: "LƯU Ý: Nhập đúng cú pháp, ví dụ: 12A2",
  };

  const blocks = meta.fields.map((spec) => {
    const val = String(record[spec.key] || "").trim();
    const reqMark = spec.required ? '<span class="req">*</span>' : "";
    const note = notesMap[spec.key] ? `<div class="q-note">${escapeHtmlAttr(notesMap[spec.key])}</div>` : "";
    let inputHtml = "";
    if (spec.field_type === "text") {
      inputHtml = `<input class="ms-text-input ${val ? "is-filled" : "is-empty"}" type="text" data-field-key="${escapeHtmlAttr(spec.key)}" value="${escapeHtmlAttr(val)}" placeholder="Enter your answer" />`;
    } else {
      const radios = spec.options.map((opt) => {
        const sel = val === opt;
        return `<label class="ms-choice ${sel ? "is-selected" : ""}">
          <input type="radio" name="q_${spec.number}" data-field-key="${escapeHtmlAttr(spec.key)}" value="${escapeHtmlAttr(opt)}" ${sel ? "checked" : ""} />
          <span class="ms-radio-dot"></span>
          <span>${escapeHtmlAttr(opt)}</span>
        </label>`;
      }).join("");
      const clearBtn = !spec.required ? `<button type="button" class="ms-clear-radio" data-clear-key="${escapeHtmlAttr(spec.key)}">Bỏ chọn</button>` : "";
      inputHtml = `<div class="ms-radio-group" data-radio-group="${escapeHtmlAttr(spec.key)}">${radios}${clearBtn}</div>`;
    }
    return `<div class="q-item ${spec.required && !val ? "missing-required" : ""}" data-question-key="${escapeHtmlAttr(spec.key)}" data-required="${spec.required ? "true" : "false"}">
      <div class="q-title">${escapeHtmlAttr(spec.ms_title)} ${reqMark}</div>
      ${note}${inputHtml}
    </div>`;
  }).join("");

  return `<!DOCTYPE html><html lang="vi"><head><meta charset="UTF-8"/><style>
  *{box-sizing:border-box}body{margin:0;padding:0 10px 28px;font-family:"Segoe UI",system-ui,sans-serif;background:linear-gradient(135deg,#dff1f6 0%,#ebf7f2 50%,#cde7f0 100%);color:#242424}
  .preview-ribbon{position:sticky;top:0;z-index:20;background:#03787c;color:#fff;padding:7px 12px;margin:0 -10px 12px;display:flex;justify-content:space-between;align-items:center;gap:8px;font-size:12px;flex-wrap:wrap}
  .ribbon-actions{display:flex;align-items:center;gap:6px}.save-status{font-size:11.5px;background:rgba(255,255,255,.16);padding:3px 8px;border-radius:999px}
  .ribbon-btn,.preview-ribbon a{color:#fff;background:rgba(255,255,255,.22);border:1px solid rgba(255,255,255,.3);padding:4px 10px;border-radius:5px;text-decoration:none;font-weight:600;font-size:12px;cursor:pointer}
  .form-card{max-width:720px;margin:0 auto;background:#fff;border-radius:6px;box-shadow:0 2px 14px rgba(0,0,0,.09);overflow:hidden}
  .form-header{background:linear-gradient(180deg,#eff8fa 0%,#fff 100%);padding:18px 22px 12px;border-bottom:1px solid #eef2f5}
  .form-header h1{margin:0 0 8px;font-size:19px}.req{color:#c4314b;font-weight:700}.form-body{padding:8px 22px 22px;display:flex;flex-direction:column;gap:14px}
  .q-item{padding:12px 14px;border-radius:6px;border:1px solid transparent}.q-item.missing-required{background:#fff8f8;border-color:#f3b5b5}
  .q-title{font-size:14.5px;font-weight:600;margin-bottom:4px}.q-note{font-size:12.5px;font-style:italic;color:#a4262c;margin-bottom:10px}
  .ms-text-input{width:100%;padding:9px 12px;border:1px solid #cbd5e1;border-bottom:2px solid #03787c;border-radius:4px;font-size:14px;background:#f5fbfb;font-family:inherit}
  .ms-text-input.is-empty{border-bottom-color:#cbd5e1;background:#f8fafc}.ms-radio-group{display:flex;flex-direction:column;gap:6px;margin-top:6px}
  .ms-choice{display:flex;align-items:center;gap:10px;font-size:14px;padding:6px 8px;border-radius:5px;cursor:pointer}
  .ms-choice.is-selected{background:#e6f4f4;font-weight:600;color:#025c60}.ms-choice input[type="radio"]{position:absolute;opacity:0;pointer-events:none}
  .ms-radio-dot{width:18px;height:18px;border-radius:50%;border:2px solid #6b7280;display:inline-flex;align-items:center;justify-content:center;background:#fff}
  .ms-choice.is-selected .ms-radio-dot{border-color:#03787c}.ms-choice.is-selected .ms-radio-dot::after{content:"";width:10px;height:10px;border-radius:50%;background:#03787c}
  .ms-clear-radio{align-self:flex-start;background:transparent;border:1px dashed #cbd5e1;color:#64748b;font-size:11.5px;padding:2px 8px;border-radius:4px;cursor:pointer}
  .form-footer{padding:0 22px 24px;display:flex;align-items:center;gap:14px;flex-wrap:wrap}
  .ms-submit-btn{background:#03787c;color:#fff;border:none;border-radius:4px;padding:10px 24px;font-size:14px;font-weight:600;opacity:.55;cursor:not-allowed}
  .footer-hint{font-size:12px;color:#b91c1c;font-weight:600}
  </style></head><body>
  <div class="preview-ribbon"><span><strong>Điền thử &amp; Chỉnh sửa (KHÔNG cho Submit)</strong></span>
    <div class="ribbon-actions"><span class="save-status" id="saveStatus">Sẵn sàng chỉnh sửa</span><button type="button" class="ribbon-btn" id="btnPreviewSave">Lưu chỉnh sửa</button><a href="${escapeHtmlAttr(meta.form_url)}" target="_blank" rel="noopener">Mở MS Form gốc</a></div>
  </div>
  <form class="form-card" onsubmit="return false;">
    <div class="form-header"><h1>${escapeHtmlAttr(meta.form_title)}</h1><div style="font-size:12px;color:#555"><span class="req">*</span> Required</div></div>
    <div class="form-body">${blocks}</div>
    <div class="form-footer"><button type="button" class="ms-submit-btn" id="lockedSubmitBtn" disabled aria-disabled="true">Submit (Đã khóa)</button><span class="footer-hint">Không cho phép Submit trên form điền thử.</span></div>
  </form>
  <script>
  const saveStatus=document.getElementById("saveStatus");let t=null;
  function collect(){const r={};document.querySelectorAll("input.ms-text-input[data-field-key]").forEach(i=>r[i.dataset.fieldKey]=i.value.trim());document.querySelectorAll("[data-radio-group]").forEach(g=>{const c=g.querySelector('input[type="radio"]:checked');r[g.dataset.radioGroup]=c?c.value:""});return r;}
  function syncUI(){const r=collect();document.querySelectorAll(".q-item").forEach(q=>q.classList.toggle("missing-required",q.dataset.required==="true"&&!r[q.dataset.questionKey]));document.querySelectorAll("[data-radio-group]").forEach(g=>g.querySelectorAll(".ms-choice").forEach(l=>l.classList.toggle("is-selected",Boolean(l.querySelector("input")?.checked))));}
  function notify(){saveStatus.textContent="Đã lưu ✓";if(window.parent&&window.parent!==window){window.parent.postMessage({type:"umt-preview-saved-local",record:collect()},"*");}}
  document.querySelectorAll("input.ms-text-input").forEach(i=>{i.addEventListener("input",()=>{syncUI();saveStatus.textContent="Đang chỉnh...";clearTimeout(t);t=setTimeout(notify,450);});i.addEventListener("blur",()=>{clearTimeout(t);notify();});});
  document.querySelectorAll('[data-radio-group] input[type="radio"]').forEach(r=>r.addEventListener("change",()=>{syncUI();notify();}));
  document.querySelectorAll("[data-clear-key]").forEach(b=>b.addEventListener("click",()=>{const g=document.querySelector('[data-radio-group="'+b.dataset.clearKey+'"]');g?.querySelectorAll('input[type="radio"]').forEach(r=>r.checked=false);syncUI();notify();}));
  document.getElementById("btnPreviewSave").addEventListener("click",()=>{clearTimeout(t);notify();});
  </script></body></html>`;
}

async function checkLocalBridge() {
  const ctrl = new AbortController();
  const timer = setTimeout(() => ctrl.abort(), 1100);
  try {
    const res = await fetch(`${LOCAL_BRIDGE_URL}/api/bridge/status`, { signal: ctrl.signal });
    clearTimeout(timer);
    return res.ok;
  } catch {
    clearTimeout(timer);
    return false;
  }
}

function buildCsvBlob(submissions, meta) {
  const headers = ["submitted_at", ...meta.fields.map((f) => f.display_label)];
  const escapeCsv = (v) => `"${String(v || "").replaceAll('"', '""')}"`;
  const rows = [
    headers.map(escapeCsv).join(","),
    ...submissions.map((s) => {
      const r = s.record || {};
      return [s.submitted_at || "", ...meta.fields.map((f) => r[f.key] || "")].map(escapeCsv).join(",");
    }),
  ];
  return new Blob(["\uFEFF" + rows.join("\r\n")], { type: "text/csv;charset=utf-8;" });
}

async function directBrowserGeminiOcr(b64, mimeType, apiKey, settings, meta) {
  const primaryModel = String(settings?.gemini_model || "gemini-4-hydrogen").trim() || "gemini-4-hydrogen";
  const candidates = [primaryModel, ...["gemini-4-hydrogen", "gemini-3.5-flash-lite", "gemini-3.1-flash-lite"].filter((m) => m !== primaryModel)];
  const schema = {
    type: "object",
    properties: {
      student_name: { type: "string" },
      dob: { type: "string" },
      cccd: { type: "string" },
      gender: { type: "string" },
      phone: { type: "string" },
      email: { type: "string" },
      raw_school_text: { type: "string" },
      suggested_province: { type: "string" },
      class_name: { type: "string" },
      checked_majors: { type: "array", items: { type: "string" } },
      scholarship: { type: "string" },
      uncertain_fields: { type: "array", items: { type: "string" } },
      detected_rotation_deg: { type: "integer" },
      handwriting_notes: { type: "string" },
    },
    required: ["student_name", "phone", "raw_school_text", "checked_majors"],
  };
  const prompt = `Hãy trích xuất toàn bộ dữ liệu từ ảnh chụp phiếu đăng ký tuyển sinh UMT này.
1. detected_rotation_deg: 0, 90, 180 hoặc 270 theo chiều kim đồng hồ để đọc xuôi.
2. student_name: họ tên tiếng Việt có dấu, Title Case (không IN HOA toàn bộ).
3. dob: dd/mm/yyyy; cccd: giữ số nếu có; gender: Nam hoặc Nữ theo ô tick.
4. phone: đọc kỹ 10 chữ số; raw_school_text: nguyên văn tên trường THPT.
5. suggested_province từ [${meta.options.provinces.join(", ")}] nếu biết chắc, không chắc để trống.
6. class_name: lớp (vd 12A8).
7. checked_majors từ [${meta.options.majors.join(", ")}].
8. scholarship từ [${meta.options.scholarships.join(", ")}].
9. Bỏ qua tờ giấy note rời bên cạnh.`;

  const markers = ["503", "429", "404", "service_unavailable", "unavailable", "high demand", "overloaded", "resource_exhausted", "too_many_requests", "not_found", "no longer available"];
  let lastErr = "Không thể gọi Gemini API trực tiếp.";
  for (const model of candidates) {
    const resp = await fetch("https://generativelanguage.googleapis.com/v1beta/interactions", {
      method: "POST",
      headers: { "Content-Type": "application/json", "x-goog-api-key": apiKey },
      body: JSON.stringify({
        model,
        system_instruction: "Bạn là chuyên gia nhập liệu tuyển sinh UMT. Tuyệt đối không bịa dữ liệu: ô nào trống hoặc quá mờ hãy để trống và đưa vào uncertain_fields.",
        input: [
          { type: "text", text: prompt },
          { type: "image", data: b64, mime_type: mimeType || "image/jpeg" },
        ],
        response_format: { type: "text", mime_type: "application/json", schema },
        store: false,
      }),
    });
    const data = await resp.json().catch(() => ({}));
    if (!resp.ok) {
      const msg = data?.error?.message || `HTTP ${resp.status}`;
      lastErr = `Error code: ${resp.status} - ${msg}`;
      if (markers.some((m) => lastErr.toLowerCase().includes(m))) continue;
      throw new Error(lastErr);
    }
    const steps = Array.isArray(data.steps) ? data.steps : [];
    const text = steps
      .filter((s) => s?.type === "model_output" && Array.isArray(s.content))
      .flatMap((s) => s.content)
      .filter((p) => p?.type === "text" && p.text)
      .map((p) => p.text)
      .join("");
    if (!text) continue;
    const rawJson = JSON.parse(text.match(/\{[\s\S]*\}/)?.[0] || text);
    const normRes = await fetch("/api/normalize-json", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ raw_json: rawJson, settings }),
    });
    const normData = await normRes.json();
    if (!normRes.ok) throw new Error(normData.detail || "Chuẩn hóa dữ liệu thất bại.");
    if (model !== primaryModel) {
      normData.handwriting_notes = `[Đã tự động chuyển sang model dự phòng: ${model}] ${normData.handwriting_notes || ""}`.trim();
    }
    normData.detected_rotation_deg = Number(rawJson.detected_rotation_deg || 0);
    return normData;
  }
  throw new Error(lastErr);
}

window.UMTCloud = {
  LOCAL_BRIDGE_URL,
  idbPutImage,
  idbGetImage,
  idbDeleteImage,
  fileToJpegDataUrl,
  rotateDataUrl,
  loadCfSettings,
  saveCfSettings,
  loadCfQueue,
  saveCfQueue,
  loadCfSubmissions,
  appendCfSubmission,
  validateRecordClient,
  buildEditableMsFormHtmlClient,
  checkLocalBridge,
  buildCsvBlob,
  directBrowserGeminiOcr,
};
