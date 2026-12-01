#!/usr/bin/env python3
"""
scan_locale_traps.py - find code that silently changes behaviour when the
process runs under a non-English locale (Turkish tr-TR / Azerbaijani az above
all: the dotted/dotless I problem, decimal commas, culture-dependent
formatting, sorting and slug generation).

Standard library only (Python 3.9+). MIT licensed. Regex based: it finds *candidates*.
Every finding still needs a human/Claude judgement about what the string is
(identifier vs. human text vs. data format) - see SKILL.md.

Usage:
    python scan_locale_traps.py PATH [PATH ...]
        [--min-severity low|medium|high]   (default: medium)
        [--format markdown|json]           (default: markdown)
        [--fail-on low|medium|high]        exit 1 if a finding at/above this
        [--exclude GLOB ...]               extra path globs to skip
        [--max-per-rule N]                 cap listed locations per rule (default 50)

Suppress a single line by adding the marker  locale-ok  in a comment on it.
"""
from __future__ import annotations

import argparse
import fnmatch
import json
import os
import re
import sys
from typing import Callable, Dict, Iterable, List, Optional

SEVERITIES = ["low", "medium", "high"]
SEV_RANK = {s: i for i, s in enumerate(SEVERITIES)}

LANG_BY_EXT = {
    ".java": "java",
    ".kt": "kotlin", ".kts": "kotlin",
    ".cs": "csharp",
    ".js": "js", ".jsx": "js", ".mjs": "js", ".cjs": "js",
    ".ts": "js", ".tsx": "js", ".mts": "js", ".cts": "js",
    ".vue": "js", ".svelte": "js",
    ".py": "python",
    ".go": "go",
    ".php": "php",
    ".rb": "ruby",
    ".swift": "swift",
    ".sql": "sql",
}

SKIP_DIRS = {
    ".git", ".hg", ".svn", "node_modules", "bower_components", "vendor",
    "dist", "build", "out", "target", "bin", "obj", ".next", ".nuxt",
    ".venv", "venv", "env", "__pycache__", ".tox", ".mypy_cache",
    ".pytest_cache", ".gradle", ".idea", ".vscode", "coverage", "Pods",
    "site-packages", ".terraform",
}
SKIP_FILE_GLOBS = ["*.min.js", "*.bundle.js", "*.map", "*.d.ts"]
MAX_FILE_BYTES = 2_000_000
SUPPRESS_MARKER = "locale-ok"

ALL_CODE = {"java", "kotlin", "csharp", "js", "python", "go", "php", "ruby", "swift", "sql"}


class Rule:
    def __init__(self, rid: str, langs: Iterable[str], pattern: str, severity: str,
                 title: str, fix: str, check: Optional[Callable[[re.Match, str], bool]] = None,
                 flags: int = 0):
        self.id = rid
        self.langs = set(langs)
        self.regex = re.compile(pattern, flags)
        self.severity = severity
        self.title = title
        self.fix = fix
        self.check = check


# ---------------------------------------------------------------- helpers

_FLOAT_SPEC = re.compile(r"%[-#+ 0(,]*\d*(?:\.\d+)?[eEfgG]|%[-#+ 0(]*,")


def _format_literal_has_locale_sensitive_spec(m: re.Match, line: str) -> bool:
    """String.format("...%.2f...") / "...%,d...".format(x): only flag when the
    literal really contains a float or grouping conversion."""
    lit = m.group("lit")
    return bool(_FLOAT_SPEC.search(lit))


def _date_pattern_has_text_fields(m: re.Match, line: str) -> bool:
    """Only month/day names and AM/PM change with the locale."""
    lit = m.group("lit")
    return bool(re.search(r"MMM|E|a", lit))


