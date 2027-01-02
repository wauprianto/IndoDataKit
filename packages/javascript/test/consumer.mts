import { cleanText, parseDate, parseRupiah, parseNumber, convertCode, byCode } from "@wauprianto/indodatakit";
import type { Region, CodeSystem } from "@wauprianto/indodatakit";

const source: CodeSystem = "bps";
const record: Region = byCode("3171", source);
const fields: string[] = [
  cleanText(record.name),
  parseDate("1 Mei 2025"),
  parseRupiah("Rp 1,25 juta"),
  parseNumber(1200n),
  convertCode(record.bps, source, "kemendagri"),
];
void fields;
// @ts-expect-error Keep identifiers as strings
byCode(3171, "bps");
// @ts-expect-error Source system is mandatory
byCode("3171");
// @ts-expect-error Decimals are returned as text
const amount: number = parseRupiah("Rp 10.000");
// @ts-expect-error Reference records are immutable
record.bps = "0000";
