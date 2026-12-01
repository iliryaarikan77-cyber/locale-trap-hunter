---
name: locale-trap-hunter
description: Finds and fixes locale-dependent bugs, meaning code that works on an English machine but silently breaks when the OS, JVM, .NET culture, browser or database locale is Turkish (tr-TR/az) or another non-English locale. Covers the Turkish dotted/dotless I problem ("title".toUpperCase() becomes "TİTLE", enum valueOf/header/email/key mismatches), decimal-comma parsing ("3,14" becomes 3), culture-dependent number/date output in data, wrong Turkish sorting and search, slugs that drop ı, and ASCII-only name validation. Use it whenever the user mentions Turkish characters (ı İ ş ğ ç ö ü), "Türkçe karakter sorunu", I/ı/İ bugs, Locale.ROOT, InvariantCulture, CultureInfo, toUpperCase/ToLower/toLocaleUpperCase, decimal separator problems, bugs that only happen on a Turkish server, PC or customer, or an audit before launching in Turkey, even if they never say "locale".
license: MIT
---

# Locale Trap Hunter

Some string, number and date APIs quietly read the *process* locale. On a developer's
English machine they behave. On a Turkish Windows server, in a `tr_TR.UTF-8` container,
in a Turkish user's browser, or against a database created on a Turkish machine, the same
code returns different results. Nothing throws until much later, far from the cause:

- `"info".toUpperCase()` → `"İNFO"` → `No enum constant LogLevel.İNFO`
- `"FILE".ToLower()` → `"fıle"` → the `.ini`/header/permission check never matches
- `double.Parse("3.14")` → `314`, and `parseFloat("3,14")` → `3`
- `String.format("%.2f", 41.0)` → `"41,00"` written into JSON, CSV or a URL
- `"Işık".encode('ascii','ignore')` → slug `"isk"`, and `"ILIK".lower()` → `"ilik"`, so search misses

Turkish is the sharpest case because it has **four** I letters (`I ı İ i`), and its
upper/lower pairs differ from every other Latin-script language. The same method also
catches decimal-comma, date-name and collation traps in German, French, Russian, Arabic and
other locales.

## The one judgement that matters

The scanner finds candidates. For each one, decide **what the string is**, because
the fix goes in opposite directions:

| Kind of value | Examples | Correct behaviour | Typical fix |
|---|---|---|---|
| **Identifier / protocol** | enum names, config keys, HTTP headers, file extensions, SQL keywords, JSON field names, emails, usernames, codes, hex | must be identical everywhere, so locale-**invariant** | `Locale.ROOT`, `ToUpperInvariant`, `OrdinalIgnoreCase`, plain `toUpperCase()` in JS/Python |
| **Machine data format** | numbers and dates in JSON, CSV, SQL, URLs, logs, file names, cache keys | fixed and parseable | `Locale.ROOT` / `InvariantCulture`, ISO-8601, `toFixed`, `toISOString` |
| **Human Turkish text** | person names, titles, search queries, slugs, typed prices and dates, sorted lists shown to users | Turkish rules on purpose | explicit `tr-TR` locale, or the helpers in `assets/` |

Most bugs are an identifier being treated as human text (the default-locale APIs) or human
Turkish text being treated as an identifier (invariant APIs on Turkish names). When the
code doesn't make the kind clear, read the callers. A value that flows into `valueOf`,
`equals`, a map lookup, a header or SQL is an identifier.

## Workflow

### 1. Scan

The scanner lives in `scripts/` next to this SKILL.md (in a Claude Code plugin install that
is `${CLAUDE_PLUGIN_ROOT}/skills/locale-trap-hunter/scripts/`):

```bash
python <this-skill-dir>/scripts/scan_locale_traps.py <repo-or-folder> --min-severity medium
```

- Needs Python 3.9+ with the standard library only. It covers Java, Kotlin, C#, JS/TS (incl. Vue/Svelte), Python, Go,
  PHP, Ruby, Swift and SQL, and skips `node_modules`, `build`, `vendor` and similar folders.
- Severities: **high** means identifiers break under a Turkish default locale. **medium** means
  number/date parsing or formatting depends on the culture, or text is lost. **low** only matters if
  the value is human Turkish text (invariant casing, ASCII-only regex, byte-order sort).
- Use `--min-severity low` when the complaint is about Turkish *content*: names, search,
  slugs, sorting or prices. Otherwise start at `medium` to keep the noise down.
- `--format json` gives machine-readable output, and `--fail-on high` exits with 1 for CI.
- The scanner is regex-based and line-based. Calls split across lines, or wrapped in helpers, can
  slip through. When the user describes a symptom, also grep for the call sites that the symptom
  implies (see the table below).
- If Python isn't available, grep for the patterns listed in the language reference instead.

### 2. Triage every finding

For each candidate, open the code. Classify the value with the table above, then pick one:
**fix**, **fix + test**, or **dismiss with a one-line reason**. Example: "`hex.toUpperCase()` only sees
0-9a-f, which has no i, so it's safe. Added `Locale.ROOT` anyway for consistency." Don't fix
blindly. Changing Turkish display text to invariant casing creates a new bug.

### 3. Fix

Read only the reference for the languages you're touching:

