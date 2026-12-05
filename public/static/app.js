const state = {
  meta: null,
  items: [],
  activeId: null,
  zoom: 1.0,
  dirty: false,
};

const els = {
  sessionPill: document.getElementById("sessionPill"),
  msFormLink: document.getElementById("msFormLink"),
  historyCount: document.getElementById("historyCount"),
  queueCount: document.getElementById("queueCount"),
  queueList: document.getElementById("queueList"),
  ocrModeHint: document.getElementById("ocrModeHint"),
  uploadBox: document.getElementById("uploadBox"),
  fileInput: document.getElementById("fileInput"),
  btnUpload: document.getElementById("btnUpload"),
  btnNewManual: document.getElementById("btnNewManual"),
  chkAutoOcr: document.getElementById("chkAutoOcr"),
  btnRotateLeft: document.getElementById("btnRotateLeft"),
  btnRotateRight: document.getElementById("btnRotateRight"),
  btnZoomIn: document.getElementById("btnZoomIn"),
  btnZoomOut: document.getElementById("btnZoomOut"),
  zoomLabel: document.getElementById("zoomLabel"),
  btnRunOcr: document.getElementById("btnRunOcr"),
  previewImage: document.getElementById("previewImage"),
  imageEmpty: document.getElementById("imageEmpty"),
  activeItemTitle: document.getElementById("activeItemTitle"),
  activeItemMeta: document.getElementById("activeItemMeta"),
  alertsArea: document.getElementById("alertsArea"),
  formFieldsContainer: document.getElementById("formFieldsContainer"),
  chkHumanConfirmed: document.getElementById("chkHumanConfirmed"),
  validationBadge: document.getElementById("validationBadge"),
  btnSaveDraft: document.getElementById("btnSaveDraft"),
  btnPreviewForm: document.getElementById("btnPreviewForm"),
  btnSubmitForm: document.getElementById("btnSubmitForm"),
  btnDeleteItem: document.getElementById("btnDeleteItem"),
  btnPasteJson: document.getElementById("btnPasteJson"),
  actionStatus: document.getElementById("actionStatus"),
  btnSettings: document.getElementById("btnSettings"),
  btnHistory: document.getElementById("btnHistory"),
  settingsModal: document.getElementById("settingsModal"),
  jsonModal: document.getElementById("jsonModal"),
  historyModal: document.getElementById("historyModal"),
  previewModal: document.getElementById("previewModal"),
  cloudSubmitModal: document.getElementById("cloudSubmitModal"),
};

function isCloudMode() {
  return state.meta?.mode === "cloudflare";
}

function hasImage(item) {
  return Boolean(item && (item.image_path || item.has_image));
}

function buildEmptyRecord() {
  const s = state.meta.settings || {};
  return {
    entry_date: s.default_entry_date || state.meta.today_vn || "",
    ctv_name: s.ctv_name || "",
    student_name: "",
    dob: "",
    cccd: "",
    gender: "",
    phone: "",
    email: "",
    high_school: "",
    province: s.default_province || "",
    class_name: "",
    major_1: "",
    major_2: "",
    major_3: "",
    scholarship: "",
  };
}

function revalidateCloudItem(item) {
  const subs = UMTCloud.loadCfSubmissions();
  item.validation = UMTCloud.validateRecordClient(
    item.record,
    state.meta,
    item.inferred_fields,
    item.uncertain_fields,
    subs
  );
  return item;
}

function persistCloudQueue() {
  UMTCloud.saveCfQueue(state.items);
}

async function api(url, options = {}) {
  const res = await fetch(url, options);
  const data = await res.json().catch(() => ({}));
  if (!res.ok) {
    throw new Error(data.detail || `HTTP ${res.status}`);
  }
  return data;
}

function activeItem() {
  return state.items.find((i) => i.id === state.activeId) || null;
}

function statusLabel(status) {
  const map = {
    pending_ocr: "Chờ đọc AI",
    pending_review: "Chờ bạn kiểm tra",
    previewed: "Đã điền thử",
    submitted: "Đã gửi ✓",
    error: "Có lỗi",
  };
  return map[status] || status;
}

function renderSessionHeader() {
  const s = state.meta.settings;
  const ctv = s.ctv_name ? s.ctv_name : "Chưa đặt CTV";
  const prov = s.default_province ? ` | ${s.default_province}` : "";
  const apiBadge = state.meta.has_api_key ? " | Gemini API ✓" : " | Chưa có API Key";
  const modeBadge = isCloudMode() ? " | Cloudflare Web" : "";
  els.sessionPill.textContent = `CTV: ${ctv}${prov}${apiBadge}${modeBadge}`;
  els.msFormLink.href = state.meta.form_url;

  if (state.meta.has_api_key) {
    els.ocrModeHint.textContent = `AI OCR sẵn sàng (${s.gemini_model}). Bạn vẫn luôn được kiểm tra lại trước khi điền.`;
    els.chkAutoOcr.disabled = false;
    els.chkAutoOcr.checked = true;
  } else {
    els.ocrModeHint.textContent = "Chưa có GEMINI_API_KEY: bấm 'Cài đặt phiên & API' để dán Key, hoặc dùng 'Dán JSON từ Antigravity'.";
    els.chkAutoOcr.checked = false;
  }
}

