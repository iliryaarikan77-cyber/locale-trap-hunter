# Go, PHP, Ruby, Swift, SQL databases, other locales

## Go

`strings.ToUpper/ToLower/EqualFold` are locale-invariant (identifier-safe).

| Need | Use |
|---|---|
| Turkish upper/lower | `strings.ToUpperSpecial(unicode.TurkishCase, s)` / `ToLowerSpecial` |
| Turkish title case | `cases.Title(language.Turkish).String(s)` (`golang.org/x/text/cases`) — `strings.Title` is deprecated |
| Turkish sort | `collate.New(language.Turkish).SortStrings(names)` (`golang.org/x/text/collate`) |
| Number display | `message.NewPrinter(language.Turkish).Sprintf("%.2f", x)` (`golang.org/x/text/message`) |

`strconv.ParseFloat` never accepts `"3,14"`: parse typed Turkish numbers explicitly.

## PHP

- **PHP < 8.2**: `strtolower/strtoupper/ucfirst/lcfirst/ucwords/stristr/strcasecmp` follow
  `setlocale(LC_CTYPE)`. `setlocale(LC_ALL, 'tr_TR.UTF-8')` made `strtolower('I')` → `ı`
  and famously broke class/method name resolution in frameworks. Since 8.2 these functions
  are ASCII-only and locale-insensitive.
- On **every** version they are byte-based: `strtoupper('şeker')` leaves `ş` alone.
- Fix pattern:
  - identifiers: leave `strtolower` (8.2+) or never set `LC_CTYPE` to Turkish;
    set only what you need: `setlocale(LC_TIME, 'tr_TR.UTF-8')`.
  - Turkish text: `mb_strtolower(str_replace(['I', 'İ'], ['ı', 'i'], $s), 'UTF-8')` and
    `mb_strtoupper(str_replace(['i', 'ı'], ['İ', 'I'], $s), 'UTF-8')`.
  - sorting: `Collator('tr_TR')` from ext-intl: `(new Collator('tr_TR'))->sort($names)`.
  - numbers: `NumberFormatter('tr_TR', NumberFormatter::DECIMAL)` for parse/format.
- `iconv('UTF-8', 'ASCII//TRANSLIT', $s)` for slugs depends on the C library and locale;
  `ı` may become `?` or vanish. Map Turkish letters with `strtr` first.

## Ruby

`upcase/downcase/capitalize/swapcase` are Unicode-default (invariant) since 2.4.
Turkish text: `s.downcase(:turkic)`, `s.upcase(:turkic)`, `s.capitalize(:turkic)`.
Rails `parameterize` uses `I18n.transliterate`; add Turkish rules
(`i18n.transliterate.rule` for `ı: "i"`, `İ: "I"` ...) or the slug loses `ı`.

## Swift

`uppercased()/lowercased()` are invariant. `localizedUppercase/localizedLowercase/localizedCapitalized`
follow `Locale.current` — a Turkish device turns `"id"` into `"İD"`. Identifiers: the plain
versions. Turkish text: `uppercased(with: Locale(identifier: "tr_TR"))`.
`String.compare(_:options:range:locale:)` and `localizedStandardCompare` for sorting names.
`NumberFormatter`/`DateFormatter` default to `Locale.current`: set `locale = Locale(identifier: "en_US_POSIX")`
for machine formats.

## SQL databases

- **PostgreSQL**: `lower()/upper()/ILIKE` use the collation of the expression (by default the
  database's `LC_COLLATE`/`LC_CTYPE`). A database created on a Turkish machine
  (`tr_TR.UTF-8`) lowers `'I'` to `'ı'`, so `lower(email) = lower($1)` and unique indexes on
  `lower(email)` stop matching for addresses with `I`. Check with `\l` or
  `SELECT datcollate, datctype FROM pg_database WHERE datname = current_database();`.
  For identifiers use `COLLATE "C"` or the `citext` extension on a non-Turkish database;
  for Turkish text use an explicit collation (e.g. ICU `"tr-x-icu"`).
- **MySQL/MariaDB**: equality and `LIKE` follow the column collation.
  `utf8mb4_turkish_ci` applies Turkish I rules (good for Turkish names, wrong for emails/codes);
  generic `_ci` collations do not. Use `_bin` or an ASCII collation for identifiers.
- **SQL Server**: `Turkish_CI_AS` makes `'FILE' = 'file'` false. Check
  `SELECT DATABASEPROPERTYEX(DB_NAME(), 'Collation')` and column collations.
- **SQLite**: `lower()/upper()` are ASCII-only by default (Turkish letters unchanged) unless the
  ICU extension is loaded; `LIKE` is ASCII case-insensitive only.

## Other locales with similar traps

| Locale | Trap |
|---|---|
| Azerbaijani (`az`) | same dotted/dotless I rules as Turkish |
| Lithuanian (`lt`) | lower-casing `I` with accents inserts a combining dot above |
| German (`de`) | `"ß".upper()` → `"SS"` (length changes); decimal comma |
| Greek (`el`) | final sigma `ς` vs `σ` when lower-casing; accents dropped in upper case |
| Most of continental Europe, Latin America, Russia | decimal comma, `.`/space/NBSP as group separator |
| Arabic/Persian | native digits `٣٫١٤` from `toLocaleString`, RTL marks in strings |
| Thai (`th`) | Buddhist calendar year (2569) from default date formatting |
