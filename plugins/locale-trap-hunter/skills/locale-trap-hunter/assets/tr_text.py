"""
tr_text.py - correct Turkish text handling with the standard library only.

Drop this file into a project (e.g. utils/tr_text.py). No dependencies.
Use these ONLY for Turkish human text (names, titles, search terms, slugs,
user-typed numbers). Identifiers (enum names, keys, headers, emails, file
extensions) should keep using plain str.lower()/upper(), which are
locale-invariant in Python 3.

    >>> tr_lower("ILIK İSTANBUL")
    'ılık istanbul'
    >>> tr_upper("ılık istanbul")
    'ILIK İSTANBUL'
    >>> tr_equals_ignore_case("IŞIK", "ışık")
    True
    >>> tr_equals_ignore_case("ILIK", "ilik")
    False
    >>> tr_slugify("Işık ve Gölge: İlk Adım!")
    'isik-ve-golge-ilk-adim'
    >>> tr_slugify("İstanbul'da Çay Saati")
    'istanbulda-cay-saati'
    >>> sorted(["Zeynep", "Çağla", "Ömer", "Ali", "İlker", "Işıl", "Can"], key=tr_sort_key)
    ['Ali', 'Can', 'Çağla', 'Işıl', 'İlker', 'Ömer', 'Zeynep']
    >>> parse_tr_number("1.234,56")
    Decimal('1234.56')
    >>> format_tr_number(1234.5, 2)
    '1.234,50'
"""
from __future__ import annotations

import re
import unicodedata
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
from typing import Tuple, Union

__all__ = [
    "tr_lower", "tr_upper", "tr_casefold", "tr_capitalize", "tr_title",
    "tr_equals_ignore_case", "tr_contains_ignore_case", "tr_sort_key",
    "tr_slugify", "parse_tr_number", "format_tr_number",
]

_TO_LOWER = str.maketrans({"I": "ı", "İ": "i"})
_TO_UPPER = str.maketrans({"i": "İ", "ı": "I"})


def _nfc(s: str) -> str:
    # "İ" can arrive decomposed as "I" + U+0307; NFC recomposes it to "İ".
    return unicodedata.normalize("NFC", s)


def tr_lower(s: str) -> str:
    """Turkish lower-case: I -> ı, İ -> i (str.lower() gives i and a two-character 'i' + combining dot)."""
    return _nfc(s).translate(_TO_LOWER).lower()


def tr_upper(s: str) -> str:
    """Turkish upper-case: i -> İ, ı -> I (str.upper() gives I for both)."""
    return _nfc(s).translate(_TO_UPPER).upper()


def tr_casefold(s: str) -> str:
    """Key for case-insensitive Turkish comparison/search."""
    return tr_lower(s)


def tr_capitalize(s: str) -> str:
    """'istanbul' -> 'İstanbul', 'ırmak' -> 'Irmak'."""
    s = _nfc(s)
    return tr_upper(s[:1]) + tr_lower(s[1:]) if s else s


def tr_title(s: str) -> str:
    """Capitalize every word the Turkish way."""
    return re.sub(r"\w+", lambda m: tr_capitalize(m.group(0)), _nfc(s))


def tr_equals_ignore_case(a: str, b: str) -> bool:
    return tr_casefold(a) == tr_casefold(b)


def tr_contains_ignore_case(haystack: str, needle: str) -> bool:
    return tr_casefold(needle) in tr_casefold(haystack)


# Turkish alphabet order; q, w, x placed where Latin puts them (common practice).
_ALPHABET = "abcçdefgğhıijklmnoöpqrsştuüvwxyz"
_RANK = {ch: i for i, ch in enumerate(_ALPHABET)}
# circumflex letters sort with their base letter
_RANK.update({"â": _RANK["a"], "î": _RANK["i"], "û": _RANK["u"]})


def tr_sort_key(s: str) -> Tuple:
    """sorted(names, key=tr_sort_key) -> Turkish dictionary order
    (A B C Ç D E F G Ğ H I İ J K L M N O Ö P R S Ş T U Ü V Y Z)."""
    low = tr_lower(s)
    primary = tuple(
        (1, _RANK[c]) if c in _RANK else ((0, ord(c)) if c.isdigit() else (2, ord(c)))
        for c in low
    )
    # tie-break: case and accents, then the raw string for determinism
    return (primary, low, s)


_TRANSLIT = str.maketrans({
    "ç": "c", "ğ": "g", "ı": "i", "ö": "o", "ş": "s", "ü": "u",
    "â": "a", "î": "i", "û": "u",
})


def tr_slugify(s: str, sep: str = "-") -> str:
    """URL slug that keeps every Turkish letter ('Işık' -> 'isik').
    Plain NFKD + encode('ascii', 'ignore') would turn 'Işık' into 'isk'.
    Apostrophes are dropped, not turned into separators, because Turkish writes
    suffixes on proper nouns that way: "İstanbul'da" -> "istanbulda"."""
    s = re.sub(r"['’‘`´]", "", tr_lower(s)).translate(_TRANSLIT)
    s = unicodedata.normalize("NFKD", s)
    s = "".join(ch for ch in s if not unicodedata.combining(ch))
    s = re.sub(r"[^a-z0-9]+", sep, s)
    return s.strip(sep)


_NUM_CLEAN = re.compile(r"[\s₺]|TL$|TRY$", re.I)


def parse_tr_number(text: Union[str, int, float]) -> Decimal:
    """Parse a number typed the Turkish way: '1.234,56' / '3,14' / '₺ 1.000'.
    '.' is the thousands separator and ',' the decimal separator.
    Raises ValueError on malformed input (e.g. '1.23.4,5,6')."""
    if isinstance(text, (int, float)):
        return Decimal(str(text))
    s = _NUM_CLEAN.sub("", text.strip())
    if not re.fullmatch(r"[+-]?(\d{1,3}(\.\d{3})+|\d+)(,\d+)?", s):
        raise ValueError(f"not a Turkish-formatted number: {text!r}")
    s = s.replace(".", "").replace(",", ".")
    try:
        return Decimal(s)
    except InvalidOperation as e:  # pragma: no cover - guarded by the regex
        raise ValueError(f"not a Turkish-formatted number: {text!r}") from e


def format_tr_number(value: Union[int, float, Decimal], decimals: int = 2, grouping: bool = True) -> str:
    """1234.5 -> '1.234,50' (independent of the process locale)."""
    d = Decimal(str(value)).quantize(Decimal(1).scaleb(-decimals), rounding=ROUND_HALF_UP)
    sign = "-" if d < 0 else ""
    integer, _, frac = f"{abs(d):f}".partition(".")
    if grouping:
        integer = f"{int(integer):,}".replace(",", ".")
    return sign + integer + ("," + frac if decimals > 0 else "")


if __name__ == "__main__":
    import doctest
    doctest.testmod(verbose=False)
    print("tr_text self-test passed")