function renderQueue() {
  els.queueCount.textContent = String(state.items.length);
  els.queueList.innerHTML = "";
  if (!state.items.length) {
    els.queueList.innerHTML = '<div class="muted small">Chưa có phiếu nào. Tải ảnh phiếu viết tay lên để bắt đầu.</div>';
    return;
  }
  for (const item of state.items) {
    const card = document.createElement("div");
    card.className = `queue-card ${item.id === state.activeId ? "active" : ""}`;
    const name = item.record.student_name || item.filename || item.id;
    const phone = item.record.phone || "Chưa có SĐT";
    card.innerHTML = `
      <div class="queue-card-title">${escapeHtml(name)}</div>
      <div class="queue-card-sub">${escapeHtml(phone)} • ${escapeHtml(item.filename)}</div>
      <span class="status-pill ${item.status}">${statusLabel(item.status)}</span>
    `;
    card.addEventListener("click", () => {
      state.activeId = item.id;
      state.dirty = false;
      els.chkHumanConfirmed.checked = false;
      els.actionStatus.textContent = "";
      renderActiveItem();
      renderQueue();
    });
    els.queueList.appendChild(card);
  }
}

async function renderImageViewer(item) {
  if (!hasImage(item)) {
    els.previewImage.hidden = true;
    els.imageEmpty.hidden = false;
    return;
  }
  els.imageEmpty.hidden = true;
  els.previewImage.hidden = false;
  if (!isCloudMode()) {
    els.previewImage.src = `/api/items/${item.id}/image?rot=${item.rotation_deg}&t=${Date.now()}`;
  } else {
    const rawDataUrl = await UMTCloud.idbGetImage(item.id);
    if (state.activeId !== item.id) return;
    if (!rawDataUrl) {
      els.previewImage.hidden = true;
      els.imageEmpty.hidden = false;
      return;
    }
    const rotated = await UMTCloud.rotateDataUrl(rawDataUrl, item.rotation_deg || 0);
    if (state.activeId !== item.id) return;
    els.previewImage.src = rotated;
  }
  els.previewImage.style.transform = `scale(${state.zoom})`;
  els.zoomLabel.textContent = `${Math.round(state.zoom * 100)}%`;
}

function openSettingsModal(focusApiKey = false) {
  const s = state.meta.settings;
  document.getElementById("setCtvName").value = s.ctv_name || "";
  document.getElementById("setDefaultDate").value = s.default_entry_date || "";
  document.getElementById("setDefaultProvince").value = s.default_province || "";
  document.getElementById("setModel").value = s.gemini_model || "gemini-4-hydrogen";
  document.getElementById("setBrowser").value = s.browser_channel || "auto";
  const apiInput = document.getElementById("setApiKey");
  apiInput.value = "";
  els.settingsModal.showModal();
  if (focusApiKey) {
    setTimeout(() => apiInput.focus(), 50);
  }
}

function renderPreviewFieldsTable(item) {
  const tableWrap = document.getElementById("previewFieldsTable");
  const rows = state.meta.fields.map((spec) => {
    const val = item.record[spec.key] || "";
    const status = val
      ? '<span class="tag" style="background:#dcfce7;color:#166534;">Đã điền ✓</span>'
      : '<span class="muted small">Để trống</span>';
    return `<tr>
      <td>${escapeHtml(spec.display_label)}</td>
      <td><strong>${escapeHtml(val || "—")}</strong></td>
      <td>${status}</td>
    </tr>`;
  }).join("");
  tableWrap.innerHTML = `<table><thead><tr><th>Trường MS Form</th><th>Giá trị</th><th>Trạng thái</th></tr></thead><tbody>${rows}</tbody></table>`;
}

function openPreviewModal(item, browserUsed = "", filledFields = null) {
  const summaryEl = document.getElementById("previewModalSummary");
  const fieldsMap = filledFields || item.record || {};
  const filledCount = Object.values(fieldsMap).filter((v) => String(v || "").trim() !== "").length;
  const browserText = browserUsed
    ? `trên trình duyệt <strong>${escapeHtml(browserUsed)}</strong>`
    : isCloudMode()
    ? "trên bản xem trước Web"
    : "trên trình duyệt Playwright";
  summaryEl.innerHTML =
    `Đã điền thử <strong>${filledCount}/15 trường</strong> lên mẫu Microsoft Form ${browserText} <strong>(KHÔNG cho Submit)</strong>. ` +
    `Bạn có thể sửa trực tiếp trên form bên phải (tự lưu về bản nháp); nút Submit đã bị khóa để chống gửi nhầm.`;

  renderPreviewFieldsTable(item);

  const frameEl = document.getElementById("previewModalFrame");
  const openFullBtn = document.getElementById("previewOpenWebTabLink");
  if (!isCloudMode()) {
    const webUrl = item.preview_web_url || `/api/items/${item.id}/preview-web`;
    frameEl.removeAttribute("srcdoc");
    frameEl.src = `${webUrl}?t=${Date.now()}`;
    openFullBtn.href = webUrl;
  } else {
    const html = UMTCloud.buildEditableMsFormHtmlClient(item.record, state.meta);
    frameEl.removeAttribute("src");
    frameEl.srcdoc = html;
    if (state._previewBlobUrl) URL.revokeObjectURL(state._previewBlobUrl);
    state._previewBlobUrl = URL.createObjectURL(new Blob([html], { type: "text/html;charset=utf-8" }));
    openFullBtn.href = state._previewBlobUrl;
  }
  document.getElementById("previewOpenOriginalLink").href = state.meta.form_url;
  els.previewModal.showModal();
}

