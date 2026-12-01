// tr-text.mjs - correct Turkish text handling for JavaScript / TypeScript.
// No dependencies. Works in Node >= 14 and all modern browsers.
// Rename to .ts (types are in JSDoc) or keep as .mjs.
//
// Use ONLY for Turkish human text (names, titles, search, slugs, typed numbers).
// Identifiers (enum names, keys, headers, emails, extensions) keep using
// toUpperCase()/toLowerCase(), which are locale-invariant in JavaScript.

/** @param {string} s */
const nfc = (s) => s.normalize('NFC');

/** Turkish lower-case: I -> ı, İ -> i. Deterministic (does not depend on ICU data).
 * @param {string} s */
export function trLower(s) {
  return nfc(s).replace(/I/g, 'ı').replace(/İ/g, 'i').toLowerCase();
}

/** Turkish upper-case: i -> İ, ı -> I.
 * @param {string} s */
export function trUpper(s) {
  return nfc(s).replace(/i/g, 'İ').replace(/ı/g, 'I').toUpperCase();
}

/** 'istanbul' -> 'İstanbul'
 * @param {string} s */
export function trCapitalize(s) {
  const t = nfc(s);
  return t ? trUpper(t.slice(0, 1)) + trLower(t.slice(1)) : t;
}

/** @param {string} a @param {string} b */
export function trEqualsIgnoreCase(a, b) {
  return trLower(a) === trLower(b);
}

/** @param {string} haystack @param {string} needle */
export function trIncludesIgnoreCase(haystack, needle) {
  return trLower(haystack).includes(trLower(needle));
}

/** One shared collator: creating Intl.Collator per comparison is slow. */
export const trCollator = new Intl.Collator('tr', { sensitivity: 'variant', numeric: true });

/** names.sort(trCompare) -> A B C Ç D ... I İ ... Ö ... Ş ... Ü ... Z
 * @param {string} a @param {string} b */
export const trCompare = (a, b) => trCollator.compare(a, b);

const TRANSLIT = { ç: 'c', ğ: 'g', ı: 'i', ö: 'o', ş: 's', ü: 'u', â: 'a', î: 'i', û: 'u' };

/** 'Işık ve Gölge: İlk Adım!' -> 'isik-ve-golge-ilk-adim'
 * (NFD + strip-marks alone turns 'Işık' into 'Isk' / 'sk' because 'ı' has no decomposition.)
 * Apostrophes are dropped, not turned into separators: "İstanbul'da" -> "istanbulda".
 * @param {string} s @param {string} [sep] */
export function trSlugify(s, sep = '-') {
  return trLower(s)
    .replace(/['’‘`´]/g, '')
    .replace(/[çğıöşüâîû]/g, (c) => TRANSLIT[c])
    .normalize('NFKD')
    .replace(/\p{M}/gu, '')
    .replace(/[^a-z0-9]+/g, sep)
    .replace(new RegExp(`^${sep}+|${sep}+$`, 'g'), '');
}

/** Parse Turkish-typed numbers: '1.234,56' -> 1234.56, '3,14' -> 3.14, '₺ 1.000' -> 1000.
 * Throws on malformed input instead of silently truncating like parseFloat('3,14') === 3.
 * @param {string|number} text */
export function parseTrNumber(text) {
  if (typeof text === 'number') return text;
  const s = String(text).trim().replace(/[\s₺]|TL$|TRY$/gi, '');
  if (!/^[+-]?(\d{1,3}(\.\d{3})+|\d+)(,\d+)?$/.test(s)) {
    throw new RangeError(`not a Turkish-formatted number: ${JSON.stringify(text)}`);
  }
  return Number(s.replace(/\./g, '').replace(',', '.'));
}

/** 1234.5 -> '1.234,50' regardless of the runtime locale.
 * @param {number} n @param {number} [decimals] */
export function formatTrNumber(n, decimals = 2) {
  return new Intl.NumberFormat('tr-TR', {
    minimumFractionDigits: decimals,
    maximumFractionDigits: decimals,
  }).format(n);
}
