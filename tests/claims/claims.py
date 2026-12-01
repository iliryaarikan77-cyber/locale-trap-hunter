"""Verifies the Python claims made in references/python.md.

Run:  python tests/claims/claims.py
The locale-module checks need the tr_TR.UTF-8 locale (Linux: locale-gen tr_TR.UTF-8);
they are skipped with a notice when it is not installed, unless --require-locale is given.
"""
import datetime
import locale
import re
import sys
import unicodedata

failures = 0


def check(claim, actual, expected):
    global failures
    ok = actual == expected
    failures += not ok
    print(f"{'PASS' if ok else 'FAIL'}  {claim}  (got: {actual!r})")


# casing (locale-independent in Python 3)
check('"ILIK".lower() == "ilik"', "ILIK".lower(), "ilik")
check('len("İ".lower()) == 2', len("İ".lower()), 2)
check('"ışık".upper() == "IŞIK"', "ışık".upper(), "IŞIK")
check('"istanbul".upper() == "ISTANBUL"', "istanbul".upper(), "ISTANBUL")

# slugs
ascii_ignore = unicodedata.normalize("NFKD", "Işık").encode("ascii", "ignore").decode()
check("NFKD + ascii-ignore turns 'Işık' into 'Isk'", ascii_ignore, "Isk")
check(r"[^\W\d_]+ matches Turkish names", re.fullmatch(r"[^\W\d_]+", "Çağrı") is not None, True)
check("sorted() puts Ç after Z", sorted(["Zeynep", "Çağla"]), ["Zeynep", "Çağla"])

# float() never accepts a decimal comma
try:
    float("3,14")
    check('float("3,14") raises ValueError', "no error", "ValueError")
except ValueError:
    check('float("3,14") raises ValueError', "ValueError", "ValueError")

# locale module (needs tr_TR.UTF-8)
try:
    locale.setlocale(locale.LC_ALL, "tr_TR.UTF-8")
except locale.Error:
    msg = "tr_TR.UTF-8 locale not installed"
    if "--require-locale" in sys.argv:
        check(msg, False, True)
    else:
        print(f"SKIP  locale-module checks ({msg})")
else:
    check('locale.atof("3,14") == 3.14', locale.atof("3,14"), 3.14)
    check("strftime('%b') for December is 'Ara'", datetime.date(2026, 12, 1).strftime("%b"), "Ara")
    check('"{:n}".format(1234.5) uses Turkish separators', "{:n}".format(1234.5), "1.234,5")
    locale.setlocale(locale.LC_ALL, "C")

print("ALL PYTHON CLAIMS HOLD" if failures == 0 else f"{failures} PYTHON CLAIM(S) FAILED")
sys.exit(1 if failures else 0)
