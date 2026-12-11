"""Plain-assert self-check for card.py. Run: python scripts/test_card.py"""
import tempfile
import xml.etree.ElementTree as ET
from datetime import date, timedelta
from pathlib import Path

import card

WED = date(2026, 12, 9)  # a Wednesday; its week starts Mon 2026-12-07


def weeks_ago(n, day_offset=0):
    return WED - timedelta(weeks=n) + timedelta(days=day_offset)


def test_weekly_streak():
    assert card.weekly_streak([], WED) == 0
    assert card.weekly_streak([WED], WED) == 1
    assert card.weekly_streak([WED, weeks_ago(1), weeks_ago(2)], WED) == 3
    # several completions in one week count once
    assert card.weekly_streak([WED, weeks_ago(0, -2), weeks_ago(1)], WED) == 2
    # current week still in grace: nothing yet this week, streak counted up to last week
    assert card.weekly_streak([weeks_ago(1), weeks_ago(2)], WED) == 2
    # a gap resets
    assert card.weekly_streak([WED, weeks_ago(2), weeks_ago(3)], WED) == 1
    # last completion two weeks ago: streak is over
    assert card.weekly_streak([weeks_ago(2)], WED) == 0
    # weeks run Mon-Sun: Sun 12-06 and Mon 12-07 are two consecutive weeks; today is Sun 12-13
    assert card.weekly_streak([date(2026, 12, 7), date(2026, 12, 6)], date(2026, 12, 13)) == 2
    assert card.weekly_streak([date(2026, 12, 7), date(2026, 12, 13)], date(2026, 12, 13)) == 1


def write_topic(root, name, title, category, day, archived=True, done=None, comments=0, conclusion=""):
    path = root / day[:4] / day[5:7] / f"{day}-{name}.md"
    path.parent.mkdir(parents=True, exist_ok=True)
    text = (f'---\ndate: {day}\ntitle: "{title}"\ncategory: {category}\nlabels: [{category}]\n'
            f'difficulty: 중급\n---\n\n# {title}\n')
    if conclusion:  # as journal.archive_text writes it: above the discussion
        text += f"\n## 결론\n\n{conclusion}\n\n**근거**\n\n- r\n"
    if archived:
        text += "\n## 토론 기록\n\n> 원본 Issue: https://github.com/o/r/issues/1\n"
        if done:
            text += f">\n> 완료: {done}\n"
        text += "\n"
        for i in range(comments):  # my comment, then the AI's reply (not counted)
            text += f"### me · {day} 09:0{i}\n\n생각 {i}\n\n### AI · {day} 09:0{i}\n\n반론\n\n"
    path.write_text(text, encoding="utf-8")


def test_load_and_summarize():
    with tempfile.TemporaryDirectory() as d:
        root = Path(d)
        write_topic(root, "a", "A 질문", "database", "2026-11-30", done="2026-12-08")
        write_topic(root, "b", "B 질문", "network", "2026-12-01")  # no completion line: falls back to date
        write_topic(root, "c", "C 질문", "database", "2026-12-02", archived=False)  # still open
        (root / "2026" / "12" / "broken.md").write_text("# x\n\n## 토론 기록\nno frontmatter\n", encoding="utf-8")
        items = card.load_completed(root)
    assert sorted(i["title"] for i in items) == ["A 질문", "B 질문"]
    by_title = {i["title"]: i for i in items}
    assert by_title["A 질문"]["done"] == date(2026, 12, 8)
    assert by_title["B 질문"]["done"] == date(2026, 12, 1)
    s = card.summarize(items, WED)
    assert s["total"] == 2
    assert s["streak"] == 2  # weeks of 12-07 and 11-30
    assert s["categories"] == [("database", 1), ("network", 1)]  # ties sorted by name
    assert [i["title"] for i in s["recent"]] == ["A 질문", "B 질문"]  # newest completion first


def test_load_topics_and_discussion_metrics():
    with tempfile.TemporaryDirectory() as d:
        root = Path(d)
        write_topic(root, "a", "A 질문", "database", "2026-11-30", done="2026-12-01", comments=3)
        write_topic(root, "b", "B 질문", "network", "2026-12-02", done="2026-12-03", comments=2,
                    conclusion="> 정합성이 먼저다\n둘째 줄")
        write_topic(root, "c", "C 질문", "database", "2026-12-04", archived=False)
        topics = card.load_topics(root)
        assert len(card.load_completed(root)) == 2
    by_title = {t["title"]: t for t in topics}
    assert by_title["B 질문"]["conclusion"] == "정합성이 먼저다" and by_title["A 질문"]["conclusion"] == ""
    assert by_title["B 질문"]["comments"] == 2  # conclusion section does not change the count
    assert by_title["C 질문"]["done"] is None and by_title["C 질문"]["comments"] == 0
    assert by_title["A 질문"]["comments"] == 3  # AI headings not counted
    assert by_title["A 질문"]["difficulty"] == "중급"
    assert by_title["A 질문"]["path"] == "2026/11/2026-11-30-a.md"
    s = card.summarize(topics, WED)
    assert (s["total"], s["open"], s["comments"], s["turns"]) == (2, 1, 5, 2.5)
    empty = card.summarize([], WED)
    assert (empty["comments"], empty["turns"], empty["open"]) == (0, 0, 0)


