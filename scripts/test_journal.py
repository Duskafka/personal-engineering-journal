"""Plain-assert self-check for journal.py. Run: python scripts/test_journal.py"""
import json
import tempfile
from pathlib import Path

import journal

CATS = ["database", "distributed-systems", "network", "testing"]
VALID = {
    "title": "캐시 무효화는\n언제 포기해야 하는가?",
    "labels": ["distributed-systems", "database"],
    "difficulty": "중급",
    "background": "배경",
    "perspectives": ["관점 1", "관점 2"],
    "context": "맥락",
    "slug": "When Cache Invalidation?",
}


def raises(fn, *args):
    try:
        fn(*args)
    except ValueError:
        return True
    return False


def parse(obj_or_text, primary="distributed-systems"):
    text = obj_or_text if isinstance(obj_or_text, str) else json.dumps(obj_or_text, ensure_ascii=False)
    return journal.parse_topic(text, primary, CATS)


def test_parse_topic():
    t = parse("```json\n" + json.dumps(VALID, ensure_ascii=False) + "\n```")
    assert t["title"] == "캐시 무효화는 언제 포기해야 하는가?"  # newline flattened
    assert t["labels"] == ["distributed-systems", "database"]
    assert raises(parse, "not json")
    assert raises(parse, "[]")
    for field in journal.FIELDS:
        assert raises(parse, {k: v for k, v in VALID.items() if k != field})
    assert raises(parse, {**VALID, "perspectives": ["only one"]})
    assert raises(parse, {**VALID, "difficulty": "어려움"})
    assert raises(parse, {**VALID, "context": "  "})


def test_labels():
    # unknown names dropped, primary forced first, duplicates removed, capped at 3
    assert parse({**VALID, "labels": ["database", "made-up", "database"]})["labels"] == ["distributed-systems", "database"]
    assert parse({**VALID, "labels": CATS})["labels"] == ["distributed-systems", "database", "network"]
    assert parse({**VALID, "labels": "database"})["labels"] == ["distributed-systems"]  # wrong type: primary only
    assert parse({**VALID, "labels": []}, primary="testing")["labels"] == ["testing"]


def test_load_categories():
    assert journal.load_categories({"categories": CATS}) == CATS
    for bad in (["Database"], ["분산 시스템"], ["a b"], ["a,b"], ["-x"], [], None, [1]):
        assert raises(journal.load_categories, {"categories": bad}), bad
    real = json.loads((journal.ROOT / "config.json").read_text(encoding="utf-8"))
    journal.load_categories(real)  # shipped config stays valid


def test_slugify():
    assert journal.slugify("When Cache Invalidation?") == "when-cache-invalidation"
    assert journal.slugify("../../etc/passwd") == "etc-passwd"
    assert journal.slugify("한글만") == "topic"
    assert len(journal.slugify("a" * 100)) == 60


def test_render_and_recent_titles():
    t = parse(VALID)
    md = journal.render(t, "2026-12-08")
    assert md.startswith("---\ndate: 2026-12-08\n")
    assert "category: distributed-systems\nlabels: [distributed-systems, database]\n" in md
    assert "- 분야: distributed-systems, database" in md
    assert "# 캐시 무효화는 언제 포기해야 하는가?" in md
    assert "- 관점 2" in md
    body = journal.issue_body(md, "topics/2026/12/2026-12-08-x.md")
    assert not body.startswith("---")
    assert journal.extract_path(body) == "topics/2026/12/2026-12-08-x.md"
    with tempfile.TemporaryDirectory() as d:
        p = Path(d) / "2026" / "12" / "2026-12-08-x.md"
        p.parent.mkdir(parents=True)
        p.write_text(md, encoding="utf-8")
        assert journal.recent_titles(Path(d)) == [t["title"]]


def test_extract_path_rejects_bad_markers():
    assert raises(journal.extract_path, "no marker")
    assert raises(journal.extract_path, "<!-- file: topics/../../x.md -->")
    assert raises(journal.extract_path, "<!-- file: /etc/passwd -->")
    assert raises(journal.extract_path, None)


THREAD = {
    "title": "[2026-12-08] Q",
    "body": "topic body\n<!-- file: topics/2026/12/2026-12-08-x.md -->",
    "url": "https://github.com/o/r/issues/1",
    "comments": [
        {"author": {"login": "me"}, "body": "first", "createdAt": "2026-12-08T00:00:00Z"},
        {"author": {"login": "stranger"}, "body": "spam", "createdAt": "2026-12-08T00:01:00Z"},
        {"author": {"login": "github-actions"}, "body": "counter", "createdAt": "2026-12-08T00:02:00Z"},
        {"author": {"login": "me"}, "body": "second", "createdAt": "2026-12-08T00:03:00Z"},
    ],
}


def test_build_contents():
    c = journal.build_contents(THREAD, "me")
    assert [x["role"] for x in c] == ["user", "model", "user"]
    first = c[0]["parts"][0]["text"]
    assert "topic body" in first and "first" in first and "<!--" not in first
    assert all("spam" not in x["parts"][0]["text"] for x in c)


def test_archive_idempotent():
    once = journal.archive_text("# Topic\n", THREAD, "me")
    assert "## 토론 기록" in once and "### Gemini · 2026-12-08 09:02" in once
    assert "spam" not in once
    assert journal.archive_text(once, THREAD, "me") == once


if __name__ == "__main__":
    for name, fn in list(globals().items()):
        if name.startswith("test_"):
            fn()
    print("ok")
