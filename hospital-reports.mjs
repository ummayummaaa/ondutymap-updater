// worker/engine-core.js
function validDate(s) {
  if (typeof s !== "string" || !/^20\d\d-\d\d-\d\d$/.test(s)) return false;
  const ms = Date.parse(s + "T12:00:00Z");
  return Number.isFinite(ms) && new Date(ms).toISOString().slice(0, 10) === s;
}
function dayOffset(date, days) {
  return new Date(Date.parse(date + "T12:00:00Z") + days * 864e5).toISOString().slice(0, 10);
}
var athensParts = new Intl.DateTimeFormat("en-CA", { timeZone: "Europe/Athens", year: "numeric", month: "2-digit", day: "2-digit", hour: "2-digit", minute: "2-digit", hourCycle: "h23" });
function localParts(now = /* @__PURE__ */ new Date()) {
  const p = Object.fromEntries(athensParts.formatToParts(now).map((x) => [x.type, x.value]));
  return { date: `${p.year}-${p.month}-${p.day}`, time: `${p.hour}:${p.minute}` };
}
function localInstant(date, time) {
  const target = Date.parse(date + "T" + time + ":00Z");
  let value = target;
  for (let i = 0; i < 4; i++) {
    const p = localParts(new Date(value));
    const delta = target - Date.parse(p.date + "T" + p.time + ":00Z");
    if (!delta) return new Date(value).toISOString();
    value += delta;
  }
  throw new Error("Ambiguous local time");
}
function interval(date, start, end, next = false) {
  return { start: localInstant(date, start), end: localInstant(next || end <= start ? dayOffset(date, 1) : date, end) };
}