def _args_lack_culture(m: re.Match, line: str) -> bool:
    rest = line[m.end():]
    # look at the remainder of the call on this line
    depth, args = 1, []
    for ch in rest:
        if ch == "(":
            depth += 1
        elif ch == ")":
            depth -= 1
            if depth == 0:
                break
        args.append(ch)
    text = "".join(args)
    return not re.search(r"Culture|FormatProvider|NumberFormatInfo|DateTimeFormatInfo|provider|Invariant",
                         text, re.I)


def _is_turkish_setlocale(m: re.Match, line: str) -> bool:
    return bool(re.search(r"['\"](tr|az)([_-][A-Za-z]+)?(\.[\w-]+)?['\"]", line))


# ---------------------------------------------------------------- rules

RULES: List[Rule] = [
    # ---------------- Java / Kotlin
    Rule("JV-CASE", {"java", "kotlin"}, r"\.to(?:Upper|Lower)Case\(\s*\)", "high",
         "Case conversion uses the JVM default locale (tr-TR: \"title\" -> \"TİTLE\", \"TITLE\" -> \"tıtle\")",
         "Identifier/key/enum/header/extension -> toUpperCase(Locale.ROOT). Turkish human text -> "
         "toUpperCase(Locale.forLanguageTag(\"tr-TR\")). Kotlin: use .uppercase()/.lowercase() (locale-invariant)."),
    Rule("KT-CAPITALIZE", {"kotlin"}, r"\.(?:de)?capitalize\(\s*\)", "medium",
         "Deprecated capitalize()/decapitalize() use the default locale",
         "replaceFirstChar { it.titlecase(Locale.ROOT) } for identifiers; pass a tr-TR Locale for Turkish text."),
    Rule("JV-FORMAT", {"java"},
         r"String\.format\(\s*\"(?P<lit>(?:[^\"\\]|\\.)*)\"", "medium",
         "String.format without a Locale: floats/grouping follow the default locale (tr-TR: 3.14 -> \"3,14\")",
         "Machine output (JSON, CSV, SQL, URLs, logs parsed later) -> String.format(Locale.ROOT, ...). "
         "Display to Turkish users -> String.format(trLocale, ...).",
         check=_format_literal_has_locale_sensitive_spec),
    Rule("KT-FORMAT", {"kotlin"},
         r"\"(?P<lit>(?:[^\"\\]|\\.)*)\"\.format\(", "medium",
         "\"...\".format(...) without a Locale: floats/grouping follow the default locale",
         "Use String.format(Locale.ROOT, ...) or \"%.2f\".format(Locale.ROOT, x).",
         check=_format_literal_has_locale_sensitive_spec),
    Rule("JV-SCANNER-NUM", {"java", "kotlin"}, r"\.next(?:Double|Float|BigDecimal)\(\s*\)", "medium",
         "Scanner number parsing uses the default locale (tr-TR expects \"3,14\", rejects \"3.14\")",
         "scanner.useLocale(Locale.ROOT) for machine input."),
    Rule("JV-NUMFMT", {"java", "kotlin"},
         r"NumberFormat\.get(?:Number|Currency|Percent|Integer)?Instance\(\s*\)|new\s+DecimalFormat\(\s*\"[^\"]*\"\s*\)|DecimalFormat\(\s*\"[^\"]*\"\s*\)",
         "medium",
         "NumberFormat/DecimalFormat with the default locale (decimal & grouping separators change)",
         "Pass Locale.ROOT (machine) or a tr-TR Locale (display); for DecimalFormat use "
         "new DecimalFormat(pattern, DecimalFormatSymbols.getInstance(Locale.ROOT))."),
    Rule("JV-DATEFMT", {"java", "kotlin"},
         r"(?:new\s+SimpleDateFormat|SimpleDateFormat|DateTimeFormatter\.ofPattern)\(\s*\"(?P<lit>[^\"]*)\"\s*\)",
         "medium",
         "Date pattern with month/day names or AM/PM but no Locale (tr-TR: \"Dec\" -> \"Ara\")",
         "Add Locale.ROOT/Locale.ENGLISH for machine formats (HTTP dates, logs, file names); tr-TR for display.",
         check=_date_pattern_has_text_fields),

    # ---------------- C# / .NET
    Rule("CS-CASE", {"csharp"}, r"\.To(?:Upper|Lower)\(\s*\)", "high",
         "ToUpper()/ToLower() use CurrentCulture (tr-TR: \"file\" -> \"FİLE\")",
         "Identifiers -> ToUpperInvariant()/ToLowerInvariant(). Turkish text -> ToUpper(CultureInfo.GetCultureInfo(\"tr-TR\")). "
         "Analyzers: CA1304, CA1311."),
    Rule("CS-CMP-CULTURE", {"csharp"},
         r"(?:StringComparison|StringComparer)\.CurrentCulture(?:IgnoreCase)?|string\.Compare\([^;]*,\s*true\s*\)|String\.Compare\([^;]*,\s*true\s*\)",
         "high",
         "Culture-sensitive comparison (tr-TR: \"FILE\" vs \"file\" are NOT equal ignoring case)",
         "Identifiers -> StringComparison.OrdinalIgnoreCase / StringComparer.OrdinalIgnoreCase. "
         "Turkish text -> explicit tr-TR CultureInfo.CompareInfo. Analyzers: CA1309, CA1310."),
    Rule("CS-PARSE-NUM", {"csharp"}, r"\b(?:double|float|decimal|Double|Single|Decimal)\.(?:Try)?Parse\(", "medium",
         "Number parsing without IFormatProvider uses CurrentCulture (tr-TR: \"3.14\" -> 314 or failure)",
         "Machine input -> CultureInfo.InvariantCulture; Turkish user input -> CultureInfo.GetCultureInfo(\"tr-TR\"). Analyzer: CA1305.",
         check=_args_lack_culture),
    Rule("CS-CONVERT-NUM", {"csharp"}, r"\bConvert\.To(?:Double|Decimal|Single)\(", "medium",
         "Convert.ToDouble/ToDecimal(string) uses CurrentCulture",
         "Pass CultureInfo.InvariantCulture (machine) or tr-TR (user input).",
         check=_args_lack_culture),
    Rule("CS-PARSE-DATE", {"csharp"}, r"\bDateTime(?:Offset)?\.(?:Try)?Parse(?:Exact)?\(", "medium",
         "DateTime parsing without IFormatProvider uses CurrentCulture (day/month order, names)",
         "Pass CultureInfo.InvariantCulture and an explicit format for machine data.",
         check=_args_lack_culture),
    Rule("CS-TOSTRING-NUM", {"csharp"}, r"\.ToString\(\s*\"[NnFfCcPpEeGg0#][^\"]*\"\s*\)", "medium",
         "Numeric ToString(format) without culture (tr-TR: 3.5.ToString(\"F2\") -> \"3,50\")",
         "Machine output -> ToString(fmt, CultureInfo.InvariantCulture)."),
    Rule("CS-STARTSWITH", {"csharp"}, r"\.(?:StartsWith|EndsWith|IndexOf|LastIndexOf)\(\s*\"[^\"]*\"\s*\)", "low",
         "string overloads of StartsWith/EndsWith/IndexOf are culture-sensitive",
         "Identifiers -> add StringComparison.Ordinal (or OrdinalIgnoreCase). Analyzer: CA1310."),

    # ---------------- JavaScript / TypeScript
    Rule("JS-LOCALE-CASE", {"js"}, r"\.toLocale(?:Upper|Lower)Case\(\s*\)", "medium",
         "toLocaleUpperCase()/toLocaleLowerCase() with no locale: engine/host dependent "
         "(the spec uses the host default locale, so Turkish users may get \"TİTLE\")",
         "Identifiers -> toUpperCase()/toLowerCase() (locale-invariant in JS). Turkish text -> toLocaleUpperCase('tr-TR')."),
    Rule("JS-LOCALE-STRING", {"js"}, r"\.toLocale(?:String|DateString|TimeString)\(\s*\)", "medium",
         "toLocaleString()/toLocaleDateString() with no locale: output differs per user/server",
         "Display -> pass an explicit locale ('tr-TR') and options. Data (API, CSV, storage, keys) -> "
         "use toISOString()/String(n)/toFixed() instead."),
    Rule("JS-INTL-DEFAULT", {"js"}, r"new\s+Intl\.(?:NumberFormat|DateTimeFormat|Collator|PluralRules)\(\s*\)", "medium",
         "Intl formatter/collator with the runtime default locale",
         "Pass the locale explicitly, e.g. new Intl.Collator('tr')."),
    Rule("JS-LOCALECOMPARE", {"js"}, r"\.localeCompare\(\s*[^,()]+(?:\([^()]*\))?\s*\)", "medium",
         "localeCompare(b) with no locale: sort order depends on the runtime",
         "Turkish text -> a.localeCompare(b, 'tr') or one shared new Intl.Collator('tr'). "
         "Identifiers -> plain comparison (a < b ? -1 : a > b ? 1 : 0)."),
    Rule("JS-SLUG-NFD", {"js"}, r"\.normalize\(\s*['\"]NFK?D['\"]\s*\)", "medium",
         "NFD/NFKD + strip-diacritics slug/search: 'ı' has no decomposition and is usually deleted later "
         "(\"Işık\" -> \"sk\"/\"-k\")",
         "Map Turkish letters explicitly before stripping (ı->i, İ->i, ş->s, ğ->g, ç->c, ö->o, ü->u). "
         "See assets/tr-text.mjs trSlugify."),
    Rule("JS-CASE-TEXT", {"js"}, r"\.to(?:Upper|Lower)Case\(\s*\)", "low",
         "Locale-invariant case conversion: correct for identifiers, wrong for Turkish text "
         "(\"ILIK\".toLowerCase() -> \"ilik\", \"İ\".toLowerCase() -> i + combining dot (2 chars))",
         "Only if the value is Turkish human text (names, titles, search terms): toLocaleLowerCase('tr-TR') or trLower()."),
    Rule("JS-PARSEFLOAT", {"js"}, r"\bparseFloat\(|\bNumber\.parseFloat\(", "low",
         "parseFloat stops at a comma: Turkish input \"3,14\" -> 3, \"1.234,56\" -> 1.234",
         "If the input is typed by Turkish users, parse with parseTrNumber() (assets/tr-text.mjs) or a locale-aware parser."),

    # ---------------- Python
    Rule("PY-ASCII-IGNORE", {"python"},
         r"\.encode\(\s*['\"]ascii['\"]\s*,\s*(?:errors\s*=\s*)?['\"]ignore['\"]\s*\)", "medium",
         "encode('ascii', 'ignore') silently deletes letters without a decomposition: 'ı' (and ß, ø, æ, đ ...) "
         "(\"Işık\" -> \"Isk\")",
         "Transliterate Turkish letters explicitly first (see assets/tr_text.py tr_slugify)."),
    Rule("PY-SETLOCALE", {"python"}, r"\blocale\.setlocale\(", "medium",
         "locale.setlocale changes process-wide state (locale.atof, strftime names, '{:n}', sorting via strxfrm)",
         "Avoid global setlocale in libraries/servers; format/parse with explicit helpers (Babel, tr_text.py)."),
    Rule("PY-LOCALE-FUNCS", {"python"}, r"\blocale\.(?:atof|atoi|format_string|currency|str|strxfrm|strcoll)\(", "medium",
         "locale-module function: result depends on whatever setlocale was last called with",
         "Use explicit parsing/formatting for a known locale (e.g. parse_tr_number, Babel)."),
    Rule("PY-STRFTIME-NAMES", {"python"}, r"strftime\(\s*[rbf]?['\"][^'\"]*%[aAbBcxXp]", "low",
         "strftime with %a/%A/%b/%B/%c/%x/%X/%p: names change with the process locale",
         "Machine output -> numeric fields or isoformat(); Turkish display -> explicit month/day name tables or Babel."),
    Rule("PY-CASE-TEXT", {"python"}, r"\.(?:lower|upper|casefold|capitalize|title)\(\s*\)", "low",
         "Unicode-default casing: wrong for Turkish text (\"ILIK\".lower() -> \"ilik\", \"İ\".lower() is 2 chars)",
         "Only if the value is Turkish human text: tr_lower()/tr_upper()/tr_casefold() from assets/tr_text.py."),

    # ---------------- Go
    Rule("GO-TITLE", {"go"}, r"\bstrings\.Title\(", "medium",
         "strings.Title is deprecated and not language-aware",
         "cases.Title(language.Turkish).String(s) (golang.org/x/text/cases) for Turkish text; "
         "cases.Title(language.Und) otherwise."),
    Rule("GO-CASE-TEXT", {"go"}, r"\bstrings\.To(?:Upper|Lower)\(", "low",
         "Locale-invariant casing: fine for identifiers, wrong for Turkish text",
         "Turkish text -> strings.ToUpperSpecial(unicode.TurkishCase, s) / ToLowerSpecial, or x/text/cases with language.Turkish."),
    Rule("GO-SORT-STRINGS", {"go"}, r"\bsort\.Strings\(|\bslices\.Sort\(", "low",
         "Byte-order sort: Ç Ğ İ Ö Ş Ü sort after z",
         "Turkish text -> collate.New(language.Turkish).SortStrings(xs) (golang.org/x/text/collate)."),

    # ---------------- PHP
    Rule("PHP-SETLOCALE-TR", {"php"}, r"\bsetlocale\(\s*LC_(?:ALL|CTYPE)\b", "high",
         "setlocale(LC_CTYPE/LC_ALL, 'tr...'): on PHP < 8.2 strtolower/strtoupper/ucfirst become Turkish-aware "
         "and break identifiers (class names, keys, 'I' -> 'ı')",
         "Do not set LC_CTYPE to Turkish; set only LC_TIME/LC_MONETARY if needed, or upgrade to PHP >= 8.2.",
         check=_is_turkish_setlocale),
    Rule("PHP-BYTE-CASE", {"php"}, r"\b(?:strtolower|strtoupper|ucfirst|lcfirst|ucwords)\(", "medium",
         "Byte-based casing: leaves Ç Ğ İ Ö Ş Ü untouched in UTF-8 text; locale-dependent before PHP 8.2",
         "Identifiers: fine on PHP >= 8.2. Turkish text: str_replace(['I','İ'], ['ı','i'], $s) then mb_strtolower($s, 'UTF-8')."),

    # ---------------- Ruby
    Rule("RB-CASE-TEXT", {"ruby"}, r"\.(?:upcase|downcase|capitalize|swapcase)\b(?!\s*\(\s*:turkic)", "low",
         "Unicode-default casing: wrong for Turkish text",
         "Turkish text -> s.downcase(:turkic) / s.upcase(:turkic)."),

    # ---------------- Swift
    Rule("SW-LOCALIZED-CASE", {"swift"}, r"\.localized(?:Uppercase|Lowercase|Capitalized)\b", "high",
         "localizedUppercase/Lowercase use Locale.current (Turkish device: \"id\" -> \"İD\")",
         "Identifiers -> uppercased()/lowercased(). Turkish text -> uppercased(with: Locale(identifier: \"tr_TR\"))."),

    # ---------------- SQL (in .sql files and in SQL strings inside code)
    Rule("SQL-CASE-COLLATION", ALL_CODE, r"\b(?:LOWER|UPPER)\(|\bILIKE\b", "low",
         "SQL LOWER/UPPER/ILIKE follow the database/column collation (a tr_TR LC_CTYPE database lowers 'I' to 'ı')",
         "Check the DB/column collation; compare identifiers (emails, usernames, codes) with a deterministic "
         "collation (\"C\"/ binary) or normalise in the application."),

    # ---------------- generic
    Rule("GEN-ASCII-LETTERS", ALL_CODE, r"\[(?=[^\]\n]*a-z)(?=[^\]\n]*A-Z)[^\]\n]*\]", "low",
         "ASCII-only letter class [a-zA-Z]: rejects ç ğ ı İ ö ş ü",
         "If it validates names/addresses/free text, use \\p{L} (JS: /u flag; Java/.NET/PCRE support \\p{L}) "
         "or an explicit Turkish class [a-zA-ZçğıöşüÇĞİÖŞÜ]."),
]