function renderAlerts(item) {
  els.alertsArea.innerHTML = "";
  if (!item) return;

  if (!state.meta.has_api_key && hasImage(item) && item.extraction_source === "manual") {
    const warn = document.createElement("div");
    warn.className = "alert alert-warning";
    warn.innerHTML = `
      <div><strong>Chưa có GEMINI_API_KEY nên AI chưa tự đọc ảnh này.</strong> Bạn hãy dán Gemini API Key (miễn phí từ Google AI Studio) để Web tự đọc ảnh, hoặc gửi ảnh vào khung chat Antigravity rồi dán JSON sang đây.</div>
      <div class="alert-actions">
        <button type="button" class="btn btn-sm btn-primary" data-alert-action="open-key">Nhập GEMINI_API_KEY ngay</button>
        <button type="button" class="btn btn-sm btn-secondary" data-alert-action="paste-json">Dán JSON từ Antigravity</button>
      </div>
    `;
    warn.querySelector('[data-alert-action="open-key"]').addEventListener("click", () => openSettingsModal(true));
    warn.querySelector('[data-alert-action="paste-json"]').addEventListener("click", () => {
      document.getElementById("jsonInputArea").value = "";
      els.jsonModal.showModal();
    });
    els.alertsArea.appendChild(warn);
  }

  if (item.last_error) {
    const div = document.createElement("div");
    div.className = "alert alert-error";
    div.textContent = item.last_error;
    els.alertsArea.appendChild(div);
  }
  if (item.handwriting_notes) {
    const div = document.createElement("div");
    div.className = "alert alert-info";
    div.textContent = `Ghi chú AI: ${item.handwriting_notes}`;
    els.alertsArea.appendChild(div);
  }
  if (item.validation && item.validation.duplicate_matches.length) {
    const d = item.validation.duplicate_matches[0];
    const div = document.createElement("div");
    div.className = "alert alert-error";
    div.textContent = `CẢNH BÁO TRÙNG LỊCH SỬ: Thí sinh '${d.student_name}' trùng ${d.matched_on.join("/")} (đã nộp lúc ${d.submitted_at}).`;
    els.alertsArea.appendChild(div);
  }
  if (item.preview_screenshot_url || (isCloudMode() && item.status === "previewed")) {
    const div = document.createElement("div");
    div.className = "alert alert-info";
    div.innerHTML = `Đã điền thử lên Microsoft Form (chưa gửi). <button type="button" class="btn btn-sm btn-secondary" style="margin-left:8px;">Xem kết quả điền thử</button>`;
    div.querySelector("button").addEventListener("click", () => openPreviewModal(item));
    els.alertsArea.appendChild(div);
  }
  if (item.submit_screenshot_url) {
    const div = document.createElement("div");
    div.className = "alert alert-info";
    div.innerHTML = `Đã gửi thành công lúc ${escapeHtml(item.submitted_at)}. <a href="${item.submit_screenshot_url}" target="_blank">Xem ảnh xác nhận</a>`;
    els.alertsArea.appendChild(div);
  }
}

function renderActiveItem() {
  const item = activeItem();
  renderImageViewer(item);
  renderAlerts(item);

  els.formFieldsContainer.innerHTML = "";
  if (!item) {
    els.activeItemTitle.textContent = "Chưa chọn phiếu";
    els.activeItemMeta.textContent = "";
    els.validationBadge.textContent = "Chưa có phiếu";
    els.validationBadge.className = "status-badge";
    updateGateButtons();
    return;
  }

  els.activeItemTitle.textContent = item.record.student_name || item.filename;
  els.activeItemMeta.textContent = `Mã phiếu: ${item.id} • Nguồn: ${item.extraction_source} • Trạng thái: ${statusLabel(item.status)}`;

  const issuesByField = {};
  for (const issue of (item.validation?.issues || [])) {
    if (!issuesByField[issue.field]) issuesByField[issue.field] = [];
    issuesByField[issue.field].push(issue);
  }

  for (const spec of state.meta.fields) {
    const fieldIssues = issuesByField[spec.key] || [];
    const hasErr = fieldIssues.some((i) => i.level === "error");
    const hasWarn = !hasErr && fieldIssues.some((i) => i.level === "warning");

    const card = document.createElement("div");
    card.className = `field-card ${hasErr ? "has-error" : hasWarn ? "has-warning" : ""}`;

    const label = document.createElement("div");
    label.className = "field-label";
    let tagHtml = "";
    if (hasErr) tagHtml = '<span class="tag tag-err">Cần sửa</span>';
    else if (hasWarn) tagHtml = '<span class="tag tag-warn">Kiểm tra lại</span>';
    else if (!spec.on_paper_form) tagHtml = '<span class="tag tag-warn">Không có trên giấy</span>';

    label.innerHTML = `<span>${escapeHtml(spec.display_label)} ${spec.required ? '<span class="req-star">*</span>' : ''}</span>${tagHtml}`;
    card.appendChild(label);

    const val = item.record[spec.key] || "";
    let control;
    if (spec.field_type === "radio") {
      control = document.createElement("select");
      const emptyOpt = document.createElement("option");
      emptyOpt.value = "";
      emptyOpt.textContent = spec.required ? "-- Chọn bắt buộc --" : "-- Để trống --";
      control.appendChild(emptyOpt);
      for (const opt of spec.options) {
        const o = document.createElement("option");
        o.value = opt;
        o.textContent = opt;
        if (val === opt) o.selected = true;
        control.appendChild(o);
      }
    } else {
      control = document.createElement("input");
      control.type = "text";
      control.value = val;
      control.placeholder = spec.hint;
    }
    control.dataset.fieldKey = spec.key;
    control.addEventListener("input", () => {
      state.dirty = true;
      els.chkHumanConfirmed.checked = false;
      updateGateButtons();
    });
    control.addEventListener("change", () => {
      state.dirty = true;
      els.chkHumanConfirmed.checked = false;
      updateGateButtons();
    });
    card.appendChild(control);

    const hint = document.createElement("div");
    hint.className = "field-hint";
    hint.textContent = fieldIssues.length ? fieldIssues[0].message : spec.hint;
    card.appendChild(hint);

    els.formFieldsContainer.appendChild(card);
  }

  const valid = Boolean(item.validation?.is_valid_to_submit);
  els.validationBadge.textContent = valid ? "Đủ điều kiện gửi" : "Còn trường lỗi / thiếu";
  els.validationBadge.className = `status-badge ${valid ? "ok" : "bad"}`;
  updateGateButtons();
}

