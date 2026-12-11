#!/usr/bin/env python3
"""Render profile cards, shields.io badge data, BADGES.md, the topic index and the Pages home (stdlib only).

Reads every topic under topics/ (completed = has a "## 토론 기록" section) and writes:
- stats/card-{theme}.svg            full card (numbers, categories, recent topics)
- stats/card-compact-{theme}.svg    numbers and categories
- stats/card-recent-{theme}.svg     recent topics only
- stats/badge-*.json                shields.io endpoint data (total, streak, comments, turns, one per category)
- BADGES.md                         gallery that renders every option with a copyable snippet
- topics/README.md                  topic index, shown by GitHub when browsing topics/
- docs/index.md                     GitHub Pages home (index with links to the files on GitHub)

Usage: card.py
"""
import json
import os
import re
import subprocess
import unicodedata
from collections import Counter
from datetime import date, datetime, timedelta
from urllib.parse import quote
from xml.sax.saxutils import escape

from journal import (ARCHIVE_HEADER, CONCLUSION_HEADER, DONE_PREFIX, KST, ROOT, SKIP_PREFIX, TOPICS, has_text,
                     load_categories, load_commands, load_config)

OUT = ROOT / "stats"
GALLERY = ROOT / "BADGES.md"
INDEX = TOPICS / "README.md"
SITE_HOME = ROOT / "docs" / "index.md"
GENERATED = "<!-- 자동 생성 파일: scripts/card.py가 만듭니다. 직접 수정하면 다음 실행 때 덮어씌워집니다. -->"
RESERVED_BADGES =("total", "streak", "comments", "turns")  # a category with one of these names would overwrite its badge
BRANCH = "main"
PLACEHOLDER_REPO = "<owner>/<repo>"
WIDTH = 495
PAD = 25
ROW = 24
TOP_CATEGORIES = 5
RECENT = 5
FONT = "'Segoe UI', 'Apple SD Gothic Neo', 'Noto Sans KR', sans-serif"
THEMES = {
    "dark": {"bg": "#0B1220", "border": "#1F2937", "text": "#E5E7EB", "muted": "#9CA3AF", "accent": "#20C997", "track": "#1F2937"},
    "light": {"bg": "#FFFFFF", "border": "#E5E7EB", "text": "#1F2937", "muted": "#6B7280", "accent": "#0E9F6E", "track": "#F3F4F6"},
    "dimmed": {"bg": "#22272E", "border": "#444C56", "text": "#ADBAC7", "muted": "#768390", "accent": "#57AB5A", "track": "#2D333B"},
    "nord": {"bg": "#2E3440", "border": "#3B4252", "text": "#ECEFF4", "muted": "#D8DEE9", "accent": "#88C0D0", "track": "#3B4252"},
    "mono": {"bg": "#FFFFFF", "border": "#D0D7DE", "text": "#111111", "muted": "#6E7781", "accent": "#111111", "track": "#EAEEF2"},
}
THEME_NOTES = {
    "dark": "기본 다크",
    "light": "기본 라이트",
    "dimmed": "GitHub Dark Dimmed 톤",
    "nord": "Nord 팔레트",
    "mono": "흑백",
}
KINDS = {
    "full": ("전체 카드", "숫자, 분야, 최근 고민을 모두 보여줍니다."),
    "compact": ("컴팩트 카드", "숫자와 분야만 보여주는 낮은 카드입니다."),
    "recent": ("최근 고민 카드", "최근 완료한 주제 목록만 보여줍니다."),
}
STYLES = ("flat", "flat-square", "for-the-badge", "plastic")
DONE_LINE = re.compile(rf"^> {DONE_PREFIX}(\d{{4}}-\d{{2}}-\d{{2}})$", re.M)
SKIP_LINE = re.compile(rf"^> {SKIP_PREFIX}(\d{{4}}-\d{{2}}-\d{{2}})$", re.M)
COMMENT_HEADING = re.compile(r"^### (.+?) · \d{4}-\d{2}-\d{2} \d{2}:\d{2}$", re.M)
CONCLUSION_CHARS = 60  # index column


# ---------- data ----------

