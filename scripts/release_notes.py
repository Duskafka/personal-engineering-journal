#!/usr/bin/env python3
"""Print one version's section of CHANGELOG.md, for the GitHub Release body (release.yml).

Usage: release_notes.py v0.1.0
"""
import re
import sys
from pathlib import Path

CHANGELOG = Path(__file__).resolve().parent.parent / "CHANGELOG.md"


def notes(text, tag):
    version = tag.removeprefix("v")
    m = re.search(rf"^## \[{re.escape(version)}\][^\n]*\n(.*?)(?=^## \[|\Z)", text, re.S | re.M)
    if not m or not m.group(1).strip():
        raise ValueError(f"CHANGELOG.md has no section for {version}. Add '## [{version}] - YYYY-MM-DD' first.")
    return m.group(1).strip() + "\n"


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    try:
        print(notes(CHANGELOG.read_text(encoding="utf-8"), sys.argv[1]), end="")
    except ValueError as e:
        sys.exit(str(e))