function collectFormRecord() {
  const rec = {};
  const controls = els.formFieldsContainer.querySelectorAll("[data-field-key]");
  for (const el of controls) {
    rec[el.dataset.fieldKey] = el.value.trim();
  }
  return rec;
}

function updateGateButtons() {
  const item = activeItem();
  const hasItem = Boolean(item);
  const itemHasImg = hasImage(item);
  els.btnSaveDraft.disabled = !hasItem;
  els.btnPreviewForm.disabled = !hasItem;
  els.btnDeleteItem.disabled = !hasItem;
  els.btnPasteJson.disabled = !hasItem;
  els.btnRunOcr.disabled = !hasItem || !itemHasImg;
  els.btnRotateLeft.disabled = !hasItem || !itemHasImg;
  els.btnRotateRight.disabled = !hasItem || !itemHasImg;

  const canSubmit =
    hasItem &&
    !state.dirty &&
    Boolean(item?.validation?.is_valid_to_submit) &&
    els.chkHumanConfirmed.checked;
  els.btnSubmitForm.disabled = !canSubmit;
}

async function saveActiveEdits() {
  const item = activeItem();
  if (!item) return null;
  const record = collectFormRecord();
  if (!isCloudMode()) {
    const data = await api(`/api/items/${item.id}`, {
      method: "PUT",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ record }),
    });
    replaceItem(data.item);
    state.dirty = false;
    renderActiveItem();
    renderQueue();
    return data.item;
  }
  item.record = { ...item.record, ...record };
  item.inferred_fields = [];
  item.uncertain_fields = [];
  item.last_error = "";
  revalidateCloudItem(item);
  persistCloudQueue();
  state.dirty = false;
  renderActiveItem();
  renderQueue();
  return item;
}

function replaceItem(updated) {
  const idx = state.items.findIndex((i) => i.id === updated.id);
  if (idx >= 0) state.items[idx] = updated;
  else state.items.push(updated);
}

async function runCloudOcrForItem(item) {
  const rawDataUrl = await UMTCloud.idbGetImage(item.id);
  if (!rawDataUrl) throw new Error("Không tìm thấy ảnh trong bộ nhớ trình duyệt.");
  const rotatedUrl = await UMTCloud.rotateDataUrl(rawDataUrl, item.rotation_deg || 0);
  const b64 = rotatedUrl.split(",")[1] || "";
  const s = state.meta.settings || {};
  let data;
  try {
    data = await api("/api/ocr", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        image_base64: b64,
        mime_type: "image/jpeg",
        api_key: state._cfApiKey || "",
        settings: s,
      }),
    });
  } catch (err) {
    const msg = String(err?.message || "").toLowerCase();
    if ((msg.includes("location") || msg.includes("not supported")) && state._cfApiKey) {
      data = await UMTCloud.directBrowserGeminiOcr(b64, "image/jpeg", state._cfApiKey, s, state.meta);
    } else {
      throw err;
    }
  }
  item.record = data.record;
  item.inferred_fields = data.inferred_fields || [];
  item.uncertain_fields = data.uncertain_fields || [];
  item.handwriting_notes = data.handwriting_notes || "";
  item.rotation_deg = ((item.rotation_deg || 0) + (data.detected_rotation_deg || 0)) % 360;
  item.extraction_source = "gemini_ocr";
  item.last_error = "";
  revalidateCloudItem(item);
  return item;
}