def frontmatter(text):
    m = re.match(r"---\n(.*?)\n---\n", text, re.S)
    fields = {}
    for line in (m.group(1).splitlines() if m else []):
        key, _, value = line.partition(": ")
        fields[key] = value
    return fields


def first_line(text):
    """First non-empty line, without leading markdown marks: the one-line conclusion for the index."""
    return next((x.strip().lstrip("#>-* ").strip() for x in text.splitlines() if x.strip()), "")


def my_comments(archive, commands):
    """My comments in an archived discussion. The archive holds only mine and the bot's ("AI"),
    see journal.archive_text; a bare command ('/hint') is not counted."""
    parts = COMMENT_HEADING.split(archive)  # [before, who, body, who, body, ...]
    return sum(1 for who, body in zip(parts[1::2], parts[2::2]) if who != "AI" and has_text(body, commands))


def load_topics(topics_dir):
    """Every topic file: open (done and skipped None), completed (done) or closed as not planned (skipped)."""
    commands = load_commands()
    items = []
    for path in sorted(topics_dir.glob("*/*/*.md")):
        text = path.read_text(encoding="utf-8")
        fm = frontmatter(text)
        try:
            day = date.fromisoformat(fm["date"])
            title = json.loads(fm["title"])
            category = fm["category"].strip()
        except (KeyError, ValueError) as e:
            print(f"Skipping {path.name}: bad frontmatter ({e})")
            continue
        head, sep, archive = text.partition(f"\n{ARCHIVE_HEADER}\n")
        done = skipped = None
        if sep:
            skip, m = SKIP_LINE.search(archive), DONE_LINE.search(archive)
            if skip:
                skipped = date.fromisoformat(skip.group(1))
            else:
                done = date.fromisoformat(m.group(1)) if m else day  # older archives have no completion line
        items.append({
            "date": day,
            "done": done,
            "skipped": skipped,
            "title": title,
            "category": category,
            "difficulty": fm.get("difficulty", "").strip(),
            "path": path.relative_to(topics_dir).as_posix(),
            "comments": my_comments(archive, commands),
            "conclusion": first_line(head.partition(f"\n{CONCLUSION_HEADER}\n")[2]),
        })
    return items


def load_completed(topics_dir):
    return [t for t in load_topics(topics_dir) if t["done"]]


def weekly_streak(done_dates, today):
    """Consecutive weeks (Mon-Sun) with at least one completion. The current week is in grace until it ends."""
    weeks = {d - timedelta(days=d.weekday()) for d in done_dates}
    week = today - timedelta(days=today.weekday())
    if week not in weeks:
        week -= timedelta(weeks=1)
    streak = 0
    while week in weeks:
        streak += 1
        week -= timedelta(weeks=1)
    return streak


def summarize(topics, today):
    """Stats over completed topics; open ones only count towards "open", skipped ones nowhere."""
    items = [t for t in topics if t.get("done")]
    counts = Counter(i["category"] for i in items)
    comments = sum(i.get("comments", 0) for i in items)
    return {
        "total": len(items),
        "open": sum(1 for t in topics if not t.get("done") and not t.get("skipped")),
        "streak": weekly_streak([i["done"] for i in items], today),
        "comments": comments,
        "turns": round(comments / len(items), 1) if items else 0,
        "counts": counts,
        "categories": sorted(counts.items(), key=lambda kv: (-kv[1], kv[0]))[:TOP_CATEGORIES],
        "recent": sorted(items, key=lambda i: (i["done"], i["date"], i["title"]), reverse=True)[:RECENT],
    }


# ---------- SVG ----------

def text_width(text, font_px):
    """Rough width without font metrics: wide (Hangul/CJK) glyphs ~1em, the rest ~0.58em."""
    return sum(font_px * (1.0 if unicodedata.east_asian_width(ch) in "WF" else 0.58) for ch in text)


def fit(text, max_px, font_px):
    """Truncate with an ellipsis to fit max_px, then XML-escape."""
    if text_width(text, font_px) <= max_px:
        return escape(text)
    budget = max_px - font_px  # room for "…"
    out, used = "", 0.0
    for ch in text:
        used += text_width(ch, font_px)
        if used > budget:
            break
        out += ch
    return escape(out.rstrip() + "…")


