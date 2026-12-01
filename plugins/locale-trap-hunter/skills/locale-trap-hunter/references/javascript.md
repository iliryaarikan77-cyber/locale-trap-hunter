# JavaScript / TypeScript (browser & Node)

Key fact: in JS, `toUpperCase()` / `toLowerCase()` are **locale-invariant** — safe for
identifiers, wrong for Turkish text. The `toLocale*` and `Intl` APIs without an explicit
locale follow the *runtime* locale: the user's browser language, or the server's
`LANG`/`LC_ALL` (Node with full ICU, the default since Node 13).

`toLocaleUpperCase()`/`toLocaleLowerCase()` **without** an argument are a special case: the
spec says "host default locale", but engines differ. In our tests Node 26 (V8) kept
`"title".toLocaleUpperCase()` as `"TITLE"` even with a `tr-TR` default, while
`toLocaleUpperCase('tr')` gave `"TİTLE"`. Code whose result depends on the engine is a bug
either way: pass a locale, or use the invariant method for identifiers.

## Traps and fixes

| Code | Problem | Fix |
|---|---|---|
| `s.toLocaleUpperCase()` / `toLocaleLowerCase()` (no arg) | engine/host dependent; may give `"TİTLE"` for Turkish users | identifier → `toUpperCase()`; Turkish text → `toLocaleUpperCase('tr-TR')` / `trUpper()` |
| `s.toLowerCase()` on Turkish text | `"ILIK"` → `"ilik"`, `"İ"` → `"i̇"` (2 code units: search/length bugs) | `trLower()` from `assets/tr-text.mjs` |
| `a.localeCompare(b)` (no locale) | order depends on the runtime; servers often run `en-US` or `C` | `a.localeCompare(b, 'tr')` or shared `new Intl.Collator('tr')` |
| `arr.sort()` on names | code-unit order: `Ç Ğ İ Ö Ş Ü` after `z` | `arr.sort(trCompare)` |
| `parseFloat(input)` / `Number(input)` on typed prices | `"3,14"` → `3` (silently!) / `NaN`; `"1.234,56"` → `1.234` | `parseTrNumber()` (throws on garbage) |
| `n.toLocaleString()` / `date.toLocaleDateString()` (no arg) | differs per user/server; SSR hydration mismatch; breaks when stored or parsed | display: pass `'tr-TR'`; data: `toISOString()`, `String(n)`, `toFixed()` |
| `new Intl.NumberFormat()` / `DateTimeFormat()` / `Collator()` (no arg) | same as above | pass the locale |
| `s.normalize('NFD').replace(/\p{M}/gu, '')` + `/[^a-z0-9]/g` | `ı` has no decomposition → dropped: `"Işık"` → `"sk"` | `trSlugify()` (maps ı→i first) |
| `/^[a-zA-Z ]+$/` for names | rejects `Çağrı Öztürk` | `/^[\p{L} '-]+$/u` |
| `/ilik/i.test("ILIK")` | JS `i` flag uses simple Unicode folding, not Turkish rules | compare `trLower()` of both sides |

## SSR / Next.js note

`toLocaleString()` without a locale renders with the server locale on the server and the
browser locale on the client → React hydration mismatch warnings and flicker for Turkish
users. Pass the same explicit locale on both sides.

## Proving the fix

Pure functions: unit-test them with the golden strings (see SKILL.md). To run a Node test
suite under Turkish defaults on Linux/macOS: `LC_ALL=tr_TR.UTF-8 LANG=tr_TR.UTF-8 npm test`
and confirm with `node -e "console.log(Intl.DateTimeFormat().resolvedOptions().locale)"`.
For browser behaviour use Playwright with `locale: 'tr-TR'` in the test config.

```js
import { test, expect } from 'vitest';
import { parsePrice, slugFor, sortCustomers } from './catalog';
test('Turkish inputs', () => {
  expect(parsePrice('1.234,56')).toBe(1234.56);
  expect(slugFor('Işık ve Gölge')).toBe('isik-ve-golge');
  expect(sortCustomers(['Zeynep', 'Çağla', 'Can']).map(c => c)).toEqual(['Can', 'Çağla', 'Zeynep']);
});
```

## Preventing regressions

ESLint `no-restricted-syntax` / `no-restricted-properties` can ban `toLocaleUpperCase()`
with no arguments, e.g.:

```js
'no-restricted-syntax': ['error', {
  selector: "CallExpression[arguments.length=0][callee.property.name=/^toLocale(Upper|Lower)Case$/]",
  message: 'Pass a locale explicitly (or use toUpperCase() for identifiers).',
}],
```