async function handleFilesUpload(fileList) {
  if (!fileList || !fileList.length) return;
  els.actionStatus.textContent = `Đang tải ${fileList.length} ảnh lên...`;
  if (!isCloudMode()) {
    const form = new FormData();
    for (const f of fileList) form.append("files", f);
    form.append("auto_ocr", els.chkAutoOcr.checked ? "true" : "false");

    try {
      const data = await api("/api/items/upload", { method: "POST", body: form });
      for (const item of data.created) state.items.push(item);
      if (data.created.length) {
        state.activeId = data.created[0].id;
        state.dirty = false;
        els.chkHumanConfirmed.checked = false;
      }
      renderQueue();
      renderActiveItem();
      els.actionStatus.textContent = `Đã thêm ${data.created.length} phiếu. Hãy đối chiếu ảnh và xác nhận trước khi gửi.`;
    } catch (err) {
      els.actionStatus.textContent = `Lỗi tải ảnh: ${err.message}`;
    }
    return;
  }

  try {
    const created = [];
    for (const file of fileList) {
      const id = (crypto.randomUUID ? crypto.randomUUID().replaceAll("-", "").slice(0, 12) : `${Date.now()}${Math.random().toString(16).slice(2, 6)}`);
      const dataUrl = await UMTCloud.fileToJpegDataUrl(file);
      await UMTCloud.idbPutImage(id, dataUrl);
      const item = {
        id,
        created_at: new Date().toISOString(),
        filename: file.name || "sheet.jpg",
        image_path: "",
        has_image: true,
        rotation_deg: 0,
        status: "pending_review",
        extraction_source: "manual",
        record: buildEmptyRecord(),
        inferred_fields: [],
        uncertain_fields: [],
        handwriting_notes: "",
        last_error: "",
        submitted_at: "",
      };
      if (els.chkAutoOcr.checked && state.meta.has_api_key) {
        try {
          await runCloudOcrForItem(item);
        } catch (ocrErr) {
          item.last_error = `Lỗi OCR: ${ocrErr.message}`;
        }
      }
      revalidateCloudItem(item);
      state.items.push(item);
      created.push(item);
    }
    persistCloudQueue();
    if (created.length) {
      state.activeId = created[0].id;
      state.dirty = false;
      els.chkHumanConfirmed.checked = false;
    }
    renderQueue();
    renderActiveItem();
    els.actionStatus.textContent = `Đã thêm ${created.length} phiếu trên trình duyệt. Hãy đối chiếu ảnh và xác nhận trước khi gửi.`;
  } catch (err) {
    els.actionStatus.textContent = `Lỗi tải ảnh: ${err.message}`;
  }
}

async function refreshHistoryCount() {
  if (!isCloudMode()) {
    const data = await api("/api/submissions");
    els.historyCount.textContent = String(data.submissions.length);
    return data.submissions;
  }
  const subs = UMTCloud.loadCfSubmissions().slice().reverse();
  els.historyCount.textContent = String(subs.length);
  return subs;
}

function escapeHtml(str) {
  return String(str || "")
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;");
}

async function init() {
  state.meta = await api("/api/meta");
  if (!isCloudMode()) {
    const listData = await api("/api/items");
    state.items = listData.items;
  } else {
    const cfSettings = UMTCloud.loadCfSettings(state.meta.settings);
    state._cfApiKey = (cfSettings.api_key || "").trim();
    delete cfSettings.api_key;
    state.meta.settings = cfSettings;
    state.meta.has_api_key = Boolean(state.meta.has_api_key || state._cfApiKey);
    state.items = UMTCloud.loadCfQueue().map((item) => revalidateCloudItem(item));
  }
  if (state.items.length) state.activeId = state.items[0].id;

  // Populate default province selector in settings modal
  const provSel = document.getElementById("setDefaultProvince");
  provSel.innerHTML = '<option value="">-- Không đặt mặc định --</option>';
  for (const p of state.meta.options.provinces) {
    const opt = document.createElement("option");
    opt.value = p;
    opt.textContent = p;
    provSel.appendChild(opt);
  }

  renderSessionHeader();
  renderQueue();
  renderActiveItem();
  await refreshHistoryCount();
}

// Event Listeners
els.btnUpload.addEventListener("click", () => els.fileInput.click());
els.fileInput.addEventListener("change", (e) => {
  handleFilesUpload(e.target.files);
  e.target.value = "";
});

els.uploadBox.addEventListener("dragover", (e) => {
  e.preventDefault();
  els.uploadBox.classList.add("dragover");
});
els.uploadBox.addEventListener("dragleave", () => els.uploadBox.classList.remove("dragover"));
els.uploadBox.addEventListener("drop", (e) => {
  e.preventDefault();
  els.uploadBox.classList.remove("dragover");
  handleFilesUpload(e.dataTransfer.files);
});

els.btnNewManual.addEventListener("click", async () => {
  if (!isCloudMode()) {
    const data = await api("/api/items/new-manual", { method: "POST" });
    state.items.push(data.item);
    state.activeId = data.item.id;
  } else {
    const id = (crypto.randomUUID ? crypto.randomUUID().replaceAll("-", "").slice(0, 12) : `${Date.now()}`);
    const item = revalidateCloudItem({
      id,
      created_at: new Date().toISOString(),
      filename: "Nhập thủ công / Dán JSON",
      image_path: "",
      has_image: false,
      rotation_deg: 0,
      status: "pending_review",
      extraction_source: "manual",
      record: buildEmptyRecord(),
      inferred_fields: [],
      uncertain_fields: [],
      handwriting_notes: "",
      last_error: "",
      submitted_at: "",
    });
    state.items.push(item);
    persistCloudQueue();
    state.activeId = item.id;
  }
  state.dirty = false;
  els.chkHumanConfirmed.checked = false;
  renderQueue();
  renderActiveItem();
});