COMMENT_PREFIXES = {
    "python": ("#",), "ruby": ("#",), "sql": ("--",),
    "php": ("//", "#", "*", "/*"),
}
DEFAULT_COMMENT_PREFIXES = ("//", "*", "/*")
TRAILING_COMMENT = {"python": "#", "ruby": "#", "sql": "--"}  # everything else: "//"


def strip_trailing_comment(line: str, lang: str) -> str:
    """Cut a trailing line comment that is outside string literals, so that
    code mentioned in comments ("// was parseFloat(x)") is not reported."""
    marker = TRAILING_COMMENT.get(lang, "//")
    quote = None
    i = 0
    while i < len(line):
        ch = line[i]
        if quote:
            if ch == "\\":
                i += 2
                continue
            if ch == quote:
                quote = None
        elif ch in "\"'`":
            quote = ch
        elif line.startswith(marker, i):
            # "//" right after ":" is almost always a URL inside an unquoted context (e.g. regex)
            if marker == "//" and i > 0 and line[i - 1] == ":":
                i += 2
                continue
            return line[:i]
        i += 1
    return line


# ---------------------------------------------------------------- scanning

def iter_files(paths: List[str], excludes: List[str]):
    for p in paths:
        if os.path.isfile(p):
            yield p
            continue
        for root, dirs, files in os.walk(p):
            dirs[:] = [d for d in dirs if d not in SKIP_DIRS and not d.startswith(".")]
            for f in files:
                yield os.path.join(root, f)