def test_skipped_and_bare_commands():
    with tempfile.TemporaryDirectory() as d:
        root = Path(d)
        write_topic(root, "a", "A 질문", "database", "2026-12-01", done="2026-12-01", comments=1)
        path = root / "2026" / "12" / "2026-12-01-a.md"  # plus a bare /hint and a /hint with text
        path.write_text(path.read_text(encoding="utf-8") + "### me · 2026-12-01 10:00\n\n/hint\n\n"
                        "### me · 2026-12-01 10:01\n\n/hint 모르겠다\n\n", encoding="utf-8")
        write_topic(root, "s", "S 질문", "network", "2026-12-02", comments=2)  # closed as not planned
        path = root / "2026" / "12" / "2026-12-02-s.md"
        path.write_text(path.read_text(encoding="utf-8").replace("issues/1\n", "issues/1\n>\n> 건너뜀: 2026-12-03\n"),
                        encoding="utf-8")
        topics = card.load_topics(root)
    by_title = {t["title"]: t for t in topics}
    assert by_title["A 질문"]["comments"] == 2  # the bare /hint is not counted
    assert by_title["S 질문"]["done"] is None and by_title["S 질문"]["skipped"] == date(2026, 12, 3)
    s = card.summarize(topics, WED)
    assert (s["total"], s["open"], s["comments"]) == (1, 0, 2)  # skipped: neither done nor open
    md = card.render_index(topics, s, ["database", "network"], str)
    assert "| 건너뜀 12-03 | - | - |" in md


def test_index():
    topics = [
        {"date": date(2026, 12, 1), "done": date(2026, 12, 3), "title": "a | b [x]", "category": "network",
         "difficulty": "초급", "path": "2026/12/a.md", "comments": 2},
        {"date": date(2026, 12, 5), "done": None, "title": "열린 주제", "category": "database",
         "difficulty": "중급", "path": "2026/12/b.md", "comments": 0},
        {"date": date(2026, 11, 1), "done": date(2026, 11, 2), "title": "옛 분야", "category": "removed-cat",
         "difficulty": "", "path": "2026/11/c.md", "comments": 1},
    ]
    s = card.summarize(topics, WED)
    md = card.render_index(topics, s, ["database", "network"], lambda p: "L/" + p)
    assert md.index("## database (1)") < md.index("## network (1)") < md.index("## removed-cat (1)")
    assert "| 2026-12-05 | [열린 주제](L/2026/12/b.md) | 중급 | 진행 중 | - | - |" in md
    assert "[a \\| b \\[x\\]](L/2026/12/a.md) | 초급 | 완료 12-03 | 2 | - |" in md
    assert "[옛 분야](L/2026/11/c.md) | - | 완료 11-02 | 1 | - |" in md  # missing difficulty shown as -
    assert md.startswith("완료 2 · 진행 중 1 · 주 연속 1주 · 내 댓글 3 · 평균 토론 턴 1.5")  # 12-03 = last week
    assert card.render_index([], card.summarize([], WED), [], str) == "아직 주제가 없습니다.\n"
    long = {**topics[0], "conclusion": "가" * 70 + "|"}
    row = card.render_index([long, {**topics[2], "conclusion": "a | b"}], s, [], str)
    assert "| 2 | " + "가" * 59 + "… |" in row and "| 1 | a \\| b |" in row  # cut to 60 chars, escaped

    page = card.index_page("o/r", md)
    assert "# 주제 색인" in page and "https://github.com/o/r/issues?q=" in page
    home = card.site_home("o/r", card.render_index(topics, s, ["database"], lambda p: "https://github.com/o/r/blob/main/topics/" + p))
    assert home.startswith("---\nlayout: default\n---\n")
    assert home.index("{% raw %}") < home.index("# 주제 색인") < home.index("{% endraw %}")
    assert "https://github.com/o/r/blob/main/topics/2026/12/b.md" in home
    assert "https://raw.githubusercontent.com/o/r/main/stats/card-light.svg" in home