def label(x, y, content, size, fill, weight="normal", anchor="start"):
    return (f'<text x="{x}" y="{y}" font-size="{size}" font-weight="{weight}" fill="{fill}" '
            f'text-anchor="{anchor}">{content}</text>')


def card_file(kind, theme):
    # the full card keeps its original name so existing profile snippets don't break
    return f"card-{theme}.svg" if kind == "full" else f"card-{kind}-{theme}.svg"


def render_svg(s, theme, kind="full"):
    c = THEMES[theme]
    subtitle = f"완료 {s['total']}개" if kind == "recent" else "How I think about software"
    parts = [
        label(PAD, 38, "Engineering Journal", 18, c["text"], "bold"),
        label(WIDTH - PAD, 38, subtitle, 11, c["muted"], anchor="end"),
    ]
    y = 38
    if kind != "recent":
        numbers = [(s["total"], "고민 완료"), (s["streak"], "주 연속"), (s["comments"], "내 댓글"), (s["turns"], "평균 턴")]
        for i, (value, name) in enumerate(numbers):
            x = PAD + i * 112
            parts += [label(x, 84, value, 30, c["accent"], "bold"), label(x, 104, name, 12, c["muted"])]
        y = 104
    y += 36
    if not s["total"]:
        parts.append(label(PAD, y, "아직 완료한 고민이 없습니다", 13, c["muted"]))
        y += 10
    else:
        if kind != "recent":
            parts.append(label(PAD, y, "분야", 13, c["text"], "bold"))
            top = s["categories"][0][1]
            bar_x, bar_w = PAD + 160, WIDTH - PAD * 2 - 160 - 35
            for name, count in s["categories"]:
                y += ROW
                w = max(4, round(bar_w * count / top))
                parts += [
                    label(PAD, y, fit(name, 150, 12), 12, c["text"]),
                    f'<rect x="{bar_x}" y="{y - 10}" width="{bar_w}" height="10" rx="5" fill="{c["track"]}"/>',
                    f'<rect x="{bar_x}" y="{y - 10}" width="{w}" height="10" rx="5" fill="{c["accent"]}"/>',
                    label(WIDTH - PAD, y, count, 12, c["muted"], anchor="end"),
                ]
            if kind == "full":
                y += ROW + 14
        if kind != "compact":
            parts.append(label(PAD, y, "최근 고민", 13, c["text"], "bold"))
            for item in s["recent"]:
                y += ROW
                parts += [
                    label(PAD, y, f"{item['done']:%m-%d}", 12, c["muted"]),
                    label(PAD + 45, y, fit(item["category"], 125, 11), 11, c["accent"]),
                    label(PAD + 178, y, fit(item["title"], WIDTH - PAD * 2 - 178, 12), 12, c["text"]),
                ]
    height = y + 25
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{WIDTH}" height="{height}" viewBox="0 0 {WIDTH} {height}" '
        f'role="img" aria-label="Engineering Journal: {s["total"]} topics completed, {s["streak"]} week streak">'
        f'<rect x="0.5" y="0.5" width="{WIDTH - 1}" height="{height - 1}" rx="8" fill="{c["bg"]}" stroke="{c["border"]}"/>'
        f'<g font-family="{FONT}">{"".join(parts)}</g></svg>\n'
    )


# ---------- shields.io ----------

def badges(s, categories):
    """shields.io endpoint JSON per file name. Every config category gets a file, even at 0, so URLs stay stable."""
    def one(label_, message):
        return {"schemaVersion": 1, "label": label_, "message": message,
                "color": THEMES["dark"]["accent"].lstrip("#"), "cacheSeconds": 3600}
    out = {"badge-total.json": one("고민 완료", str(s["total"])),
           "badge-streak.json": one("주 연속", f"{s['streak']}주"),
           "badge-comments.json": one("내 댓글", str(s["comments"])),
           "badge-turns.json": one("평균 토론 턴", str(s["turns"]))}
    for cat in categories:
        if cat in RESERVED_BADGES:
            raise ValueError(f"category {cat!r} clashes with badge-{cat}.json; rename it in config.json")
        out[f"badge-{cat}.json"] = one(cat, str(s["counts"].get(cat, 0)))
    return out


# ---------- gallery ----------