def is_excluded(path: str, excludes: List[str]) -> bool:
    norm = path.replace("\\", "/")
    name = os.path.basename(path)
    for g in SKIP_FILE_GLOBS + excludes:
        if fnmatch.fnmatch(name, g) or fnmatch.fnmatch(norm, g) or fnmatch.fnmatch(norm, "*/" + g):
            return True
    return False


def scan_file(path: str, lang: str, min_rank: int) -> List[dict]:
    try:
        if os.path.getsize(path) > MAX_FILE_BYTES:
            return []
        with open(path, "r", encoding="utf-8", errors="replace") as fh:
            lines = fh.readlines()
    except OSError:
        return []
    prefixes = COMMENT_PREFIXES.get(lang, DEFAULT_COMMENT_PREFIXES)
    rules = [r for r in RULES if lang in r.langs and SEV_RANK[r.severity] >= min_rank]
    out = []
    for i, raw in enumerate(lines, 1):
        line = raw.rstrip("\n")
        stripped = line.lstrip()
        if not stripped or stripped.startswith(prefixes) or SUPPRESS_MARKER in line:
            continue
        line = strip_trailing_comment(line, lang)
        taken_spans = []
        for rule in rules:
            for m in rule.regex.finditer(line):
                if rule.check and not rule.check(m, line):
                    continue
                # a more specific rule already reported this exact spot
                if any(a <= m.start() < b for a, b in taken_spans):
                    continue
                taken_spans.append((m.start(), m.end()))
                out.append({
                    "rule": rule.id,
                    "severity": rule.severity,
                    "lang": lang,
                    "file": path.replace("\\", "/"),
                    "line": i,
                    "col": m.start() + 1,
                    "code": stripped[:200],
                    "title": rule.title,
                    "fix": rule.fix,
                })
                break  # one hit per rule per line is enough
    return out


