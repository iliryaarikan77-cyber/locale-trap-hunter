#!/usr/bin/env python3
"""Validate the skill and build dist/locale-trap-hunter.skill (a zip), standard library only.

Usage (from the repository root):  python tools/package_skill.py [output-dir]
"""
import re
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SKILL = ROOT / "plugins" / "locale-trap-hunter" / "skills" / "locale-trap-hunter"
ALLOWED_KEYS = {"name", "description", "license", "allowed-tools", "metadata", "compatibility"}


def validate() -> None:
    text = (SKILL / "SKILL.md").read_text(encoding="utf-8")
    m = re.match(r"^---\n(.*?)\n---", text, re.DOTALL)
    if not m:
        sys.exit("SKILL.md: missing frontmatter")
    fm = {}
    for line in m.group(1).splitlines():
        key, sep, value = line.partition(": ")
        if not sep or not re.fullmatch(r"[a-z-]+", key):
            sys.exit(f"SKILL.md: unsupported frontmatter line: {line[:60]!r}")
        fm[key] = value
    if set(fm) - ALLOWED_KEYS:
        sys.exit(f"SKILL.md: unexpected keys {sorted(set(fm) - ALLOWED_KEYS)}")
    name, desc = fm.get("name", ""), fm.get("description", "")
    if not re.fullmatch(r"[a-z0-9]+(-[a-z0-9]+)*", name) or len(name) > 64:
        sys.exit(f"SKILL.md: bad name {name!r}")
    if not desc or len(desc) > 1024 or "<" in desc or ">" in desc:
        sys.exit("SKILL.md: description missing, too long or contains angle brackets")
    if ": " in desc or " #" in desc:
        sys.exit("SKILL.md: description is not a safe plain YAML scalar")
    print(f"valid: {name} (description {len(desc)} chars)")


def package(out_dir: Path) -> Path:
    out_dir.mkdir(parents=True, exist_ok=True)
    target = out_dir / f"{SKILL.name}.skill"
    with zipfile.ZipFile(target, "w", zipfile.ZIP_DEFLATED) as z:
        for f in sorted(SKILL.rglob("*")):
            rel = f.relative_to(SKILL)
            if f.is_file() and rel.parts[0] != "evals" and "__pycache__" not in f.parts and f.suffix != ".pyc":
                z.write(f, f.relative_to(SKILL.parent).as_posix())
    print(f"built {target} ({target.stat().st_size // 1024} KB)")
    return target


if __name__ == "__main__":
    validate()
    package(Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "dist")