def repo_slug():
    """owner/repo from Actions, else from the git remote, else a placeholder to replace by hand."""
    if os.environ.get("GITHUB_REPOSITORY"):
        return os.environ["GITHUB_REPOSITORY"]
    try:
        url = subprocess.run(["git", "remote", "get-url", "origin"], cwd=ROOT,
                             capture_output=True, text=True, check=True).stdout.strip()
    except (OSError, subprocess.CalledProcessError):
        return PLACEHOLDER_REPO
    m = re.search(r"github\.com[:/]([\w.-]+/[\w.-]+?)(?:\.git)?/?$", url)
    return m.group(1) if m else PLACEHOLDER_REPO


def raw_url(repo, name):
    return f"https://raw.githubusercontent.com/{repo}/{BRANCH}/stats/{name}"


def shield_url(repo, name, style):
    return f"https://img.shields.io/endpoint?url={quote(raw_url(repo, name), safe='')}&style={style}"


def gallery(repo, categories):
    home = f"https://github.com/{repo}"
    alt = "Engineering Journal"
    md = [
        GENERATED,
        "",
        "# 프로필 배지 갤러리",
        "",
        "마음에 드는 것을 골라 코드를 프로필 README(`<사용자명>/<사용자명>` 저장소)에 붙여넣습니다.",
        "숫자의 뜻과 갱신 시점은 [README](README.md#6-github-프로필에-카드-달기)에 있습니다.",
        "",
        "- [전체 카드](#전체-카드) · [컴팩트 카드](#컴팩트-카드) · [최근 고민 카드](#최근-고민-카드) · [shields.io 배지](#shieldsio-배지)",
        "- 카드는 클릭하면 이 저장소로 이동합니다. GitHub 이미지 캐시 때문에 갱신이 몇 분 늦게 보일 수 있습니다.",
        "",
    ]
    for kind, (title, desc) in KINDS.items():
        md += [f"## {title}", "", desc, "", "### 자동 테마 (dark/light)", "",
               "보는 사람의 GitHub 테마에 맞춰 dark와 light가 바뀝니다.", "", "```html",
               f'<a href="{home}">',
               "  <picture>",
               f'    <source media="(prefers-color-scheme: dark)" srcset="{raw_url(repo, card_file(kind, "dark"))}">',
               f'    <img src="{raw_url(repo, card_file(kind, "light"))}" alt="{alt}">',
               "  </picture>",
               "</a>",
               "```", ""]
        for theme, note in THEME_NOTES.items():
            name = card_file(kind, theme)
            md += [f"### {theme}", "", note, "", f'<img src="stats/{name}" alt="{alt} {theme}">', "",
                   "```html", f'<a href="{home}"><img src="{raw_url(repo, name)}" alt="{alt}"></a>', "```", ""]
    stats = [("badge-total.json", "고민 완료"), ("badge-streak.json", "주 연속"),
             ("badge-comments.json", "내 댓글"), ("badge-turns.json", "평균 토론 턴")]
    md += ["## shields.io 배지", "",
           "작은 배지입니다. URL 끝의 `style=` 값만 바꾸면 모양이 바뀝니다.", "",
           "| style | " + " | ".join(name for _, name in stats) + " |", "|---" * (len(stats) + 1) + "|"]
    for style in STYLES:
        md.append(f"| `{style}` | " + " | ".join(f"![{name}]({shield_url(repo, f, style)})" for f, name in stats) + " |")
    md += ["", "```md"]
    md += [f"[![{name}]({shield_url(repo, f, 'flat')})]({home})" for f, name in stats]
    md += ["```", "", "### 분야별", "",
           "`config.json`의 모든 분야에 배지가 있습니다. 아직 완료가 없는 분야는 0으로 보입니다.", ""]
    md.append(" ".join(f"![{c}]({shield_url(repo, f'badge-{c}.json', 'for-the-badge')})" for c in categories))
    md += ["", "```md"]
    md += [f"[![{c}]({shield_url(repo, f'badge-{c}.json', 'for-the-badge')})]({home})" for c in categories]
    md += ["```", ""]
    return "\n".join(md)


# ---------- topic index and Pages home ----------