def main(argv: Optional[List[str]] = None) -> int:
    ap = argparse.ArgumentParser(description="Find locale-dependent string/number/date bugs (Turkish I problem etc.).")
    ap.add_argument("paths", nargs="+")
    ap.add_argument("--min-severity", choices=SEVERITIES, default="medium")
    ap.add_argument("--format", choices=["markdown", "json"], default="markdown")
    ap.add_argument("--fail-on", choices=SEVERITIES)
    ap.add_argument("--exclude", nargs="*", default=[])
    ap.add_argument("--max-per-rule", type=int, default=50)
    args = ap.parse_args(argv)

    # Rules are sorted high -> low so that, on the same spot, the most specific/severe rule wins
    RULES.sort(key=lambda r: -SEV_RANK[r.severity])
    min_rank = SEV_RANK[args.min_severity]

    findings: List[dict] = []
    files_scanned = 0
    langs_seen: Dict[str, int] = {}
    for path in iter_files(args.paths, args.exclude):
        ext = os.path.splitext(path)[1].lower()
        lang = LANG_BY_EXT.get(ext)
        if not lang or is_excluded(path, args.exclude):
            continue
        files_scanned += 1
        langs_seen[lang] = langs_seen.get(lang, 0) + 1
        findings.extend(scan_file(path, lang, min_rank))

    findings.sort(key=lambda f: (-SEV_RANK[f["severity"]], f["rule"], f["file"], f["line"]))
    counts = {s: sum(1 for f in findings if f["severity"] == s) for s in SEVERITIES}

    if args.format == "json":
        json.dump({"files_scanned": files_scanned, "languages": langs_seen,
                   "min_severity": args.min_severity, "counts": counts,
                   "findings": findings}, sys.stdout, ensure_ascii=False, indent=2)
        sys.stdout.write("\n")
    else:
        print_markdown(findings, files_scanned, langs_seen, counts, args)

    if args.fail_on:
        threshold = SEV_RANK[args.fail_on]
        if any(SEV_RANK[f["severity"]] >= threshold for f in findings):
            return 1
    return 0


