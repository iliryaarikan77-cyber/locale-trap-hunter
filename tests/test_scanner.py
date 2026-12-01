"""Run from the repository root:  python -m unittest discover -s tests"""
import io
import json
import os
import sys
import unittest
from contextlib import redirect_stdout

HERE = os.path.dirname(os.path.abspath(__file__))
SKILL_DIR = os.path.join(HERE, "..", "plugins", "locale-trap-hunter", "skills", "locale-trap-hunter")
sys.path.insert(0, os.path.join(SKILL_DIR, "scripts"))
import scan_locale_traps as scanner  # noqa: E402

FIX = os.path.join(HERE, "fixtures")


def run(path, *extra):
    buf = io.StringIO()
    with redirect_stdout(buf):
        code = scanner.main([path, "--format", "json", *extra])
    return code, json.loads(buf.getvalue())


EXPECTED = {
    "Bad.java": {"JV-CASE", "JV-FORMAT", "JV-SCANNER-NUM", "JV-NUMFMT", "JV-DATEFMT"},
    "Bad.kt": {"JV-CASE", "KT-CAPITALIZE", "KT-FORMAT"},
    "Bad.cs": {"CS-CASE", "CS-CMP-CULTURE", "CS-PARSE-NUM", "CS-CONVERT-NUM", "CS-PARSE-DATE",
               "CS-TOSTRING-NUM", "CS-STARTSWITH"},
    "bad.ts": {"JS-LOCALE-CASE", "JS-LOCALE-STRING", "JS-INTL-DEFAULT", "JS-LOCALECOMPARE",
               "JS-SLUG-NFD", "JS-PARSEFLOAT", "GEN-ASCII-LETTERS", "JS-CASE-TEXT"},
    "bad.py": {"PY-SETLOCALE", "PY-ASCII-IGNORE", "PY-LOCALE-FUNCS", "PY-STRFTIME-NAMES", "PY-CASE-TEXT"},
    "misc.php": {"PHP-SETLOCALE-TR", "PHP-BYTE-CASE"},
    "misc.go": {"GO-TITLE", "GO-SORT-STRINGS"},
    "Bad.swift": {"SW-LOCALIZED-CASE"},
}

# exact counts per file where precision matters (no double reporting, no false positives)
EXPECTED_COUNTS = {"Bad.java": 9, "Bad.kt": 3, "Bad.cs": 10, "misc.php": 2, "Bad.swift": 1}


class ScannerTests(unittest.TestCase):
    def test_bad_fixtures_find_expected_rules(self):
        for name, rules in EXPECTED.items():
            with self.subTest(file=name):
                _, data = run(os.path.join(FIX, "bad", name), "--min-severity", "low")
                found = {f["rule"] for f in data["findings"]}
                self.assertEqual(found, rules)
                if name in EXPECTED_COUNTS:
                    self.assertEqual(len(data["findings"]), EXPECTED_COUNTS[name],
                                     [(f["line"], f["rule"]) for f in data["findings"]])

    def test_safe_fixtures_are_clean_even_at_low(self):
        _, data = run(os.path.join(FIX, "safe"), "--min-severity", "low")
        self.assertEqual(data["findings"], [], data["findings"])

    def test_min_severity_filters(self):
        _, data = run(os.path.join(FIX, "bad"), "--min-severity", "high")
        self.assertTrue(data["findings"])
        self.assertTrue(all(f["severity"] == "high" for f in data["findings"]))

    def test_fail_on_exit_code(self):
        code, _ = run(os.path.join(FIX, "bad"), "--fail-on", "high")
        self.assertEqual(code, 1)
        code, _ = run(os.path.join(FIX, "safe"), "--fail-on", "low")
        self.assertEqual(code, 0)

    def test_php_lc_time_not_flagged_as_high(self):
        _, data = run(os.path.join(FIX, "bad", "misc.php"), "--min-severity", "high")
        self.assertEqual([f["line"] for f in data["findings"]], [2])

    def test_trailing_comments_are_ignored_but_strings_kept(self):
        s = scanner.strip_trailing_comment
        self.assertEqual(s("x = parse(v); // was parseFloat(v)", "js").strip(), "x = parse(v);")
        self.assertEqual(s('url = "http://a.b/c"; // note', "js").strip(), 'url = "http://a.b/c";')
        self.assertEqual(s("y = f(v)  # was v.lower()", "python").strip(), "y = f(v)")
        self.assertEqual(s("p = '#'.join(xs)", "python"), "p = '#'.join(xs)")

    def test_markdown_output_runs(self):
        buf = io.StringIO()
        with redirect_stdout(buf):
            scanner.main([os.path.join(FIX, "bad")])
        out = buf.getvalue()
        self.assertIn("# Locale trap scan", out)
        self.assertIn("JV-CASE", out)


if __name__ == "__main__":
    unittest.main()