def cell(text):
    """Safe inside a markdown table cell and link text."""
    for ch, esc in (("\\", "\\\\"), ("|", "\\|"), ("[", "\\["), ("]", "\\]"), ("<", "&lt;")):
        text = text.replace(ch, esc)
    return text


def render_index(topics, s, categories, link):
    """Every topic grouped by primary category (config order, then categories no longer in config)."""
    if not topics:
        return "아직 주제가 없습니다.\n"
    md = [f"완료 {s['total']} · 진행 중 {s['open']} · 주 연속 {s['streak']}주 · "
          f"내 댓글 {s['comments']} · 평균 토론 턴 {s['turns']}", ""]
    present = {t["category"] for t in topics}
    for cat in [c for c in categories if c in present] + sorted(present - set(categories)):
        rows = sorted((t for t in topics if t["category"] == cat), key=lambda t: (t["date"], t["path"]), reverse=True)
        md += [f"## {cat} ({len(rows)})", "",
               "| 날짜 | 주제 | 난이도 | 상태 | 내 댓글 | 결론 |", "|---|---|---|---|---|---|"]
        for t in rows:
            if t["done"]:
                status, comments = f"완료 {t['done']:%m-%d}", t["comments"]
            elif t.get("skipped"):
                status, comments = f"건너뜀 {t['skipped']:%m-%d}", "-"
            else:
                status, comments = "진행 중", "-"
            c = t.get("conclusion", "")
            c = c if len(c) <= CONCLUSION_CHARS else c[:CONCLUSION_CHARS - 1].rstrip() + "…"
            md.append(f"| {t['date']} | [{cell(t['title'])}]({link(t['path'])}) | {t['difficulty'] or '-'} "
                      f"| {status} | {comments} | {cell(c) or '-'} |")
        md.append("")
    return "\n".join(md)


def open_issues_url(repo):
    return f"https://github.com/{repo}/issues?q=is%3Aissue+label%3Atopic+is%3Aopen"


def index_page(repo, body):
    return "\n".join([GENERATED, "", "# 주제 색인", "",
                      f"지금까지 받은 모든 주제입니다. 진행 중인 토론은 [열린 topic Issue]({open_issues_url(repo)})에서 이어집니다.",
                      "", body])


def site_home(repo, body):
    """Pages home. {% raw %} keeps Jekyll's Liquid away from titles; topic pages themselves stay on GitHub."""
    home = f"https://github.com/{repo}"
    return "\n".join([
        "---", "layout: default", "---", "", "{% raw %}", GENERATED, "",
        f'<a href="{home}"><img src="{raw_url(repo, card_file("full", "light"))}" alt="Engineering Journal"></a>', "",
        "매일 하나의 기술 질문을 고민하고, AI의 반론과 후속 질문으로 생각을 다듬은 기록입니다. 충분히 깊어지면 내 논증을 결론으로 정리합니다.", "",
        f"[저장소]({home}) · [진행 중인 고민]({open_issues_url(repo)}) · [배지 갤러리]({home}/blob/{BRANCH}/BADGES.md)", "",
        "# 주제 색인", "", body, "{% endraw %}", ""])


def main():
    categories = load_categories(load_config())
    topics = load_topics(TOPICS)
    s = summarize(topics, datetime.now(KST).date())
    OUT.mkdir(exist_ok=True)
    for kind in KINDS:
        for theme in THEMES:
            (OUT / card_file(kind, theme)).write_text(render_svg(s, theme, kind), encoding="utf-8")
    for name, data in badges(s, categories).items():
        (OUT / name).write_text(json.dumps(data, ensure_ascii=False) + "\n", encoding="utf-8")
    repo = repo_slug()
    GALLERY.write_text(gallery(repo, categories), encoding="utf-8")
    INDEX.write_text(index_page(repo, render_index(topics, s, categories, lambda p: p)), encoding="utf-8")
    SITE_HOME.parent.mkdir(exist_ok=True)
    blob = f"https://github.com/{repo}/blob/{BRANCH}/topics/"
    SITE_HOME.write_text(site_home(repo, render_index(topics, s, categories, lambda p: blob + p)), encoding="utf-8")
    print(f"Card: {s['total']} completed, {s['streak']} week streak")


if __name__ == "__main__":
    main()
