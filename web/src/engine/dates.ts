// Day-first date parsing for Indian statements. Output is ISO yyyy-mm-dd.

const MONTH_NAMES = [
  "january", "february", "march", "april", "may", "june",
  "july", "august", "september", "october", "november", "december",
];
// Only a full month name, its 3-letter abbreviation or "sept" is a month, so a
// wrapped narration word like "Market" or "Octopus" in the date column is not.
const MONTHS: Record<string, number> = { sept: 9 };
MONTH_NAMES.forEach((name, i) => {
  MONTHS[name] = i + 1;
  MONTHS[name.slice(0, 3)] = i + 1;
});
const NUMERIC = /^(\d{1,2})[/\-.](\d{1,2})[/\-.](\d{2}|\d{4})$/;
const NAMED = /^(\d{1,2})[\s\-/]?([A-Za-z]{3,9})[\s\-/,]*(\d{2}|\d{4})?$/;
const ISO = /^(\d{4})-(\d{2})-(\d{2})$/;

function year(y: string | undefined, def: number | null): number | null {
  if (y === undefined) return def;
  const n = parseInt(y, 10);
  return n < 100 ? 2000 + n : n;
}

function iso(y: number, m: number, d: number): string | null {
  const dt = new Date(Date.UTC(y, m - 1, d));
  if (dt.getUTCFullYear() !== y || dt.getUTCMonth() !== m - 1 || dt.getUTCDate() !== d) return null;
  return `${String(y).padStart(4, "0")}-${String(m).padStart(2, "0")}-${String(d).padStart(2, "0")}`;
}

export function parseDate(text: string, defaultYear: number | null = null): string | null {
  const t = text.trim().replace(/,$/, "");
  let m = ISO.exec(t);
  if (m) return iso(+m[1], +m[2], +m[3]);
  m = NUMERIC.exec(t);
  if (m) {
    const y = year(m[3], defaultYear);
    return y ? iso(y, +m[2], +m[1]) : null;
  }
  m = NAMED.exec(t);
  if (m) {
    const mon = MONTHS[m[2].toLowerCase()];
    const y = year(m[3], defaultYear);
    if (mon && y) return iso(y, mon, +m[1]);
  }
  return null;
}