async function rotateActiveItem(delta) {
  const item = activeItem();
  if (!item) return;
  if (!isCloudMode()) {
    const data = await api(`/api/items/${item.id}/rotate`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ delta }),
    });
    replaceItem(data.item);
    renderImageViewer(data.item);
  } else {
    item.rotation_deg = (((item.rotation_deg || 0) + delta) % 360 + 360) % 360;
    persistCloudQueue();
    await renderImageViewer(item);
  }
}

els.btnRotateLeft.addEventListener("click", () => rotateActiveItem(-90));
els.btnRotateRight.addEventListener("click", () => rotateActiveItem(90));

els.btnZoomIn.addEventListener("click", () => {
  state.zoom = Math.min(2.6, +(state.zoom + 0.2).toFixed(2));
  renderImageViewer(activeItem());
});
els.btnZoomOut.addEventListener("click", () => {
  state.zoom = Math.max(0.6, +(state.zoom - 0.2).toFixed(2));
  renderImageViewer(activeItem());
});

els.btnRunOcr.addEventListener("click", async () => {
  const item = activeItem();
  if (!item) return;
  if (!state.meta.has_api_key) {
    item.last_error = "Chưa có GEMINI_API_KEY nên chưa thể gọi AI đọc ảnh. Hãy nhập API Key trong hộp thoại vừa mở.";
    renderAlerts(item);
    els.alertsArea.scrollIntoView({ behavior: "smooth", block: "nearest" });
    openSettingsModal(true);
    return;
  }
  els.btnRunOcr.disabled = true;
  els.actionStatus.textContent = "Đang gọi AI Gemini đọc ảnh phiếu...";
  try {
    if (!isCloudMode()) {
      const data = await api(`/api/items/${item.id}/ocr`, { method: "POST" });
      replaceItem(data.item);
    } else {
      await runCloudOcrForItem(item);
      persistCloudQueue();
    }
    state.dirty = false;
    els.chkHumanConfirmed.checked = false;
    renderQueue();
    renderActiveItem();
    els.actionStatus.textContent = "Đã đọc xong! Vui lòng kiểm tra các ô đánh dấu vàng/đỏ trước khi gửi.";
  } catch (err) {
    item.last_error = `Lỗi OCR: ${err.message}`;
    if (isCloudMode()) persistCloudQueue();
    renderAlerts(item);
    els.alertsArea.scrollIntoView({ behavior: "smooth", block: "nearest" });
    els.actionStatus.textContent = `Lỗi OCR: ${err.message}`;
  } finally {
    updateGateButtons();
  }
});

els.chkHumanConfirmed.addEventListener("change", () => {
  if (state.dirty) {
    saveActiveEdits().catch((err) => {
      els.actionStatus.textContent = `Lỗi lưu: ${err.message}`;
    });
  } else {
    updateGateButtons();
  }
});

els.btnSaveDraft.addEventListener("click", async () => {
  try {
    await saveActiveEdits();
    els.actionStatus.textContent = "Đã lưu chỉnh sửa & kiểm tra lại hợp lệ.";
  } catch (err) {
    els.actionStatus.textContent = `Lỗi lưu: ${err.message}`;
  }
});

function openCloudSubmitHelper(item) {
  const wrap = document.getElementById("cloudCopyTable");
  const rows = state.meta.fields.map((spec) => {
    const val = item.record[spec.key] || "";
    const copyBtn = val
      ? `<button type="button" class="btn btn-sm btn-secondary" data-copy-val="${escapeHtml(val)}">Copy</button>`
      : `<span class="muted small">Trống</span>`;
    return `<tr>
      <td>${escapeHtml(spec.display_label)}</td>
      <td><strong>${escapeHtml(val || "—")}</strong></td>
      <td>${copyBtn}</td>
    </tr>`;
  }).join("");
  wrap.innerHTML = `<table><thead><tr><th>Trường MS Form</th><th>Giá trị đã kiểm tra</th><th>Sao chép</th></tr></thead><tbody>${rows}</tbody></table>`;
  wrap.querySelectorAll("[data-copy-val]").forEach((btn) => {
    btn.addEventListener("click", async () => {
      await navigator.clipboard.writeText(btn.dataset.copyVal);
      btn.textContent = "Đã copy ✓";
      setTimeout(() => { btn.textContent = "Copy"; }, 1200);
    });
  });
  document.getElementById("cloudOpenMsFormLink").href = state.meta.form_url;
  els.cloudSubmitModal.showModal();
}

