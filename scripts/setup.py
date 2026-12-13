#!/usr/bin/env python3
"""One-time reset for a repository created from the template (stdlib only).

Deletes the template owner's topic records and checklist lines, points README links at the new repository
and regenerates the derived files (cards, badges, index, Pages home) with card.py.
config.json, prompts and workflows are left alone.

Usage: setup.py <template owner/repo> <new owner/repo>   # run by .github/workflows/setup.yml
"""
import re
import sys

import card
from journal import CHECKLIST, CHECKLIST_HEAD, ROOT, TOPICS

SLUG = re.compile(r"[\w.-]+/[\w.-]+")


def pages_host(slug):
    owner, repo = slug.split("/")
    return f"{owner.lower()}.github.io/{repo}"  # Pages hosts are lowercase


def rebrand(text, old, new):
    """Template repo slug and Pages URL -> the new repository's."""
    return text.replace(pages_host(old), pages_host(new)).replace(old, new)


def reset_topics(topics_dir):
    """Delete topics/YYYY/MM/*.md and the emptied folders. Returns how many files were removed."""
    files = list(topics_dir.glob("*/*/*.md"))
    for path in files:
        path.unlink()
    for d in sorted(topics_dir.glob("*/*")) + sorted(topics_dir.glob("*")):  # months before years
        if d.is_dir() and not any(d.iterdir()):
            d.rmdir()
    return len(files)


def main(template, new):
    if not (SLUG.fullmatch(template) and SLUG.fullmatch(new)):
        sys.exit(f"Expected owner/repo, got {template!r} and {new!r}")
    print(f"Removed {reset_topics(TOPICS)} topic files")
    CHECKLIST.write_text(CHECKLIST_HEAD, encoding="utf-8")  # the header only; card.py adds the lines
    readme = ROOT / "README.md"
    readme.write_text(rebrand(readme.read_text(encoding="utf-8"), template, new), encoding="utf-8")
    card.main()  # cards, badges, BADGES.md, topics/README.md, docs/index.md for the new repository


if __name__ == "__main__":
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    main(*sys.argv[1:])
