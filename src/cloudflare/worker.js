import { DurableObject } from "cloudflare:workers";

/**
 * Stateless Cloudflare Worker backend for UMT Admission Auto-Entry Tool.
 * - Serves static UI assets via env.ASSETS
 * - Provides /api/meta, /api/ocr (Gemini Interactions API with store=false,
 *   routed via US-West Durable Object to avoid HKG edge geo-blocks),
 *   and /api/normalize-json
 * - Stores ZERO student PII on Cloudflare servers.
 */

export class GeminiProxyDO extends DurableObject {
  async fetch(request) {
    const body = await request.text();
    const apiKey = request.headers.get("x-goog-api-key") || "";
    const resp = await fetch("https://generativelanguage.googleapis.com/v1beta/interactions", {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
        "x-goog-api-key": apiKey,
      },
      body,
    });
    return new Response(resp.body, {
      status: resp.status,
      headers: {
        "Content-Type": resp.headers.get("Content-Type") || "application/json",
      },
    });
  }
}

const MS_FORM_URL =
  "https://forms.cloud.microsoft/pages/responsepage.aspx?id=V44qZCYzFU-Q7LD4cLpTLBaIHPqpx3ROsI7lDq5vxCxUQUNVWDIyQ1BJMjcyUFhINFM5WDFSMzNTMi4u&route=shorturl";
const MS_FORM_TITLE = "FORM NHẬP LIỆU TRƯỜNG NGUỒN NĂM 2027";

const GENDERS = ["Nam", "Nữ"];
const PROVINCES = [
  "TP. HCM",
  "Đắk Lắk",
  "Đồng Nai",
  "Khánh Hòa",
  "Long An",
  "Phú Yên",
  "Tây Ninh",
  "Khác",
];
const MAJORS = [
  "Công nghệ thông tin",
  "Khoa học máy tính",
  "An ninh mạng",
  "Truyền thông đa phương tiện",
  "Thiết kế đồ họa",
  "Quản lý thể dục thể thao",
  "Marketing",
  "Quản trị kinh doanh",
  "Kinh doanh quốc tế",
  "Logistics và Quản lý chuỗi cung ứng",
];
const SCHOLARSHIPS = [
  "Global",
  "Unique",
  "Liberal",
  "Future",
  "Sinh viên sáng lập",
];