els.btnPreviewForm.addEventListener("click", async () => {
  try {
    const item = state.dirty ? await saveActiveEdits() : activeItem();
    if (!item) return;
    els.btnPreviewForm.disabled = true;
    if (!isCloudMode()) {
      els.actionStatus.textContent = "Đang mở trình duyệt và điền thử lên Microsoft Form (KHÔNG bấm Submit)...";
      const data = await api(`/api/items/${item.id}/preview`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ headless: false, keep_open: true }),
      });
      replaceItem(data.item);
      renderQueue();
      renderActiveItem();
      els.actionStatus.textContent = `Đã điền thử trên ${data.browser_used} (chưa bấm Submit).`;
      openPreviewModal(data.item, data.browser_used, data.filled_fields);
    } else {
      let bridgeBrowser = "";
      let filledMap = null;
      if (await UMTCloud.checkLocalBridge()) {
        els.actionStatus.textContent = "Đã kết nối cầu nối cục bộ — đang điền thử lên Microsoft Form...";
        const bData = await api(`${UMTCloud.LOCAL_BRIDGE_URL}/api/bridge/preview`, {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ record: item.record, headless: false, keep_open: true }),
        });
        bridgeBrowser = bData.browser_used || "msedge";
        filledMap = bData.filled_fields || null;
      }
      item.status = "previewed";
      item.last_error = "";
      persistCloudQueue();
      renderQueue();
      renderActiveItem();
      els.actionStatus.textContent = bridgeBrowser
        ? `Đã điền thử qua cầu nối cục bộ (${bridgeBrowser}) — chưa bấm Submit.`
        : "Đã mở bản xem trước Microsoft Form (chỉnh sửa trực tiếp — không cho Submit).";
      openPreviewModal(item, bridgeBrowser, filledMap);
    }
  } catch (err) {
    const item = activeItem();
    if (item) {
      item.last_error = `Lỗi điền thử: ${err.message}`;
      renderAlerts(item);
    }
    els.actionStatus.textContent = `Lỗi điền thử: ${err.message}`;
  } finally {
    updateGateButtons();
  }
});

els.btnSubmitForm.addEventListener("click", async () => {
  const item = activeItem();
  if (!item || !els.chkHumanConfirmed.checked) return;
  const student = item.record.student_name || "(Chưa rõ tên)";
  if (!isCloudMode()) {
    if (!confirm(`Xác nhận gửi thông tin thí sinh "${student}" lên Microsoft Form chính thức?`)) {
      return;
    }
    els.btnSubmitForm.disabled = true;
    els.actionStatus.textContent = "Đang mở trình duyệt, điền form và gửi...";
    try {
      const data = await api(`/api/items/${item.id}/submit`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ confirmed_by_user: true, headless: false }),
      });
      replaceItem(data.item);
      els.chkHumanConfirmed.checked = false;
      renderQueue();
      renderActiveItem();
      await refreshHistoryCount();
      els.actionStatus.textContent = `Đã gửi thành công! (${data.confirmation_text})`;
    } catch (err) {
      els.actionStatus.textContent = `Gửi thất bại: ${err.message}`;
      updateGateButtons();
    }
    return;
  }

  // Cloudflare mode: use local Playwright bridge if running, otherwise show copy helper modal
  if (await UMTCloud.checkLocalBridge()) {
    if (!confirm(`Xác nhận gửi thông tin thí sinh "${student}" lên Microsoft Form qua cầu nối cục bộ?`)) {
      return;
    }
    els.btnSubmitForm.disabled = true;
    els.actionStatus.textContent = "Đang gửi qua cầu nối Playwright cục bộ...";
    try {
      const bData = await api(`${UMTCloud.LOCAL_BRIDGE_URL}/api/bridge/submit`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ record: item.record, confirmed_by_user: true, headless: false }),
      });
      item.status = "submitted";
      item.submitted_at = new Date().toISOString();
      UMTCloud.appendCfSubmission({ submitted_at: item.submitted_at, item_id: item.id, record: item.record });
      persistCloudQueue();
      els.chkHumanConfirmed.checked = false;
      renderQueue();
      renderActiveItem();
      await refreshHistoryCount();
      els.actionStatus.textContent = `Đã gửi thành công qua cầu nối cục bộ! (${bData.confirmation_text})`;
    } catch (err) {
      els.actionStatus.textContent = `Gửi thất bại: ${err.message}`;
      updateGateButtons();
    }
  } else {
    openCloudSubmitHelper(item);
  }
});

document.getElementById("btnCloudMarkSubmitted").addEventListener("click", async () => {
  const item = activeItem();
  if (!item) return;
  item.status = "submitted";
  item.submitted_at = new Date().toISOString();
  UMTCloud.appendCfSubmission({ submitted_at: item.submitted_at, item_id: item.id, record: item.record });
  persistCloudQueue();
  els.chkHumanConfirmed.checked = false;
  els.cloudSubmitModal.close();
  renderQueue();
  renderActiveItem();
  await refreshHistoryCount();
  els.actionStatus.textContent = "Đã ghi nhận phiếu vào lịch sử trình duyệt.";
});

els.btnDeleteItem.addEventListener("click", async () => {
  const item = activeItem();
  if (!item || !confirm("Xóa phiếu này khỏi danh sách chờ?")) return;
  if (!isCloudMode()) {
    await api(`/api/items/${item.id}`, { method: "DELETE" });
  } else {
    await UMTCloud.idbDeleteImage(item.id).catch(() => {});
  }
  state.items = state.items.filter((i) => i.id !== item.id);
  if (isCloudMode()) persistCloudQueue();
  state.activeId = state.items.length ? state.items[0].id : null;
  state.dirty = false;
  els.chkHumanConfirmed.checked = false;
  renderQueue();
  renderActiveItem();
});

els.btnPasteJson.addEventListener("click", () => {
  document.getElementById("jsonInputArea").value = "";
  els.jsonModal.showModal();
});

