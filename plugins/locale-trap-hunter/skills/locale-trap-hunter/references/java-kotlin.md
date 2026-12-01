# Java & Kotlin

The JVM default locale comes from the OS (or `-Duser.language/-Duser.country`). A server
installed with Turkish Windows/Linux, or a container with `LANG=tr_TR.UTF-8`, silently
changes every API below.

## Traps and fixes

| Code | Under tr-TR | Identifier fix | Turkish-text fix |
|---|---|---|---|
| `s.toUpperCase()` | `"title"` → `"TİTLE"` | `s.toUpperCase(Locale.ROOT)` | `s.toUpperCase(TR)` |
| `s.toLowerCase()` | `"TITLE"` → `"tıtle"` | `s.toLowerCase(Locale.ROOT)` | `s.toLowerCase(TR)` |
| Kotlin `s.toUpperCase()` (deprecated) | same | `s.uppercase()` (invariant) | `s.uppercase(TR)` |
| Kotlin `s.capitalize()` | `"info"` → `"İnfo"` | `s.replaceFirstChar { it.titlecase(Locale.ROOT) }` | `...titlecase(TR)` |
| `String.format("%.2f", x)` | `"3,14"` | `String.format(Locale.ROOT, ...)` | `String.format(TR, ...)` for display |
| `"%.2f".format(x)` (Kotlin) | `"3,14"` | `"%.2f".format(Locale.ROOT, x)` | — |
| `new Scanner(in).nextDouble()` | rejects `3.14` | `scanner.useLocale(Locale.ROOT)` | `useLocale(TR)` for typed input |
| `NumberFormat.getInstance()` / `new DecimalFormat("#,##0.00")` | `1.234,50` | pass `Locale.ROOT` / `DecimalFormatSymbols.getInstance(Locale.ROOT)` | pass `TR` |
| `new SimpleDateFormat("dd MMM yyyy")`, `DateTimeFormatter.ofPattern("EEE")` | `Ara`, `Paz` | add `Locale.ROOT`/`Locale.ENGLISH` (HTTP dates need `ENGLISH`) | add `TR` |

`static final Locale TR = Locale.forLanguageTag("tr-TR");` (Java 19+: `Locale.of("tr", "TR")`).

Safe already (no fix needed): `Double.parseDouble`, `Integer.parseInt`, `BigDecimal(String)`,
`String.valueOf(double)`, `Character.toUpperCase(char)` (locale-independent, but see below),
`equalsIgnoreCase` (locale-independent — note `"tıtle".equalsIgnoreCase("TITLE")` is `true`,
because it compares per-char upper *and* lower case; fine for identifiers, too loose for Turkish text).

## Classic real-world failures

- `LogLevel.valueOf(name.toUpperCase())` → `No enum constant LogLevel.İNFO`.
- `header.toLowerCase().equals("content-type")`, `"ID".toLowerCase()` as a map key → lookups miss.
- `fileName.toLowerCase().endsWith(".ini")` / `".pdf"` checks ignore `.INI`.
- SQL built with `toUpperCase()` on keywords: `"insert"` → `"İNSERT"`.
- `String.format("%f", lat)` inside JSON/URLs/CSV → `"41,0082"` breaks parsers.

A value that is provably ASCII **without the letter i/I** (hex digits, base32 without I…) is
technically safe, but still add `Locale.ROOT` — it is free and stops the next reviewer asking.

## Turkish text done right

```java
static final Locale TR = Locale.forLanguageTag("tr-TR");
String lower = s.toLowerCase(TR);                    // "ILIK" -> "ılık"
Collator c = Collator.getInstance(TR);              // sorting names
names.sort(c);
boolean eq = a.toLowerCase(TR).equals(b.toLowerCase(TR));
String slug = Normalizer.normalize(
        s.toLowerCase(TR).replace('ı', 'i'), Normalizer.Form.NFKD)   // map ı BEFORE stripping
    .replaceAll("\\p{M}", "").replaceAll("[^a-z0-9]+", "-").replaceAll("^-|-$", "");
```

## Proving the fix (regression test)

```java
@Test
void enumParsingSurvivesTurkishLocale() {
    Locale saved = Locale.getDefault();
    try {
        Locale.setDefault(Locale.forLanguageTag("tr-TR"));
        assertEquals(LogLevel.INFO, LogLevel.parse("info"));
        assertEquals("3.14", PriceFormatter.forApi(3.14));
    } finally {
        Locale.setDefault(saved);
    }
}
```

Run the whole suite under Turkish: Maven `mvn test -DargLine="-Duser.language=tr -Duser.country=TR"`
(if `argLine` is already configured in the POM, append to it instead); Gradle:
`tasks.test { jvmArgs("-Duser.language=tr", "-Duser.country=TR") }`.

## Preventing regressions

- **forbidden-apis** (de.thetaphi) with bundled signatures `jdk-unsafe` fails the build on
  `toUpperCase()`, `String.format(String, …)`, default-locale `SimpleDateFormat` etc.
- **Error Prone** check `StringCaseLocaleUsage`.
- Kotlin: the deprecation warnings on `toUpperCase()/capitalize()` — turn warnings into errors.