// worker/hospital-report-plans.js
var thriasioSource = "https://thriassio-hosp.gr/programma-efhmeriwn/";
var annualHospitalPlans = [
  {
    facilityId: "h23",
    year: 2026,
    sourceUrl: "https://www.paidon-pentelis.gr/features/efimeries/",
    pdfUrl: "https://www.paidon-pentelis.gr/wp-content/widget/efimeries2026.pdf",
    sha256: "f032e3a69313f7f93a703e5075f0d3fbb237ba03c73725af4664632989fb808b",
    linkLabel: "\u0395\u03C6\u03B7\u03BC\u03B5\u03C1\u03AF\u03B5\u03C2 \u039A\u03C5\u03C1\u03B9\u03B1\u03BA\u03AE\u03C2",
    months: [
      [11, 25],
      [8, 22],
      [8, 22],
      [5, 19],
      [3, 17, 31],
      [14, 28],
      [12, 26],
      [9, 23],
      [6, 20],
      [4, 18],
      [1, 15, 29],
      [13, 27]
    ]
  },
  {
    facilityId: "thriasio",
    year: 2026,
    sourceUrl: thriasioSource,
    pdfUrl: "https://thriassio-hosp.gr/wp-content/uploads/2025/07/\u0395\u03C6\u03B7\u03BC\u03B5\u03C1\u03B9\u03AD\u03C2-2026.pdf",
    sha256: "d5ca6031f1c4a762435549fc716f8f1198dfc03d5f33ec0b995281c687969b26",
    linkLabel: "\u0395\u03C6\u03B7\u03BC\u03B5\u03C1\u03AF\u03B5\u03C2 2026",
    months: [
      [4, 8, 12, 16, 20, 24, 28],
      [1, 5, 9, 13, 17, 21, 25],
      [1, 5, 9, 13, 17, 21, 25, 29],
      [2, 6, 10, 14, 18, 22, 26, 30],
      [4, 8, 12, 16, 20, 24, 28],
      [1, 5, 9, 13, 17, 21, 25, 29],
      [3, 7, 11, 15, 19, 23, 27, 31],
      [4, 8, 12, 16, 20, 24, 28],
      [1, 5, 9, 13, 17, 21, 25, 29],
      [3, 7, 11, 15, 19, 23, 27, 31],
      [4, 8, 12, 16, 20, 24, 28],
      [2, 6, 10, 14, 18, 22, 26, 30]
    ]
  },
  {
    facilityId: "thriasio",
    year: 2027,
    sourceUrl: thriasioSource,
    pdfUrl: "https://thriassio-hosp.gr/wp-content/uploads/2026/05/\u0395\u03C6\u03B7\u03BC\u03B5\u03C1\u03B9\u03AD\u03C2_2027.pdf",
    sha256: "eec1f8b63cac86bb2c69b7d387c0854928e2fd9ca31f2810afdfe22b9d2441d4",
    linkLabel: "\u0395\u03C6\u03B7\u03BC\u03B5\u03C1\u03AF\u03B5\u03C2 2027",
    months: [
      [3, 7, 11, 15, 19, 23, 27, 31],
      [4, 8, 12, 16, 20, 24, 28],
      [4, 8, 12, 16, 20, 24, 28],
      [1, 5, 9, 13, 17, 21, 25, 29],
      [3, 7, 11, 15, 19, 23, 27, 31],
      [4, 8, 12, 16, 20, 24, 28],
      [2, 6, 10, 14, 18, 22, 26, 30],
      [3, 7, 11, 15, 19, 23, 27, 31],
      [4, 8, 12, 16, 20, 24, 28],
      [2, 6, 10, 14, 18, 22, 26, 30],
      [3, 7, 11, 15, 19, 23, 27],
      [1, 5, 9, 13, 17, 21, 25, 29]
    ]
  },
  {
    facilityId: "h0",
    year: 2026,
    sourceUrl: "https://evaggelismos-hosp.gr/",
    pdfUrl: "https://evaggelismos-hosp.gr/wp-content/uploads/files/efimeries/efimeries_2026.pdf",
    sha256: "743d5b2b0626d2dbbbafe4543172ccefb69ff078e5e00b393183e495ab39e61f",
    months: [
      [2, 6, 10, 14, 18, 22, 26, 30],
      [3, 7, 11, 15, 19, 23, 27],
      [3, 7, 11, 15, 19, 23, 27, 31],
      [4, 8, 12, 16, 20, 24, 28],
      [2, 6, 10, 14, 18, 22, 26, 30],
      [3, 7, 11, 15, 19, 23, 27],
      [1, 5, 9, 13, 17, 21, 25, 29],
      [2, 6, 10, 14, 18, 22, 26, 30],
      [3, 7, 11, 15, 19, 23, 27],
      [1, 5, 9, 13, 17, 21, 25, 29],
      [2, 6, 10, 14, 18, 22, 26, 30],
      [4, 8, 12, 16, 20, 24, 28]
    ]
  }
];