const FORM_FIELDS = [
  { number: 1, key: "entry_date", ms_title: "1. NGÀY NHẬP LIỆU", display_label: "1. Ngày nhập liệu", required: true, field_type: "text", hint: "Định dạng ngày/tháng/năm, ví dụ: 26/11/2026", options: [], on_paper_form: false },
  { number: 2, key: "ctv_name", ms_title: "2.TÊN CTV NHẬP LIỆU", display_label: "2. Tên CTV nhập liệu", required: true, field_type: "text", hint: "Họ tên đầy đủ có dấu, ví dụ: Nguyễn Thị Trúc", options: [], on_paper_form: false },
  { number: 3, key: "student_name", ms_title: "3.HỌ TÊN THÍ SINH", display_label: "3. Họ tên thí sinh", required: true, field_type: "text", hint: "Tiếng Việt có dấu, không viết in hoa toàn bộ, ví dụ: Phạm Văn Anh", options: [], on_paper_form: true },
  { number: 4, key: "dob", ms_title: "4.NGÀY SINH", display_label: "4. Ngày sinh", required: false, field_type: "text", hint: "Ngày/Tháng/Năm, ví dụ: 19/10/2009", options: [], on_paper_form: true },
  { number: 5, key: "cccd", ms_title: "5.SỐ CĂN CƯỚC CÔNG DÂN", display_label: "5. Số CCCD", required: false, field_type: "text", hint: "Đủ 12 số nếu có, ví dụ: 040308002264", options: [], on_paper_form: true },
  { number: 6, key: "gender", ms_title: "6.GIỚI TÍNH", display_label: "6. Giới tính", required: false, field_type: "radio", hint: "Chọn Nam hoặc Nữ", options: GENDERS, on_paper_form: true },
  { number: 7, key: "phone", ms_title: "7.SỐ ĐIỆN THOẠI", display_label: "7. Số điện thoại", required: true, field_type: "text", hint: "Đầy đủ 10 số, ví dụ: 0900000123", options: [], on_paper_form: true },
  { number: 8, key: "email", ms_title: "8.EMAIL", display_label: "8. Email", required: false, field_type: "text", hint: "Email thí sinh (để trống nếu không ghi)", options: [], on_paper_form: true },
  { number: 9, key: "high_school", ms_title: "9.TÊN TRƯỜNG THPT", display_label: "9. Tên trường THPT", required: true, field_type: "text", hint: "Ví dụ: THPT Võ Văn Kiệt / THCS-THPT Hoa Sen / TT GDTX & GDNN TP. Thủ Đức", options: [], on_paper_form: true },
  { number: 10, key: "province", ms_title: "10.TỈNH/THÀNH PHỐ TRƯỜNG THPT", display_label: "10. Tỉnh/Thành phố trường THPT", required: true, field_type: "radio", hint: "Chọn tỉnh/thành phố của trường THPT", options: PROVINCES, on_paper_form: false },
  { number: 11, key: "class_name", ms_title: "11.LỚP", display_label: "11. Lớp", required: false, field_type: "text", hint: "Ví dụ: 12A2, 12A8", options: [], on_paper_form: true },
  { number: 12, key: "major_1", ms_title: "12.NGÀNH DỰ TUYỂN THỨ NHẤT", display_label: "12. Ngành dự tuyển thứ nhất", required: true, field_type: "radio", hint: "Chọn 1 ngành ưu tiên đầu tiên", options: MAJORS, on_paper_form: true },
  { number: 13, key: "major_2", ms_title: "13.NGÀNH DỰ TUYỂN THỨ HAI", display_label: "13. Ngành dự tuyển thứ hai", required: false, field_type: "radio", hint: "Tùy chọn (nếu thí sinh chọn từ 2 ngành)", options: MAJORS, on_paper_form: true },
  { number: 14, key: "major_3", ms_title: "14.NGÀNH DỰ TUYỂN THỨ BA", display_label: "14. Ngành dự tuyển thứ ba", required: false, field_type: "radio", hint: "Tùy chọn (nếu thí sinh chọn từ 3 ngành)", options: MAJORS, on_paper_form: true },
  { number: 15, key: "scholarship", ms_title: "15.LOẠI HỌC BỔNG DỰ TUYỂN", display_label: "15. Loại học bổng dự tuyển", required: false, field_type: "radio", hint: "Global / Unique / Liberal / Future / Sinh viên sáng lập", options: SCHOLARSHIPS, on_paper_form: true },
];

