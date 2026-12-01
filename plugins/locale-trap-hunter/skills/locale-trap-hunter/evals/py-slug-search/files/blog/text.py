import re
import unicodedata


def slugify(title: str) -> str:
    s = unicodedata.normalize("NFKD", title).encode("ascii", "ignore").decode("ascii")
    s = re.sub(r"[^a-zA-Z0-9]+", "-", s).strip("-")
    return s.lower()


def search(posts: list[dict], query: str) -> list[dict]:
    q = query.strip().lower()
    return [p for p in posts if q in p["title"].lower()]