// worker/hospital-reports.js
var ELPIS = "https://www.elpis.gr/politis/efimeries";
var DROMOKAITEIO = "https://dromokaiteio.gov.gr/events/category/efimeries/";
var AGIA_SOFIA = "https://paidon-agiasofia.gr/for-parents-and-children/on-call-days";
var PAMMAKARISTOS = "https://www.pammakaristos-hosp.gr/\u0395\u03C6\u03B7\u03BC\u03B5\u03C1\u03AF\u03B5\u03C2/";
var KORGIALENEIO = "https://www.korgialenio-benakio.gr/efimeries-2/";
var MAX_HTML_BYTES = 8e5;
var FRESH_MS = 30 * 6e4;
var RETRY_MS = 5 * 6e4;
var inFlight = /* @__PURE__ */ new WeakMap();
var empty = (status) => ({ status, reports: [] });
var greek = (value) => value.normalize("NFD").replace(new RegExp("\\p{M}", "gu"), "").toUpperCase().replace(/\s+/g, " ").trim();
var visibleText = (value) => value.replace(/<[^>]+>/g, "").replace(/&nbsp;|&#160;/g, " ").trim();
function sameOriginUrl(input, base) {
  if (typeof input !== "string" || input.length > 1e3) throw Error("Invalid report URL");
  const url = new URL(input, base);
  if (url.origin !== new URL(base).origin || url.username || url.password || url.hash || url.search) {
    throw Error("Unexpected report URL");
  }
  return url;
}
function decodedAttribute(value) {
  return value.replace(/&quot;|&#x([a-f0-9]+);|&#(\d+);/gi, (match, hex, decimal) => match === "&quot;" ? '"' : String.fromCodePoint(hex ? parseInt(hex, 16) : Number(decimal)));
}
async function get(url, fetcher, kind, options = {}) {
  const accepted = {
    pdf: ["application/pdf", "application/octet-stream"],
    html: ["text/html", "application/xhtml+xml"],
    json: ["application/json"]
  }[kind];
  const response = await fetcher(url, {
    method: options.method || "GET",
    body: options.body,
    redirect: "error",
    signal: AbortSignal.timeout(9e3),
    headers: {
      "Accept": accepted[0],
      ...kind === "pdf" && !options.full ? { Range: "bytes=0-4" } : {},
      ...options.headers
    }
  });
  const media = response.headers.get("content-type")?.split(";")[0]?.trim().toLowerCase();
  if (!response.ok || !response.body || !accepted.includes(media)) {
    if (response.body) await response.body.cancel().catch(() => {
    });
    throw Error("Official source response unavailable");
  }
  return response;
}
async function sourceText(url, fetcher, kind = "html", options) {
  const response = await get(url, fetcher, kind, options);
  const reader = response.body.getReader();
  const decoder = new TextDecoder("utf-8", { fatal: true });
  const chunks = [];
  let size = 0;
  try {
    for (; ; ) {
      const { value, done } = await reader.read();
      if (done) return chunks.join("") + decoder.decode();
      size += value.byteLength;
      if (size > MAX_HTML_BYTES) throw Error("Official page exceeds size limit");
      chunks.push(decoder.decode(value, { stream: true }));
    }
  } finally {
    await reader.cancel().catch(() => {
    });
  }
}
async function pdfAvailable(url, fetcher) {
  const response = await get(url, fetcher, "pdf");
  const reader = response.body.getReader();
  const prefix = new Uint8Array(5);
  let size = 0;
  try {
    while (size < prefix.length) {
      const { value, done } = await reader.read();
      if (done) break;
      const part = value.subarray(0, prefix.length - size);
      prefix.set(part, size);
      size += part.length;
    }
    return size === 5 && new TextDecoder().decode(prefix) === "%PDF-";
  } finally {
    await reader.cancel().catch(() => {
    });
  }
}
async function verifyPlanPdf(plan, fetcher) {
  const response = await get(plan.pdfUrl, fetcher, "pdf", { full: true });
  if (response.status !== 200) {
    await response.body.cancel().catch(() => {
    });
    throw Error("Incomplete annual duty publication");
  }
  const reader = response.body.getReader();
  const bytes = new Uint8Array(35e4);
  let length = 0;
  try {
    for (; ; ) {
      const { value, done } = await reader.read();
      if (done) break;
      if (length + value.byteLength > bytes.length) throw Error("Annual duty publication exceeds size limit");
      bytes.set(value, length);
      length += value.byteLength;
    }
  } finally {
    await reader.cancel().catch(() => {
    });
  }
  const hash = new Uint8Array(await crypto.subtle.digest("SHA-256", bytes.subarray(0, length)));
  if (Array.from(hash, (byte) => byte.toString(16).padStart(2, "0")).join("") !== plan.sha256) {
    throw Error("A changed annual duty publication needs a new transcription");
  }
}
function parseElpis(html) {
  const heading = /<strong>\s*ΔΕΙΤΕ ΑΝΑΛΥΤΙΚΑ ΤΙΣ ΓΕΝΙΚΕΣ ΕΦΗΜΕΡΙΕΣ\s*<\/strong>/u.exec(html);
  const section = heading && /<ol\b[^>]*class=["']field-list-items["'][^>]*>([\s\S]*?)<\/ol>/i.exec(html.slice(heading.index));
  if (!section) throw Error("Elpis dated general duty list missing");
  const days = {};
  for (const link of section[1].matchAll(/<a\b[^>]*?\bhref=(?:"([^"]+)"|'([^']+)')[^>]*>([\s\S]*?)<\/a>/gi)) {
    const label = greek(visibleText(link[3]));
    const match = /^(?:ΕΦΗΜΕΡΙΑ|EΦΗΜΕΡΙΑ) (\d{2})-(\d{2})-(\d{4})$/u.exec(label);
    const rawDate = /\b(\d{2})-(\d{2})-(\d{4})\b/u.exec(label);
    if (!rawDate) continue;
    const [, day, month, year] = rawDate;
    const date = `${year}-${month}-${day}`;
    if (!validDate(date)) continue;
    if (!match) {
      days[date] = null;
      continue;
    }
    try {
      const url = sameOriginUrl(link[1] ?? link[2], ELPIS);
      const path = greek(decodeURIComponent(url.pathname));
      const prefix = `/SYSTEM/FILES/${year}-${month}/\u039F\u039C\u0391\u0394\u0391 \u0395\u039A\u03A4\u0399\u039C\u0397\u03A3\u0397\u03A3 \u0395\u039B\u0395\u0393\u03A7\u039F\u03A5 \u0393\u0395\u039D.\u0395\u03A6\u0397\u039C\u0395\u03A1\u0399\u0391\u03A3 `;
      const name = path.slice(prefix.length);
      if (!path.startsWith(prefix) || !new RegExp(`^${day}-${month}-${year}(?:_\\d+)?\\.PDF$`).test(name)) {
        throw Error("Elpis attachment date or purpose mismatch");
      }
      days[date] = date in days && days[date] !== url.href ? null : url.href;
    } catch {
      days[date] = null;
    }
  }
  return days;
}
function parseDromokaiteio(html) {
  const schema = /<script\b[^>]*type=["']application\/ld\+json["'][^>]*class=["']yoast-schema-graph["'][^>]*>([\s\S]*?)<\/script>/i.exec(html);
  const graph = schema && JSON.parse(schema[1])["@graph"];
  if (!Array.isArray(graph) || !graph.some((item) => item["@type"] === "CollectionPage" && item.url === DROMOKAITEIO)) {
    throw Error("Dromokaiteio duty calendar missing");
  }
  const days = {};
  const eventDays = /* @__PURE__ */ new Map();
  for (const event of graph.filter((item) => item["@type"] === "Event")) {
    const date = typeof event.startDate === "string" ? event.startDate.slice(0, 10) : "";
    if (!validDate(date)) continue;
    try {
      const url = sameOriginUrl(event.url, DROMOKAITEIO);
      if (!/^\/event\/εφημερεύει-\d+\/$/u.test(decodeURIComponent(url.pathname)) || event.name !== "\u0395\u03C6\u03B7\u03BC\u03B5\u03C1\u03B5\u03CD\u03B5\u03B9" || event.location?.name !== "\u03A8.\u039D.\u0391. \u0394\u03C1\u03BF\u03BC\u03BF\u03BA\u03B1\u0390\u03C4\u03B5\u03B9\u03BF" || event.eventStatus !== "https://schema.org/EventScheduled") throw Error("Unexpected or changed event");
      const previousDate = eventDays.get(url.href);
      if (previousDate && previousDate !== date) {
        days[previousDate] = null;
        throw Error("Recurring event URL");
      }
      eventDays.set(url.href, date);
      days[date] = date in days && days[date] !== url.href ? null : url.href;
    } catch {
      days[date] = null;
    }
  }
  return days;
}
function parseAgiaSofia(html) {
  if (!html.includes("\u0397\u03BC\u03AD\u03C1\u03B5\u03C2 \u0395\u03C6\u03B7\u03BC\u03B5\u03C1\u03AF\u03B1\u03C2 \u039D\u03BF\u03C3\u03BF\u03BA\u03BF\u03BC\u03B5\u03AF\u03BF\u03C5")) throw Error("Agia Sofia duty heading missing");
  const days = {};
  const years = /* @__PURE__ */ new Set();
  for (const section of html.matchAll(/<section\b[^>]*\bdata-oncall-calendar\s[^>]*>/gi)) {
    const year = /\bdata-year="(\d{4})"/.exec(section[0])?.[1];
    const value = /\bdata-oncall-days="([^"]+)"/.exec(section[0])?.[1];
    if (!year || !value || years.has(year)) throw Error("Agia Sofia calendar attributes changed");
    years.add(year);
    const calendar = JSON.parse(decodedAttribute(value));
    for (let month = 1; month <= 12; month++) {
      const numbers = calendar[month];
      if (!Array.isArray(numbers)) throw Error("Agia Sofia calendar month missing");
      for (const day of numbers) {
        if (!Number.isInteger(day)) throw Error("Invalid Agia Sofia calendar day");
        const date = `${year}-${String(month).padStart(2, "0")}-${String(day).padStart(2, "0")}`;
        if (!validDate(date) || days[date]) throw Error("Invalid or repeated Agia Sofia calendar day");
        days[date] = AGIA_SOFIA;
      }
    }
  }
  if (!years.size) throw Error("Agia Sofia duty calendar missing");
  return days;
}
var monthLabels = ["\u0399\u0391\u039D", "\u03A6\u0395\u0392", "\u039C\u0391\u03A1", "\u0391\u03A0\u03A1", "\u039C\u0391\u0399", "\u0399\u039F\u03A5\u039D", "\u0399\u039F\u03A5\u039B", "\u0391\u03A5\u0393", "\u03A3\u0395\u03A0", "\u039F\u039A\u03A4", "\u039D\u039F\u0395", "\u0394\u0395\u039A"];
function parsePammakaristos(html) {
  if (!html.includes("mec-skin-list-events-container")) throw Error("Pammakaristos duty calendar missing");
  const candidates = {};
  const eventDates = /* @__PURE__ */ new Map();
  for (const article of html.matchAll(/<article\b([^>]*\bmec-event-article\b[^>]*)>([\s\S]*?)<\/article>/gi)) {
    const description = /<div class="mec-event-description">([^<]*)/i.exec(article[2])?.[1] ?? "";
    const dateText = /\b(\d{2})\/(\d{2})\/(\d{4})\b/.exec(description);
    if (!dateText) continue;
    const [, day, month, year] = dateText;
    const date = `${year}-${month}-${day}`;
    if (!validDate(date)) continue;
    const title = /<h3 class="mec-event-title">\s*<a\b[^>]*data-event-id="(\d+)"[^>]*href="([^"]+)"[^>]*>([^<]+)<\/a>/i.exec(article[2]);
    try {
      if (!title || greek(title[3]) !== "\u039C\u0399\u039A\u03A1\u0397 \u0395\u03A6\u0397\u039C\u0395\u03A1\u0399\u0391" || greek(description) !== `\u039C\u0399\u039A\u03A1\u0397 \u0395\u03A6\u0397\u039C\u0395\u03A1\u0399\u0391 ${day}/${month}/${year}`) throw Error("Unrecognized dated duty notice");
      const url = sameOriginUrl(title[2], PAMMAKARISTOS);
      if (!/^\/Εφημερίες\/μικρη-εφημερια-\d+\/$/u.test(decodeURIComponent(url.pathname))) throw Error("Unexpected event URL");
      const dateLabel = /class="mec-start-date-label"[^>]*>([^<]+)</i.exec(article[2])?.[1] ?? "";
      if (!article[1].includes(`mec-toggle-${year}${month}-`) || greek(dateLabel) !== `${day} ${monthLabels[Number(month) - 1]}`) {
        throw Error("Calendar dates disagree");
      }
      const begin = /class="mec-start-time">8:00 AM<\/span>/i.test(article[2]);
      const end = /class="mec-end-time">2:30 PM<\/span>/i.test(article[2]);
      if (!begin || !end) throw Error("Unrecognized duty hours");
      const previousDate = eventDates.get(title[1]);
      if (previousDate && previousDate !== date) {
        candidates[previousDate] = null;
        throw Error("Recurring limited duty event");
      }
      eventDates.set(title[1], date);
      const record = { url: url.href, scope: "limited", ...interval(date, "08:00", "14:30") };
      candidates[date] = date in candidates && candidates[date]?.url !== url.href ? null : record;
    } catch {
      candidates[date] = null;
    }
  }
  return candidates;
}
function parseKorgialeneio(response) {
  const decoded = JSON.parse(response);
  const payload = decoded.success === true && typeof decoded.data?.html === "string" && /<script\b[^>]*class=["']hsm-shifts-data["'][^>]*>([\s\S]*?)<\/script>/i.exec(decoded.data.html);
  const records = payload && JSON.parse(payload[1]);
  if (!Array.isArray(records)) throw Error("Korgialeneio shift list missing");
  const days = {};
  const recordDates = /* @__PURE__ */ new Map();
  for (const record of records) {
    const date = record.start_date_only;
    if (!validDate(date)) throw Error("Korgialeneio date missing");
    const matchTime = (value) => typeof value === "string" && /^(\d{4}-\d{2}-\d{2})[T ](08:00|14:30)(?::00)?$/.exec(value);
    const start = matchTime(record.start_date);
    const end = matchTime(record.end_date);
    const label = "\u0393\u0395\u039D\u0399\u039A\u0397 \u0395\u03A6\u0397\u039C\u0395\u03A1\u0399\u0391";
    const datedLabel = `${label} ${Number(date.slice(8))} ${monthLabels[Number(date.slice(5, 7)) - 1]} ${date.slice(0, 4)}`;
    if (!Number.isInteger(record.id) || typeof record.doctor !== "string" || typeof record.notes !== "string" || record.department !== "\u0393\u03B5\u03BD\u03B9\u03BA\u03AE" || ![label, datedLabel].includes(greek(record.notes)) || greek(record.doctor) !== greek(record.notes) || !start || !end || start[1] !== date || end[1] !== dayOffset(date, 1) || end[2] !== "08:00" || date in days || record.status === "cancelled" || record.cancelled === true) {
      days[date] = null;
      continue;
    }
    const duplicate = recordDates.get(record.id);
    if (duplicate) {
      days[date] = null;
      days[duplicate] = null;
      continue;
    }
    recordDates.set(record.id, date);
    days[date] = { url: KORGIALENEIO, startLocal: start[2], endLocal: end[2] };
  }
  return days;
}
function korgialeneioWidget(fetcher, now) {
  const body = new URLSearchParams({
    action: "hsm_render_widget",
    widget_type: "calendar",
    settings: JSON.stringify({
      view_type: "calendar",
      department: "",
      months_to_show: 12,
      calendar_columns: 3,
      items_per_page: 10,
      show_phone_links: "yes"
    }),
    _hsm_ts: String(now().getTime())
  });
  const url = new URL("/wp-admin/admin-ajax.php", KORGIALENEIO);
  return sourceText(url, fetcher, "json", {
    method: "POST",
    body,
    headers: { "X-Requested-With": "XMLHttpRequest", "Referer": KORGIALENEIO }
  });
}
function verifyPlanLink(html, plan) {
  const possible = [];
  for (const link of html.matchAll(/<a\b[^>]*?\bhref=(?:"([^"]+)"|'([^']+)')[^>]*>([\s\S]*?)<\/a>/gi)) {
    if (greek(visibleText(link[3])) === greek(plan.linkLabel)) possible.push(link[1] ?? link[2]);
  }
  if (possible.length !== 1 || decodeURIComponent(sameOriginUrl(possible[0], plan.sourceUrl).href) !== plan.pdfUrl) {
    throw Error("Annual duty publication reference changed");
  }
}
function parseEvangelismosWidget(response, month) {
  const payload = JSON.parse(response);
  if (payload.success !== true || !Array.isArray(payload.data?.weeks)) throw Error("Evangelismos duty calendar missing");
  const positives = /* @__PURE__ */ new Set();
  const present = /* @__PURE__ */ new Set();
  for (const cell of payload.data.weeks.flat()) {
    if (cell.current_month !== true) continue;
    if (!validDate(cell.date) || cell.date.slice(0, 7) !== month || present.has(cell.date) || !Array.isArray(cell.titles) || cell.event_count !== cell.titles.length) throw Error("Evangelismos calendar dates disagree");
    present.add(cell.date);
    if (cell.titles.length === 1 && greek(cell.titles[0]) === "\u03A4\u039F \u039D\u039F\u03A3\u039F\u039A\u039F\u039C\u0395\u0399\u039F \u0395\u03A6\u0397\u039C\u0395\u03A1\u0395\u03A5\u0395\u0399") positives.add(cell.date);
  }
  const expectedDays = new Date(Date.UTC(Number(month.slice(0, 4)), Number(month.slice(5)), 0)).getUTCDate();
  if (present.size !== expectedDays) throw Error("Evangelismos calendar month incomplete");
  return positives;
}
async function evangelismosWidget(html, plan, month, fetcher) {
  const meta = /\bvar WEC = (\{[^<\n]+\});/.exec(html);
  const published = meta && JSON.parse(meta[1]);
  const expected = new URL("/wp-admin/admin-ajax.php", plan.sourceUrl).href;
  if (published?.ajaxUrl !== expected || published?.action !== "wec_get_month" || !/^[a-f0-9]{10}$/.test(published?.nonce)) throw Error("Evangelismos public calendar widget changed");
  const body = new URLSearchParams({
    action: "wec_get_month",
    nonce: published.nonce,
    month: String(Number(month.slice(5))),
    year: month.slice(0, 4)
  });
  const response = await sourceText(expected, fetcher, "json", {
    method: "POST",
    body,
    headers: { "X-Requested-With": "XMLHttpRequest", "Referer": plan.sourceUrl }
  });
  return parseEvangelismosWidget(response, month);
}
function planSource(plan, month) {
  const calendar = plan.facilityId === "h0";
  return {
    facilityId: plan.facilityId,
    sourceUrl: plan.sourceUrl,
    key: "plan/" + plan.facilityId + "/" + (calendar ? month : plan.year),
    async request(fetcher) {
      const html = await sourceText(plan.sourceUrl, fetcher);
      const visibleDays = calendar ? await evangelismosWidget(html, plan, month, fetcher) : null;
      if (!calendar) verifyPlanLink(html, plan);
      await verifyPlanPdf(plan, fetcher);
      return visibleDays;
    },
    parse(visibleDays) {
      const result = {};
      for (const [index, days] of plan.months.entries()) {
        for (const number of days) {
          const date = `${plan.year}-${String(index + 1).padStart(2, "0")}-${String(number).padStart(2, "0")}`;
          if (!validDate(date) || visibleDays && !visibleDays.has(date)) continue;
          result[date] = { url: new URL(plan.pdfUrl).href, basis: "annual_plan" };
        }
      }
      return result;
    }
  };
}
async function cached(env, key, now, load) {
  const bucket = env.BUCKET;
  if (!bucket) return load();
  const binding = env.DB ?? bucket;
  if (!inFlight.has(binding)) inFlight.set(binding, /* @__PURE__ */ new Map());
  const pending = inFlight.get(binding);
  if (pending.has(key)) return pending.get(key);
  const task = (async () => {
    const name = "hospital-reports/v1/" + key;
    try {
      const stored = await bucket.get(name);
      const value2 = stored && await stored.json();
      const age = now().getTime() - Date.parse(value2?.checkedAt);
      if (age >= 0 && age < (value2.status === "source_unavailable" ? RETRY_MS : FRESH_MS)) return value2;
    } catch {
    }
    const value = await load();
    try {
      await bucket.put(name, JSON.stringify(value), { httpMetadata: { contentType: "application/json" } });
    } catch {
    }
    return value;
  })().finally(() => pending.delete(key));
  pending.set(key, task);
  return task;
}
async function checkSource(env, date, { facilityId, sourceUrl, key, parse, verify, request }, fetcher, now) {
  const index = await cached(env, key, now, async () => {
    try {
      const response = request ? await request(fetcher, now) : await sourceText(sourceUrl, fetcher);
      const dates2 = parse(response);
      return { dates: dates2, status: "checked", checkedAt: now().toISOString() };
    } catch {
      return { status: "source_unavailable", checkedAt: now().toISOString() };
    }
  });
  const result = (status) => ({ ...empty(status), check: { facilityId, sourceUrl, checkedAt: index.checkedAt, status } });
  if (index.status !== "checked") return result("source_unavailable");
  const publication = index.dates[date];
  if (publication === null) return result("conflict");
  if (!publication) return result("no_dated_publication");
  const { url: reportUrl, startLocal, endLocal, ...details } = typeof publication === "string" ? { url: publication } : publication;
  let checkedAt = index.checkedAt;
  if (verify) {
    const file = await cached(env, key + "/pdf/" + date, now, async () => {
      let status;
      try {
        status = await verify(reportUrl, fetcher) ? "checked" : "conflict";
      } catch {
        status = "source_unavailable";
      }
      return { url: reportUrl, status, checkedAt: now().toISOString() };
    });
    if (file.url !== reportUrl || file.status !== "checked") {
      return result(file.url === reportUrl ? file.status : "conflict");
    }
    checkedAt = file.checkedAt < checkedAt ? file.checkedAt : checkedAt;
  }
  const hours = startLocal && endLocal ? interval(date, startLocal, endLocal, true) : {};
  const report = { date, facilityId, scope: "general", sourceUrl: reportUrl, checkedAt, ...details, ...hours };
  const checked = result("reported");
  return { ...checked, reports: [report] };
}
async function hospitalReports(env, date, { fetcher = fetch, now = () => /* @__PURE__ */ new Date() } = {}) {
  if (!validDate(date)) throw Error("Invalid hospital report date");
  const month = date.slice(0, 7);
  const sources = [
    { facilityId: "h10", key: "elpis", sourceUrl: ELPIS, parse: parseElpis, verify: pdfAvailable },
    { facilityId: "dromokaiteio", key: "dromokaiteio/" + month, sourceUrl: DROMOKAITEIO + month + "/", parse: parseDromokaiteio },
    { facilityId: "h5", key: "agia-sofia", sourceUrl: AGIA_SOFIA, parse: parseAgiaSofia },
    { facilityId: "h14", key: "pammakaristos", sourceUrl: PAMMAKARISTOS, parse: parsePammakaristos },
    { facilityId: "h11", key: "korgialeneio", sourceUrl: KORGIALENEIO, parse: parseKorgialeneio, request: korgialeneioWidget },
    ...annualHospitalPlans.filter((plan) => plan.year === Number(date.slice(0, 4))).map((plan) => planSource(plan, month))
  ];
  const results = await Promise.all(sources.map((source) => checkSource(env, date, source, fetcher, now)));
  return {
    date,
    reports: results.flatMap((result) => result.reports),
    checks: results.map((result) => result.check),
    serverTime: now().toISOString()
  };
}

// scripts/check-hospital-reports.mjs
var today = localParts().date;
var dates = process.argv.slice(2);
if (dates.length === 0) dates.push(dayOffset(today, -1), today, dayOffset(today, 1));
if (dates.length === 1 && dates[0] === "--horizon") {
  dates.splice(0, 1, ...Array.from({ length: 16 }, (_, offset) => dayOffset(today, offset - 1)));
}
if (dates.length > 16 || dates.some((date) => !validDate(date))) {
  console.error("Usage: node scripts/check-hospital-reports.mjs [--horizon | YYYY-MM-DD ...]");
  process.exitCode = 2;
} else {
  const values = /* @__PURE__ */ new Map();
  const env = {
    BUCKET: {
      async get(key) {
        const value = values.get(key);
        return value == null ? null : { json: async () => JSON.parse(value) };
      },
      async put(key, value) {
        values.set(key, value);
      }
    }
  };
  const results = [];
  for (const date of new Set(dates)) results.push(await hospitalReports(env, date));
  console.log(JSON.stringify({
    schemaVersion: 1,
    generatedAt: results.at(-1).serverTime,
    timeZone: "Europe/Athens",
    results
  }, null, 2));
  if (results.some((result) => result.checks.some((check) => ["conflict", "source_unavailable"].includes(check.status)))) {
    process.exitCode = 1;
  }
}