const PAPER_SCHEMA = {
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

const SCHOOL_PREFIXES = [
  "TH-THCS-THPT",
  "THCS-THPT",
  "THPT",
  "THCS",
  "TT GDTX",
  "TT GDNN",
  "TRUNG TÂM GDTX",
  "TRUNG TÂM GDNN",
];

const PROVINCE_ALIASES = {
  hcm: "TP. HCM",
  "tp hcm": "TP. HCM",
  "tp.hcm": "TP. HCM",
  "tp. hcm": "TP. HCM",
  tphcm: "TP. HCM",
  "ho chi minh": "TP. HCM",
  "tp ho chi minh": "TP. HCM",
  "thanh pho ho chi minh": "TP. HCM",
  "sai gon": "TP. HCM",
  "dak lak": "Đắk Lắk",
  daklak: "Đắk Lắk",
  "dong nai": "Đồng Nai",
  "khanh hoa": "Khánh Hòa",
  "long an": "Long An",
  "phu yen": "Phú Yên",
  "tay ninh": "Tây Ninh",
  khac: "Khác",
};

const FALLBACK_MODELS = [
  "gemini-4-hydrogen",
  "gemini-3.5-flash-lite",
  "gemini-3.1-flash-lite",
];

const FALLBACK_MARKERS = [
  "503",
  "429",
  "404",
  "service_unavailable",
  "unavailable",
  "high demand",
  "overloaded",
  "resource_exhausted",
  "too_many_requests",
  "rate limit",
  "not_found",
  "no longer available",
  "timeout",
  "timed out",
];

function todayVnStr() {
  const parts = new Intl.DateTimeFormat("en-GB", {
    timeZone: "Asia/Ho_Chi_Minh",
    day: "2-digit",
    month: "2-digit",
    year: "numeric",
  }).formatToParts(new Date());
  const map = Object.fromEntries(parts.map((p) => [p.type, p.value]));
  return `${map.day}/${map.month}/${map.year}`;
}

function nfc(val) {
  return String(val || "").normalize("NFC").replace(/\s+/g, " ").trim();
}

function stripAccents(val) {
  return nfc(val)
    .replace(/đ/g, "d")
    .replace(/Đ/g, "D")
    .normalize("NFKD")
    .replace(/[\u0300-\u036f]/g, "")
    .toLowerCase()
    .replace(/[^a-z0-9]+/g, " ")
    .trim();
}

function normalizeVietnameseName(val) {
  const cleaned = nfc(val);
  if (!cleaned) return "";
  return cleaned
    .split(" ")
    .map((tok) =>
      tok
        .split("-")
        .map((p) => (p ? p[0].toUpperCase() + p.slice(1).toLowerCase() : ""))
        .join("-")
    )
    .join(" ");
}

function normalizeDate(val) {
  const cleaned = nfc(val);
  if (!cleaned) return "";
  const m = cleaned.match(/^(\d{1,2})\s*[/\-.\s]\s*(\d{1,2})\s*[/\-.\s]\s*(\d{4})$/);
  if (!m) return cleaned;
  return `${m[1].padStart(2, "0")}/${m[2].padStart(2, "0")}/${m[3]}`;
}

function normalizePhone(val) {
  const cleaned = nfc(val);
  if (!cleaned) return "";
  let digits = cleaned.replace(/[^\d+]/g, "");
  if (digits.startsWith("+84") && digits.length === 12) digits = "0" + digits.slice(3);
  else if (digits.startsWith("84") && digits.length === 11) digits = "0" + digits.slice(2);
  return digits.replace(/\D/g, "");
}

function normalizeCccd(val) {
  return nfc(val).replace(/\D/g, "");
}

function normalizeEmail(val) {
  return nfc(val).replace(/\s+/g, "").toLowerCase();
}

function normalizeClassName(val) {
  return nfc(val).replace(/\s+/g, "").toUpperCase();
}

function formatSchoolCore(core) {
  if (!core) return "";
  if (core === core.toUpperCase() && core !== core.toLowerCase()) {
    return normalizeVietnameseName(core);
  }
  return core
    .split(" ")
    .map((tok) => (tok && tok[0] === tok[0].toLowerCase() && tok[0] !== tok[0].toUpperCase()
      ? tok[0].toUpperCase() + tok.slice(1).toLowerCase()
      : tok))
    .join(" ");
}

function normalizeHighSchool(val) {
  const cleaned = nfc(val);
  if (!cleaned) return { value: "", inferred: false };
  const stripped = cleaned.replace(/^(?:trường|truong)\s+/i, "").trim();
  const upper = stripped.toUpperCase();
  for (const prefix of SCHOOL_PREFIXES) {
    if (upper.startsWith(prefix + " ") || upper === prefix) {
      const rest = stripped.slice(prefix.length).trim();
      return { value: `${prefix} ${formatSchoolCore(rest)}`.trim(), inferred: false };
    }
    if (upper.startsWith(prefix) && stripped.length > prefix.length && /[a-zA-ZÀ-ỹ]/.test(stripped[prefix.length])) {
      const rest = stripped.slice(prefix.length).trim();
      return { value: `${prefix} ${formatSchoolCore(rest)}`.trim(), inferred: false };
    }
  }
  return { value: `THPT ${formatSchoolCore(stripped)}`.trim(), inferred: true };
}

function matchOption(val, validOptions, aliases = null) {
  const cleaned = nfc(val);
  if (!cleaned) return "";
  if (validOptions.includes(cleaned)) return cleaned;
  const folded = stripAccents(cleaned);
  if (aliases && folded in aliases && validOptions.includes(aliases[folded])) {
    return aliases[folded];
  }
  for (const opt of validOptions) {
    if (stripAccents(opt) === folded) return opt;
  }
  return cleaned;
}

function normalizeRecord(record, settings = {}, options = {}) {
  const { applyDefaults = true, inferSchoolPrefix = true, rawSchoolText = null } = options;
  const inferred = [];

  let entry_date = normalizeDate(record.entry_date);
  if (!entry_date && applyDefaults) {
    entry_date = settings.default_entry_date ? normalizeDate(settings.default_entry_date) : todayVnStr();
    inferred.push("entry_date");
  }

  const ctvRaw = nfc(record.ctv_name);
  let ctv_name = ctvRaw && ctvRaw === ctvRaw.toUpperCase() && ctvRaw !== ctvRaw.toLowerCase()
    ? normalizeVietnameseName(ctvRaw)
    : ctvRaw;
  if (!ctv_name && applyDefaults && settings.ctv_name) {
    const sCtv = nfc(settings.ctv_name);
    ctv_name = sCtv === sCtv.toUpperCase() && sCtv !== sCtv.toLowerCase()
      ? normalizeVietnameseName(sCtv)
      : sCtv;
    inferred.push("ctv_name");
  }

  const schoolSrc = rawSchoolText !== null ? rawSchoolText : record.high_school;
  let high_school = nfc(schoolSrc);
  if (inferSchoolPrefix) {
    const res = normalizeHighSchool(schoolSrc);
    high_school = res.value;
    if (res.inferred && high_school) inferred.push("high_school");
  }

  let province = matchOption(record.province, PROVINCES, PROVINCE_ALIASES);
  if (!province && applyDefaults && settings.default_province) {
    province = matchOption(settings.default_province, PROVINCES, PROVINCE_ALIASES);
    if (province) inferred.push("province");
  }

  return {
    record: {
      entry_date,
      ctv_name,
      student_name: normalizeVietnameseName(record.student_name),
      dob: normalizeDate(record.dob),
      cccd: normalizeCccd(record.cccd),
      gender: matchOption(record.gender, GENDERS),
      phone: normalizePhone(record.phone),
      email: normalizeEmail(record.email),
      high_school,
      province,
      class_name: normalizeClassName(record.class_name),
      major_1: matchOption(record.major_1, MAJORS),
      major_2: matchOption(record.major_2, MAJORS),
      major_3: matchOption(record.major_3, MAJORS),
      scholarship: matchOption(record.scholarship, SCHOLARSHIPS),
    },
    inferred,
  };
}

function payloadToRecord(payload, settings = {}) {
  const majors = [];
  for (const item of payload.checked_majors || []) {
    const matched = matchOption(item, MAJORS);
    if (matched && !majors.includes(matched)) majors.push(matched);
  }
  const notesParts = [];
  if (payload.handwriting_notes && String(payload.handwriting_notes).trim()) {
    notesParts.push(String(payload.handwriting_notes).trim());
  }
  if (majors.length > 3) {
    notesParts.push(`Phiếu tích ${majors.length} ngành (${majors.join(", ")}). Microsoft Form chỉ nhận tối đa 3 nguyện vọng — vui lòng kiểm tra lại thứ tự.`);
  } else if (majors.length > 1) {
    notesParts.push("Phiếu tích nhiều ngành — vui lòng kiểm tra lại thứ tự Ngành 1 / 2 / 3.");
  }

  let province = matchOption(payload.suggested_province, PROVINCES, PROVINCE_ALIASES);
  let provinceInferred = Boolean(province);
  if (!province && settings.default_province) {
    province = matchOption(settings.default_province, PROVINCES, PROVINCE_ALIASES);
    provinceInferred = Boolean(province);
  }

  const draft = {
    entry_date: settings.default_entry_date ? normalizeDate(settings.default_entry_date) : todayVnStr(),
    ctv_name: settings.ctv_name || "",
    student_name: payload.student_name || "",
    dob: payload.dob || "",
    cccd: payload.cccd || "",
    gender: payload.gender || "",
    phone: payload.phone || "",
    email: payload.email || "",
    high_school: payload.raw_school_text || "",
    province,
    class_name: payload.class_name || "",
    major_1: majors[0] || "",
    major_2: majors[1] || "",
    major_3: majors[2] || "",
    scholarship: payload.scholarship || "",
  };

  const { record, inferred } = normalizeRecord(draft, settings, {
    applyDefaults: true,
    inferSchoolPrefix: true,
    rawSchoolText: payload.raw_school_text || "",
  });
  if (!inferred.includes("entry_date")) inferred.push("entry_date");
  if (provinceInferred && !inferred.includes("province")) inferred.push("province");

  return {
    record,
    inferred_fields: [...new Set(inferred)],
    uncertain_fields: Array.isArray(payload.uncertain_fields) ? payload.uncertain_fields : [],
    detected_rotation_deg: Number(payload.detected_rotation_deg || 0),
    handwriting_notes: notesParts.join(" | "),
  };
}

function buildOcrPrompt() {
  return `Hãy trích xuất toàn bộ dữ liệu từ ảnh chụp phiếu đăng ký tuyển sinh UMT này.
Quy tắc đọc chính xác:
1. Xác định detected_rotation_deg (0, 90, 180 hoặc 270) là góc cần xoay theo chiều kim đồng hồ để đọc xuôi.
2. student_name: họ tên tiếng Việt có dấu, Title Case (không IN HOA toàn bộ).
3. dob: dd/mm/yyyy; cccd: giữ số nếu có; gender: Nam hoặc Nữ theo ô tick.
4. phone: đọc thật kỹ 10 chữ số; nếu mờ đưa "phone" vào uncertain_fields.
5. raw_school_text: nguyên văn tên trường THPT học sinh viết.
6. suggested_province: gợi ý từ [${PROVINCES.join(", ")}] nếu biết chắc, không chắc để trống.
7. class_name: lớp (vd 12A8).
8. checked_majors: kiểm tra TẤT CẢ 10 ô ngành [${MAJORS.join(", ")}], chỉ lấy ô có dấu tick rõ.
9. scholarship: từ [${SCHOLARSHIPS.join(", ")}] (LIBERAL->Liberal, UNIQUE->Unique, GLOBAL->Global).
10. Bỏ qua tờ giấy note rời nằm bên cạnh không phải phiếu chính.`;
}

function extractInteractionText(respJson) {
  const steps = Array.isArray(respJson?.steps) ? respJson.steps : [];
  const texts = [];
  for (const step of steps) {
    if (step?.type === "model_output" && Array.isArray(step.content)) {
      for (const part of step.content) {
        if (part?.type === "text" && part.text) texts.push(part.text);
      }
    }
  }
  if (texts.length) return texts.join("");
  if (Array.isArray(respJson?.outputs) && respJson.outputs.length) {
    const last = respJson.outputs[respJson.outputs.length - 1];
    if (last?.text) return last.text;
  }
  return "";
}

function jsonResponse(obj, status = 200) {
  return new Response(JSON.stringify(obj), {
    status,
    headers: {
      "Content-Type": "application/json; charset=utf-8",
      "Cache-Control": "no-store",
    },
  });
}

async function postGeminiInteraction(env, apiKey, payloadObj, signal) {
  const bodyStr = JSON.stringify(payloadObj);
  if (env && env.GEMINI_PROXY_DO) {
    const id = env.GEMINI_PROXY_DO.idFromName("gemini-wnam-proxy-v1");
    const stub = env.GEMINI_PROXY_DO.get(id, { locationHint: "wnam" });
    return await stub.fetch("https://gemini-proxy.internal/v1beta/interactions", {
      method: "POST",
      signal,
      headers: {
        "Content-Type": "application/json",
        "x-goog-api-key": apiKey,
      },
      body: bodyStr,
    });
  }
  return await fetch("https://generativelanguage.googleapis.com/v1beta/interactions", {
    method: "POST",
    signal,
    headers: {
      "Content-Type": "application/json",
      "x-goog-api-key": apiKey,
    },
    body: bodyStr,
  });
}

async function handleOcr(request, env) {
  const body = await request.json().catch(() => null);
  if (!body || !body.image_base64) {
    return jsonResponse({ detail: "Thiếu dữ liệu ảnh (image_base64)." }, 400);
  }
  const apiKey = String(body.api_key || env.GEMINI_API_KEY || "").trim();
  if (!apiKey) {
    return jsonResponse(
      { detail: "Chưa cấu hình GEMINI_API_KEY. Hãy nhập API key trong Cài đặt phiên & API." },
      400
    );
  }

  const settings = body.settings || {};
  const primaryModel = String(settings.gemini_model || "gemini-4-hydrogen").trim() || "gemini-4-hydrogen";
  const candidates = [primaryModel, ...FALLBACK_MODELS.filter((m) => m !== primaryModel)];

  let lastError = "Không thể gọi Gemini API.";
  let rawText = "";
  let modelUsed = primaryModel;

  for (const candidate of candidates) {
    const controller = new AbortController();
    const timer = setTimeout(() => controller.abort("timeout"), 30000);
    try {
      const resp = await postGeminiInteraction(
        env,
        apiKey,
        {
          model: candidate,
          system_instruction:
            "Bạn là chuyên gia nhập liệu tuyển sinh UMT tại Việt Nam. Tuyệt đối không bịa dữ liệu: ô nào trống hoặc quá mờ hãy để trống và đưa vào uncertain_fields.",
          input: [
            { type: "text", text: buildOcrPrompt() },
            {
              type: "image",
              data: body.image_base64,
              mime_type: body.mime_type || "image/jpeg",
            },
          ],
          response_format: {
            type: "text",
            mime_type: "application/json",
            schema: PAPER_SCHEMA,
          },
          store: false,
        },
        controller.signal
      );
      clearTimeout(timer);
      const data = await resp.json().catch(() => ({}));
      if (!resp.ok) {
        const msg = data?.error?.message || JSON.stringify(data) || `HTTP ${resp.status}`;
        lastError = `Error code: ${resp.status} - ${msg}`;
        const lower = `${resp.status} ${msg}`.toLowerCase();
        if (FALLBACK_MARKERS.some((m) => lower.includes(m))) continue;
        return jsonResponse({ detail: lastError }, 400);
      }
      rawText = extractInteractionText(data);
      if (!rawText) {
        lastError = "Gemini API không trả về nội dung JSON.";
        continue;
      }
      modelUsed = candidate;
      break;
    } catch (err) {
      clearTimeout(timer);
      lastError = String(err?.message || err);
      continue;
    }
  }

  if (!rawText) {
    return jsonResponse({ detail: lastError }, 400);
  }

  let parsedPayload;
  try {
    parsedPayload = JSON.parse(rawText);
  } catch {
    const match = rawText.match(/\{[\s\S]*\}/);
    if (!match) return jsonResponse({ detail: "JSON trả về không hợp lệ." }, 400);
    parsedPayload = JSON.parse(match[0]);
  }

  const out = payloadToRecord(parsedPayload, settings);
  if (modelUsed !== primaryModel) {
    out.handwriting_notes = `[Đã tự động chuyển sang model dự phòng: ${modelUsed}] ${out.handwriting_notes}`.trim();
  }
  out.model_used = modelUsed;
  return jsonResponse(out);
}

async function handleNormalizeJson(request) {
  const body = await request.json().catch(() => null);
  if (!body || !body.raw_json) {
    return jsonResponse({ detail: "Thiếu chuỗi JSON." }, 400);
  }
  const settings = body.settings || {};
  let data;
  try {
    data = typeof body.raw_json === "string" ? JSON.parse(body.raw_json) : body.raw_json;
  } catch (err) {
    return jsonResponse({ detail: `JSON không hợp lệ: ${err.message}` }, 400);
  }
  if ("checked_majors" in data || "raw_school_text" in data) {
    return jsonResponse(payloadToRecord(data, settings));
  }
  const res = normalizeRecord(data, settings, { applyDefaults: true, inferSchoolPrefix: true });
  return jsonResponse({
    record: res.record,
    inferred_fields: res.inferred,
    uncertain_fields: [],
    handwriting_notes: "",
  });
}

export default {
  async fetch(request, env) {
    const url = new URL(request.url);
    if (url.pathname === "/api/meta" && request.method === "GET") {
      return jsonResponse({
        mode: "cloudflare",
        form_title: MS_FORM_TITLE,
        form_url: MS_FORM_URL,
        today_vn: todayVnStr(),
        has_api_key: Boolean(env.GEMINI_API_KEY),
        settings: {
          ctv_name: "",
          default_entry_date: "",
          default_province: "",
          gemini_model: "gemini-4-hydrogen",
          browser_channel: "auto",
        },
        fields: FORM_FIELDS,
        options: {
          genders: GENDERS,
          provinces: PROVINCES,
          majors: MAJORS,
          scholarships: SCHOLARSHIPS,
        },
      });
    }
    if (url.pathname === "/api/ocr" && request.method === "POST") {
      return handleOcr(request, env);
    }
    if (url.pathname === "/api/normalize-json" && request.method === "POST") {
      return handleNormalizeJson(request);
    }
    return env.ASSETS.fetch(request);
  },
};
