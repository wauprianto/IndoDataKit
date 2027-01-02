import records from "./dist/regions.js";

export function cleanText(value) {
  if (typeof value !== "string") throw new TypeError("Expected text");
  return value.normalize("NFC").replace(/[\ufeff\u200b]/gu, "")
    .replace(/[\s\u001c-\u001f\u0085]+/gu, " ").trim();
}

function field(value) {
  if (typeof value !== "string") throw new TypeError("Expected a string");
  if (value.length > 4096) throw new RangeError("Input exceeds 4096 characters");
  return value.trim();
}

const numbers = /^([+-]?)((?:\d{1,3}(?:\.\d{3})+|\d+))(?:,(\d+))?$/;
const scales = new Map([
  ["rb", 3], ["ribu", 3], ["jt", 6], ["juta", 6],
  ["miliar", 9], ["milyar", 9], ["triliun", 12],
]);

function integer(value) {
  if (typeof value === "bigint" || Number.isSafeInteger(value)) return String(value);
  throw new TypeError("Use Indonesian text, a safe integer or a bigint");
}

// Shift decimal digits directly so no amount passes through a binary float.
function decimal(match, negative, scale) {
  let digits = match[2].replaceAll(".", "");
  const fraction = match[3] ?? "";
  digits += fraction.slice(0, scale).padEnd(scale, "0");
  digits = digits.replace(/^0+(?=\d)/, "");
  const tail = fraction.slice(scale);
  return (negative ? "-" : "") + digits + (tail ? "." + tail : "");
}

export function parseNumber(value) {
  if (typeof value !== "string") return integer(value);
  const match = numbers.exec(field(value));
  if (!match) throw new RangeError("Invalid Indonesian number");
  return decimal(match, match[1] === "-", 0);
}

export function parseRupiah(value) {
  if (typeof value !== "string") return integer(value);
  let raw = field(value).toLowerCase();
  const accounting = raw.startsWith("(") && raw.endsWith(")");
  if (accounting) raw = raw.slice(1, -1).trim();
  const pre = /^[+-]/.test(raw) ? raw[0] : "";
  raw = raw.slice(pre.length).trimStart().replace(/^(?:rp\.?|idr)/, "").trimStart();
  const post = /^[+-]/.test(raw) ? raw[0] : "";
  raw = raw.slice(post.length).trimStart();
  const whole = raw.endsWith(",-");
  if (whole) raw = raw.slice(0, -2).trimEnd();
  const suffix = /[a-z]+$/.exec(raw)?.[0];
  const scale = suffix ? scales.get(suffix) : 0;
  if (suffix) raw = raw.slice(0, -suffix.length).trimEnd();
  const match = numbers.exec(raw);
  if (!match || match[1] || scale === undefined || (pre && post) ||
      (accounting && (pre || post)) || (whole && (scale || match[3]))) {
    throw new RangeError("Invalid rupiah amount");
  }
  return decimal(match, accounting || (pre || post) === "-", scale);
}

const months = new Map([["pebruari", 2], ["agt", 8], ["ags", 8], ["sept", 9], ["nopember", 11]]);
"januari februari maret april mei juni juli agustus september oktober november desember"
  .split(" ").forEach((name, i) => {
    months.set(name, i + 1);
    months.set(name.slice(0, 3), i + 1);
  });
const weekdays = ["minggu", "senin", "selasa", "rabu", "kamis", "jumat", "sabtu"];

export function parseDate(value) {
  let text = field(value).toLowerCase().replace(/\s+/gu, " ").replace("jum'at", "jumat");
  const weekday = /^(minggu|senin|selasa|rabu|kamis|jumat|sabtu)(?:, *| )/.exec(text);
  if (weekday) text = text.slice(weekday[0].length);
  const iso = /^(\d{4})-(\d{2})-(\d{2})$/.exec(text);
  const numeric = /^(\d{1,2})([./-])(\d{1,2})\2(\d{4})$/.exec(text);
  const named = /^(\d{1,2})[ -]([a-z]+)\.?[ -](\d{4})$/.exec(text);
  let y, m, d;
  if (iso) [y, m, d] = [+iso[1], +iso[2], +iso[3]];
  else if (numeric) [y, m, d] = [+numeric[4], +numeric[3], +numeric[1]];
  else if (named) [y, m, d] = [+named[3], months.get(named[2]), +named[1]];
  else throw new RangeError("Invalid date format");
  const check = new Date(0);
  check.setUTCFullYear(y, m - 1, d);
  if (!y || !m || check.getUTCFullYear() !== y || check.getUTCMonth() !== m - 1 ||
      check.getUTCDate() !== d || (weekday && weekdays[check.getUTCDay()] !== weekday[1])) {
    throw new RangeError("Invalid calendar date or weekday");
  }
  return check.toISOString().slice(0, 10);
}

const indices = new Map([["bps", new Map()], ["kemendagri", new Map()]]);
for (const item of records) {
  Object.freeze(item);
  for (const [system, index] of indices) index.set(item[system], item);
}

export function byCode(code, system) {
  let raw = field(code);
  if (system === "kemendagri" && /^\d{2}\.\d{2}$/.test(raw)) raw = raw.replace(".", "");
  const item = indices.get(system)?.get(raw);
  if (!item) throw new RangeError("Unknown region code, system or level");
  return item;
}

export function convertCode(code, source, target) {
  if (!indices.has(target)) throw new RangeError("Unknown target code system");
  return byCode(code, source)[target];
}
