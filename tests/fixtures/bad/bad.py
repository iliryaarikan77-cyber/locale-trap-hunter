import locale
import unicodedata

locale.setlocale(locale.LC_ALL, "tr_TR.UTF-8")                                       # PY-SETLOCALE


def slugify(s):
    s = unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode()          # PY-ASCII-IGNORE
    return s


def price(s):
    return locale.atof(s)                                                            # PY-LOCALE-FUNCS


def stamp(d):
    return d.strftime("%d %b %Y")                                                    # PY-STRFTIME-NAMES (low)


def matches(title, q):
    return q.lower() in title.lower()                                                # PY-CASE-TEXT (low)
