"""Plain-assert self-check for setup.py and release_notes.py. Run: python scripts/test_setup.py"""
import tempfile
from pathlib import Path

import journal
import release_notes
import setup


def test_rebrand():
    text = ("[repo](https://github.com/Duskafka/personal-engineering-journal)\n"
            "site: https://duskafka.github.io/personal-engineering-journal/\n"
            "raw: https://raw.githubusercontent.com/Duskafka/personal-engineering-journal/main/stats/card-dark.svg\n"
            "untouched: Duskafka/other-repo\n")
    out = setup.rebrand(text, "Duskafka/personal-engineering-journal", "Friend/my-journal")
    assert "https://github.com/Friend/my-journal)" in out
    assert "https://friend.github.io/my-journal/" in out  # Pages host is lowercase
    assert "raw.githubusercontent.com/Friend/my-journal/main" in out
    assert "Duskafka/other-repo" in out and "personal-engineering-journal" not in out
    assert setup.rebrand(out, "Duskafka/personal-engineering-journal", "Friend/my-journal") == out  # idempotent


def test_reset_topics():
    with tempfile.TemporaryDirectory() as d:
        root = Path(d)
        for rel in ("2026/11/a.md", "2026/12/b.md", "2027/01/c.md"):
            (root / rel).parent.mkdir(parents=True, exist_ok=True)
            (root / rel).write_text("x", encoding="utf-8")
        (root / "README.md").write_text("index", encoding="utf-8")
        (root / "2026" / "12" / "keep.txt").write_text("not a topic", encoding="utf-8")
        assert setup.reset_topics(root) == 3
        assert sorted(p.relative_to(root).as_posix() for p in root.rglob("*")) == [
            "2026", "2026/12", "2026/12/keep.txt", "README.md"]  # emptied folders gone, other files kept
        assert setup.reset_topics(root) == 0
    # main() rewrites CHECKLIST.md to the header; card.main() then keeps it as is when no topic is left
    assert journal.sync_checklist(journal.CHECKLIST_HEAD, [], "2026-12-13") == journal.CHECKLIST_HEAD


def test_release_notes():
    text = ("# 변경 기록\n\n## [0.2.0] - 2027-01-01\n\n### 추가\n\n- 새 기능\n\n"
            "## [0.1.0] - 2026-12-08\n\n### 추가\n\n- 첫 기능\n")
    assert release_notes.notes(text, "v0.1.0") == "### 추가\n\n- 첫 기능\n"
    assert release_notes.notes(text, "0.2.0") == "### 추가\n\n- 새 기능\n"
    for missing in ("v0.3.0", "v0.1"):
        try:
            release_notes.notes(text, missing)
            assert False, missing
        except ValueError:
            pass
    real = release_notes.CHANGELOG.read_text(encoding="utf-8")
    assert "Copilot" in release_notes.notes(real, "v0.1.0")  # shipped CHANGELOG has the release section


if __name__ == "__main__":
    for name, fn in list(globals().items()):
        if name.startswith("test_"):
            fn()
    print("ok")
