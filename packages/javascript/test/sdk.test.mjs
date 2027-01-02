import test from "node:test";
import assert from "node:assert/strict";
import { byCode, convertCode, cleanText, parseNumber, parseRupiah, parseDate } from "@wauprianto/indodatakit";

test("clean text without changing case or leading zeroes", () => {
  assert.equal(cleanText(" \uFEFF00\u200B1\tCafe\u0301\u00a0  Kota\n"), "001 Café Kota");
  assert.throws(() => cleanText(null), TypeError);
});

test("localized decimals remain exact even above the safe integer limit", () => {
  assert.equal(parseNumber("+001.234,50"), "1234.50");
  assert.equal(parseNumber("-0,00"), "-0.00");
  assert.equal(parseRupiah("Rp. 9.007.199.254.740.993,07"), "9007199254740993.07");
  assert.equal(parseRupiah("IDR -1,2345000 juta"), "-1234500.0");
  assert.equal(parseRupiah("0,0025 ribu"), "2.5");
  assert.equal(parseRupiah("(Rp 75.000,-)"), "-75000");
  assert.equal(parseRupiah(9007199254740993n), "9007199254740993");
  for (const input of [true, 0.1, NaN, Infinity, 2 ** 53, null, "12.34", "1e5", "1,,0"]) {
    assert.throws(() => parseNumber(input));
    assert.throws(() => parseRupiah(input));
  }
  for (const input of ["-Rp-1", "(+5)", "5 juta,-", "1,5,-", "Rp", "111 usd", "1".repeat(4097)]) {
    assert.throws(() => parseRupiah(input));
  }
});

test("strict calendar checks with timezone-independent years", () => {
  assert.equal(parseDate("Jum'at, 17 Agt 1945"), "1945-08-17");
  assert.equal(parseDate("29 Pebruari 2024"), "2024-02-29");
  assert.equal(parseDate("01.02.0099"), "0099-02-01");
  for (const date of ["29/02/1900", "31/04/2026", "01/02-2025", "Minggu, 2027-01-02", "0000-01-01"]) {
    assert.throws(() => parseDate(date));
  }
});

test("sources are explicit and records cannot be mutated", () => {
  const record = byCode("3171", "bps");
  assert.equal(record.name, "Kota Administrasi Jakarta Selatan");
  assert.equal(record.parentId, "31");
  assert.equal(record, byCode("31.74", "kemendagri"));
  assert.notEqual(record, byCode("3171", "kemendagri"));
  assert.equal(convertCode("3171", "bps", "kemendagri"), "3174");
  assert.equal(byCode("31", "bps").parentId, null);
  assert.throws(() => { record.bps = "0000"; }, TypeError);
  for (const code of [3171, "31.71", "9999", "317101", "constructor", ""]) {
    assert.throws(() => byCode(code, "bps"));
  }
  assert.throws(() => byCode("31"));
  assert.throws(() => convertCode("31", "bps", "name"));
});