def test_top_categories_and_recent_limits():
    items = [{"date": WED, "done": WED - timedelta(days=i), "title": f"t{i}", "category": f"c{i % 7}"} for i in range(20)]
    s = card.summarize(items, WED)
    assert len(s["categories"]) == card.TOP_CATEGORIES
    assert s["categories"][0][1] >= s["categories"][-1][1]
    assert [i["title"] for i in s["recent"]] == ["t0", "t1", "t2", "t3", "t4"]


def test_fit():
    assert card.fit("short", 200, 12) == "short"
    long_ko = "캐시 무효화는 언제 포기해야 하는가에 대한 아주 긴 질문 제목입니다"
    cut = card.fit(long_ko, 120, 12)
    assert cut.endswith("…") and len(cut) < len(long_ko)
    assert card.text_width(cut, 12) <= 120 + 1
    assert card.fit("a < b & c", 200, 12) == "a &lt; b &amp; c"


ITEMS = [
    {"date": WED, "done": WED, "title": "<script>alert(1)</script> & 질문", "category": "database"},
    {"date": WED, "done": WED, "title": "두 번째", "category": "network"},
]


def test_render_svg():
    s = card.summarize(ITEMS, WED)
    empty = card.summarize([], WED)
    for kind in card.KINDS:
        for theme in card.THEMES:
            for stats in (s, empty):
                svg = card.render_svg(stats, theme, kind)
                ET.fromstring(svg)  # well-formed XML
                assert f"{stats['total']} topics completed" in svg
            assert "<script>" not in card.render_svg(s, theme, kind)
            assert "아직 완료한 고민이 없습니다" in card.render_svg(empty, theme, kind)
    assert "두 번째" in card.render_svg(s, "dark") and "분야" in card.render_svg(s, "dark")
    compact = card.render_svg(s, "dark", "compact")
    assert "분야" in compact and "두 번째" not in compact and "최근 고민" not in compact
    recent = card.render_svg(s, "dark", "recent")
    assert "두 번째" in recent and "분야" not in recent and "<rect x=\"185\"" not in recent
    assert "완료 2개" in recent and "주 연속" not in recent and "내 댓글" not in recent
    for kind in ("full", "compact"):
        svg = card.render_svg(s, "light", kind)
        assert "내 댓글" in svg and "평균 턴" in svg


def test_card_file_names():
    assert card.card_file("full", "dark") == "card-dark.svg"  # used by existing profile snippets
    assert card.card_file("compact", "nord") == "card-compact-nord.svg"


def test_badges():
    s = card.summarize(ITEMS, WED)
    b = card.badges(s, ["database", "network", "testing"])
    assert set(b) == {"badge-total.json", "badge-streak.json", "badge-comments.json", "badge-turns.json",
                      "badge-database.json", "badge-network.json", "badge-testing.json"}
    assert all(v["schemaVersion"] == 1 and v["color"] == "20C997" for v in b.values())
    assert b["badge-total.json"]["message"] == "2"
    assert b["badge-streak.json"]["message"] == "1주"
    assert b["badge-comments.json"]["message"] == "0" and b["badge-turns.json"]["message"] == "0.0"
    assert b["badge-testing.json"]["message"] == "0"  # no completions yet, still a stable URL
    try:
        card.badges(s, ["streak"])
        assert False, "category named like a stats badge must fail"
    except ValueError:
        pass


def test_gallery():
    cats = ["database", "network"]
    md = card.gallery("o/r", cats)
    for kind in card.KINDS:
        for theme in card.THEMES:
            name = card.card_file(kind, theme)
            assert f'src="stats/{name}"' in md  # relative preview renders on GitHub
            assert f"https://raw.githubusercontent.com/o/r/main/stats/{name}" in md  # absolute URL to copy
    encoded = "https%3A%2F%2Fraw.githubusercontent.com%2Fo%2Fr%2Fmain%2Fstats%2Fbadge-total.json"
    for style in card.STYLES:
        assert f"endpoint?url={encoded}&style={style}" in md
    assert "badge-network.json" in md and md.count("```") % 2 == 0
    assert "badge-comments.json" in md and "badge-turns.json" in md
    assert "<owner>/<repo>" in card.gallery(card.PLACEHOLDER_REPO, cats)


def test_repo_slug():
    saved = card.os.environ.get("GITHUB_REPOSITORY")
    try:
        card.os.environ["GITHUB_REPOSITORY"] = "someone/journal"
        assert card.repo_slug() == "someone/journal"
    finally:
        if saved is None:
            card.os.environ.pop("GITHUB_REPOSITORY", None)
        else:
            card.os.environ["GITHUB_REPOSITORY"] = saved


if __name__ == "__main__":
    for name, fn in list(globals().items()):
        if name.startswith("test_"):
            fn()
    print("ok")
