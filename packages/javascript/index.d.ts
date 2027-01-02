export type CodeSystem = "bps" | "kemendagri";
export type Amount = string | bigint | number;
export interface Region {
  readonly kemendagri: string;
  readonly bps: string;
  readonly name: string;
  readonly level: "province" | "regency";
  /** Kemendagri province code, or null at the province level. */
  readonly parentId: string | null;
}
export function cleanText(value: string): string;
/** Returns an exact fixed-point string. Numbers must be safe integers. */
export function parseNumber(value: Amount): string;
/** Returns rupiah as an exact decimal string, retaining fractional digits. */
export function parseRupiah(value: Amount): string;
/** Validate the calendar and optional weekday, then return YYYY-MM-DD. */
export function parseDate(value: string): string;
export function byCode(code: string, system: CodeSystem): Region;
export function convertCode(code: string, source: CodeSystem, target: CodeSystem): string;