- `references/java-kotlin.md`: JVM default locale, forbidden-apis/Error Prone.
- `references/dotnet.md`: CurrentCulture, CA1304/1305/1309/1310/1311, and the InvariantGlobalization CI blind spot.
- `references/javascript.md`: `toLocale*`, Intl, parseFloat, slugs, SSR hydration.
- `references/python.md`: casing, `encode('ascii','ignore')`, the `locale` module, search keys.
- `references/other-languages.md`: Go, PHP (<8.2 `setlocale`), Ruby, Swift, PostgreSQL/MySQL/SQL Server collations, and other locales (az, lt, de, el).

Rules of thumb:
- Make the smallest change that fixes the root cause, keeping existing behaviour for non-Turkish users.
- When the same Turkish-text operation appears in several places, add one helper module
  instead of repeating the logic. `assets/tr_text.py` and `assets/tr-text.mjs` are tested and
  dependency-free (`tr_lower/trLower`, `tr_upper`, `tr_equals_ignore_case`, `tr_sort_key/trCompare`,
  `tr_slugify/trSlugify`, `parse_tr_number/parseTrNumber`, `format_tr_number/formatTrNumber`).
  Copy one into the project rather than importing from the skill folder.
- Fix stored data where needed. Slugs or search keys already saved with the old logic may need a
  migration or redirect. Mention this instead of silently changing URLs.

### 4. Prove it

Add a regression test that runs the fixed code **under a Turkish default locale** with
these golden inputs (each one breaks a different assumption):

| Input | Why |
|---|---|
| `"title"`, `"info"`, `"file"`, `"id"` | lower-case `i` turns into `İ` under Turkish upper-casing |
| `"TITLE"`, `"FILE"`, `"LIST"` | `I` turns into `ı` under Turkish lower-casing |
| `"ILIK"` ↔ `"ılık"`, `"İSTANBUL"` ↔ `"istanbul"` | correct Turkish case pairs |
| `"Işık ve Gölge"` | `ı` vanishes in naive slugs |
| `"Çağrı Öztürk"` | ASCII-only name validation, sorting |
| `"3,14"`, `"1.234,56"`, `3.14` printed | decimal comma and group separator |

How to force the locale in tests (JVM flags, `CultureInfo.CurrentCulture`, `LC_ALL`, Playwright
`locale`, pytest fixture) is in each language reference. Run the tests if the environment allows
it, and say clearly if you couldn't.

### 5. Prevent

Suggest the cheapest guardrail for the stack: .NET analyzers CA1304/CA1305/CA1309/CA1310/CA1311,
Java forbidden-apis (`jdk-unsafe`) or Error Prone `StringCaseLocaleUsage`, an ESLint rule against
no-arg `toLocale*Case()`, or this scanner in CI (`--fail-on high`).

## Symptom → likely cause

| What the user sees | Look at |
|---|---|
| Works everywhere except one server/customer/PC (often Turkish Windows) | default-locale casing (`toUpperCase()`, `ToLower()`), `CurrentCulture` comparisons |
| `No enum constant ...İ...` / `Requested value 'İ...' was not found` | `valueOf(x.toUpperCase())`, `Enum.Parse(x.ToUpper())` |
| Login fails for emails or usernames containing `I`, duplicate-account check misses | `toLowerCase()` on emails, DB `lower()` with a Turkish collation, `utf8mb4_turkish_ci` |
| Prices ×100 or truncated (`1.234,56` → `1.234`, `3.14` → `314`) | `parseFloat`, `double.Parse` without culture, `Scanner.nextDouble` |
| Broken JSON/CSV/URLs/SQL with `41,0082` | `String.format`, `ToString("F2")`, `toLocaleString()` used for data |
| Turkish titles produce odd slugs (`-k-ve-golge`) | NFKD + ascii-ignore, NFD strip + `[^a-z0-9]` |
| Searching `ılık` doesn't find `ILIK` (or `istanbul` doesn't find `İSTANBUL`) | invariant `lower()` on Turkish text, `"İ".lower()` being 2 characters |
| Ç, Ş, Ö, Ü names sorted at the end | default sort, `localeCompare` without `'tr'` |
| "Ad Soyad geçersiz" for Turkish names | `[a-zA-Z]` validation |
| Hydration mismatch only for Turkish visitors | `toLocaleString()` without a locale in SSR |
| PHP app breaks after `setlocale(LC_ALL, 'tr_TR')` | PHP < 8.2 locale-aware `strtolower` on class names and keys |
| CI green, production broken (.NET) | `InvariantGlobalization` / `DOTNET_SYSTEM_GLOBALIZATION_INVARIANT=1` in CI images |

## Report format

Answer in the user's language. Use this structure:

```
## Locale trap report: <project/scope>

**Root cause** (if a symptom was reported): one or two sentences, file:line.

### Fixed
| # | Location | Problem under tr-TR | Kind | Fix |
|---|---|---|---|---|

### Dismissed (not a bug)
- file:line: reason

### Tests
What was added, the command, and pass/fail (or why tests could not be run).

### Follow-ups
Data migration, linter/CI guardrail, places the scanner cannot see (DB collation, config).
```

Keep it short. The table carries the detail, and the user should be able to review every
change from it.
