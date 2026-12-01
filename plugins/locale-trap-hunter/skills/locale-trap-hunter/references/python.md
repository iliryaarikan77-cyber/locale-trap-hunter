# Python

Key fact: `str.lower()/upper()/casefold()` are **locale-invariant** in Python 3 — safe for
identifiers, wrong for Turkish text, and the standard library has no Turkish casing.
Locale-dependent behaviour enters through the `locale` module and `strftime`.

## Traps and fixes

| Code | Problem | Fix |
|---|---|---|
| `"ILIK".lower()` | `"ilik"` (Turkish: `"ılık"`) | `tr_lower()` from `assets/tr_text.py` |
| `"İ".lower()` | `"i̇"` — 2 code points; `len` changes, `==` and `in` fail | `tr_lower()` |
| `"ışık".upper()` | `"IŞIK"` ✓ but `"istanbul".upper()` → `"ISTANBUL"` (Turkish: `"İSTANBUL"`) | `tr_upper()` |
| `unicodedata.normalize('NFKD', s).encode('ascii', 'ignore')` (slugify) | drops `ı`: `"Işık"` → `"Isk"` → slug `"isk"` / `"-k"` | `tr_slugify()` — transliterate first |
| `float(user_input)` | `"3,14"` → `ValueError`; people "fix" it with `.replace(',', '.')` which breaks `"1.234,56"` | `parse_tr_number()` |
| `f"{x:,.2f}"` for Turkish display | `1,234.50` | `format_tr_number(x)` |
| `locale.setlocale(locale.LC_ALL, 'tr_TR.UTF-8')` | process-wide; changes `locale.atof`, `strftime('%b')`, `'{:n}'`, `locale.strxfrm` for every thread and library | keep it out of servers/libraries; format explicitly |
| `sorted(names)` | code-point order: `Ç Ğ İ Ö Ş Ü` after `z` | `sorted(names, key=tr_sort_key)`; with PyICU: `icu.Collator.createInstance(icu.Locale('tr_TR')).getSortKey` |
| `re.compile('[a-zA-Z]+')` for names | rejects Turkish letters | `re.compile(r'[^\W\d_]+')` (Unicode letters) |
| Django `slugify()` | uses NFKD + ascii ignore → same `ı` loss | pass the text through `tr_slugify` or pre-map `ı→i` |
| SQL `LOWER(name) LIKE LOWER(%s)` | DB collation decides (see other-languages.md, SQL) | normalise in Python with `tr_casefold()` and store a search column |

## Search that works for Turkish users

Store a normalised column (`search_key = tr_casefold(title)`) and compare against
`tr_casefold(query)`. Decide explicitly whether `i` and `ı` should match each other for
your users (many Turkish sites fold both to plain `i` for forgiving search, typed on
English keyboards): if so, also map `ı→i` in the key.

## Proving the fix

```python
import pytest
from app.text import slug_for, search

@pytest.mark.parametrize("title, slug", [
    ("Işık ve Gölge", "isik-ve-golge"),
    ("İstanbul'da Bir Gün", "istanbulda-bir-gun"),
])
def test_slug_keeps_turkish_letters(title, slug):
    assert slug_for(title) == slug

def test_search_is_turkish_case_insensitive():
    assert search("ılık", ["ILIK SU"]) == ["ILIK SU"]
```

To test code that calls `locale` functions under Turkish (Linux: `locale-gen tr_TR.UTF-8`):

```python
@pytest.fixture
def turkish_locale():
    import locale
    saved = locale.setlocale(locale.LC_ALL)
    try:
        locale.setlocale(locale.LC_ALL, "tr_TR.UTF-8")
    except locale.Error:
        pytest.skip("tr_TR.UTF-8 locale not installed")
    yield
    locale.setlocale(locale.LC_ALL, saved)
```