document.getElementById("btnApplyJson").addEventListener("click", async () => {
  const item = activeItem();
  if (!item) return;
  const raw = document.getElementById("jsonInputArea").value;
  try {
    if (!isCloudMode()) {
      const data = await api(`/api/items/${item.id}/import-json`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ raw_json: raw }),
      });
      replaceItem(data.item);
    } else {
      const data = await api("/api/normalize-json", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ raw_json: raw, settings: state.meta.settings }),
      });
      item.record = data.record;
      item.inferred_fields = data.inferred_fields || [];
      item.uncertain_fields = data.uncertain_fields || [];
      if (data.handwriting_notes) item.handwriting_notes = data.handwriting_notes;
      item.extraction_source = "json_import";
      item.last_error = "";
      revalidateCloudItem(item);
      persistCloudQueue();
    }
    state.dirty = false;
    els.chkHumanConfirmed.checked = false;
    els.jsonModal.close();
    renderQueue();
    renderActiveItem();
    els.actionStatus.textContent = "Đã áp dụng JSON. Hãy kiểm tra lại thông tin trước khi gửi.";
  } catch (err) {
    alert(err.message);
  }
});

els.btnSettings.addEventListener("click", () => openSettingsModal(false));

document.getElementById("btnSaveSettings").addEventListener("click", async () => {
  const payload = {
    ctv_name: document.getElementById("setCtvName").value,
    default_entry_date: document.getElementById("setDefaultDate").value,
    default_province: document.getElementById("setDefaultProvince").value,
    gemini_model: document.getElementById("setModel").value,
    browser_channel: document.getElementById("setBrowser").value,
  };
  const keyVal = document.getElementById("setApiKey").value.trim();
  if (!isCloudMode()) {
    if (keyVal) payload.gemini_api_key = keyVal;
    const data = await api("/api/settings", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    });
    state.meta.settings = data.settings;
    state.meta.has_api_key = data.has_api_key;
  } else {
    if (keyVal) state._cfApiKey = keyVal;
    UMTCloud.saveCfSettings({ ...payload, api_key: state._cfApiKey || "" });
    state.meta.settings = payload;
    state.meta.has_api_key = Boolean(state.meta.has_api_key || state._cfApiKey);
  }
  renderSessionHeader();
  renderActiveItem();
  els.settingsModal.close();
});

document.getElementById("btnExportCsv").addEventListener("click", (e) => {
  if (!isCloudMode()) return;
  e.preventDefault();
  const blob = UMTCloud.buildCsvBlob(UMTCloud.loadCfSubmissions(), state.meta);
  const url = URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url;
  a.download = "umt_submissions.csv";
  a.click();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
});

els.btnHistory.addEventListener("click", async () => {
  const subs = await refreshHistoryCount();
  const wrap = document.getElementById("historyTableWrap");
  if (!subs.length) {
    wrap.innerHTML = '<p class="muted">Chưa có phiếu nào được gửi từ tool.</p>';
  } else {
    const rows = subs.map((s) => {
      const r = s.record || {};
      return `<tr>
        <td>${escapeHtml(s.submitted_at)}</td>
        <td>${escapeHtml(r.student_name)}</td>
        <td>${escapeHtml(r.phone)}</td>
        <td>${escapeHtml(r.high_school)}</td>
        <td>${escapeHtml(r.province)}</td>
        <td>${escapeHtml(r.major_1)}</td>
        <td>${escapeHtml(r.scholarship)}</td>
        <td>${escapeHtml(r.ctv_name)}</td>
      </tr>`;
    }).join("");
    wrap.innerHTML = `<table>
      <thead><tr>
        <th>Thời gian</th><th>Họ tên thí sinh</th><th>SĐT</th>
        <th>Trường THPT</th><th>Tỉnh/TP</th><th>Ngành 1</th><th>Học bổng</th><th>CTV</th>
      </tr></thead>
      <tbody>${rows}</tbody>
    </table>`;
  }
  els.historyModal.showModal();
});

document.querySelectorAll("[data-close-modal]").forEach((btn) => {
  btn.addEventListener("click", () => {
    document.getElementById(btn.dataset.closeModal).close();
  });
});

window.addEventListener("message", (event) => {
  const msg = event.data;
  if (!msg) return;
  if (msg.type === "umt-preview-saved" && event.origin === window.location.origin && msg.item) {
    replaceItem(msg.item);
    if (msg.item.id === state.activeId) {
      state.dirty = false;
      els.chkHumanConfirmed.checked = false;
      renderQueue();
      renderActiveItem();
      if (els.previewModal.open) {
        renderPreviewFieldsTable(msg.item);
      }
    }
  } else if (msg.type === "umt-preview-saved-local" && isCloudMode() && msg.record) {
    const item = activeItem();
    if (!item) return;
    item.record = { ...item.record, ...msg.record };
    item.inferred_fields = [];
    item.uncertain_fields = [];
    revalidateCloudItem(item);
    persistCloudQueue();
    state.dirty = false;
    els.chkHumanConfirmed.checked = false;
    renderQueue();
    renderActiveItem();
    if (els.previewModal.open) {
      renderPreviewFieldsTable(item);
    }
  }
});

init().catch((err) => {
  alert(`Không thể khởi tạo giao diện: ${err.message}`);
});