def print_markdown(findings, files_scanned, langs_seen, counts, args):
    w = sys.stdout.write
    langs = ", ".join(f"{k} ({v})" for k, v in sorted(langs_seen.items())) or "none"
    w("# Locale trap scan\n\n")
    w(f"Scanned **{files_scanned}** files: {langs}. Minimum severity: `{args.min_severity}`.\n\n")
    w(f"Findings: **{counts['high']} high**, **{counts['medium']} medium**, **{counts['low']} low**.\n\n")
    if not findings:
        w("No candidates found at this severity. "
          "(Re-run with `--min-severity low` to include Turkish-text-only checks.)\n")
        return
    by_rule: Dict[str, List[dict]] = {}
    for f in findings:
        by_rule.setdefault(f["rule"], []).append(f)
    for sev in reversed(SEVERITIES):
        rules = [r for r, fs in by_rule.items() if fs[0]["severity"] == sev]
        if not rules:
            continue
        w(f"## {sev.upper()}\n\n")
        for rid in rules:
            fs = by_rule[rid]
            w(f"### {rid} — {fs[0]['title']} ({len(fs)})\n\n")
            for f in fs[: args.max_per_rule]:
                w(f"- `{f['file']}:{f['line']}` — `{f['code'].replace('`', 'ˋ')}`\n")
            if len(fs) > args.max_per_rule:
                w(f"- … {len(fs) - args.max_per_rule} more\n")
            w(f"\n**Fix:** {fs[0]['fix']}\n\n")


if __name__ == "__main__":
    # make sure Turkish characters print on Windows consoles too
    try:
        sys.stdout.reconfigure(encoding="utf-8")  # type: ignore[attr-defined]
    except Exception:
        pass
    sys.exit(main())
