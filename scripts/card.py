#!/usr/bin/env python3
"""Render the profile README card (stdlib only).

Reads completed topics (files under topics/ that have a "## 토론 기록" section) and writes
stats/card-dark.svg and stats/card-light.svg: total completed, weekly streak,
top categories and the most recent topics.

Usage: card.py
"""
import json
import re
import unicodedata
from collections import Counter
from datetime import date, datetime, timedelta
from pathlib import Path
from xml.sax.saxutils import escape

from journal import ARCHIVE_HEADER, DONE_PREFIX, KST, ROOT, TOPICS

OUT = ROOT / "stats"
WIDTH = 495
PAD = 25
ROW = 24
TOP_CATEGORIES = 5
RECENT = 5
FONT = "'Segoe UI', 'Apple SD Gothic Neo', 'Noto Sans KR', sans-serif"
THEMES = {
    "dark": {"bg": "#0B1220", "border": "#1F2937", "text": "#E5E7EB", "muted": "#9CA3AF", "accent": "#20C997", "track": "#1F2937"},
    "light": {"bg": "#FFFFFF", "border": "#E5E7EB", "text": "#1F2937", "muted": "#6B7280", "accent": "#0E9F6E", "track": "#F3F4F6"},
}
DONE_LINE = re.compile(rf"^> {DONE_PREFIX}(\d{{4}}-\d{{2}}-\d{{2}})$", re.M)


# ---------- data ----------

def frontmatter(text):
    m = re.match(r"---\n(.*?)\n---\n", text, re.S)
    fields = {}
    for line in (m.group(1).splitlines() if m else []):
        key, _, value = line.partition(": ")
        fields[key] = value
    return fields


def load_completed(topics_dir):
    items = []
    for path in sorted(topics_dir.glob("*/*/*.md")):
        text = path.read_text(encoding="utf-8")
        if f"\n{ARCHIVE_HEADER}\n" not in text:
            continue  # not closed yet
        fm = frontmatter(text)
        try:
            day = date.fromisoformat(fm["date"])
            title = json.loads(fm["title"])
            category = fm["category"].strip()
        except (KeyError, ValueError) as e:
            print(f"Skipping {path.name}: bad frontmatter ({e})")
            continue
        done = DONE_LINE.search(text)
        items.append({
            "date": day,
            "done": date.fromisoformat(done.group(1)) if done else day,  # older archives have no completion line
            "title": title,
            "category": category,
        })
    return items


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


def summarize(items, today):
    counts = Counter(i["category"] for i in items)
    return {
        "total": len(items),
        "streak": weekly_streak([i["done"] for i in items], today),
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


def render_svg(s, theme):
    c = THEMES[theme]
    parts = [
        label(PAD, 38, "Engineering Journal", 18, c["text"], "bold"),
        label(WIDTH - PAD, 38, "How I think about software", 11, c["muted"], anchor="end"),
        label(PAD, 84, s["total"], 30, c["accent"], "bold"),
        label(PAD, 104, "고민 완료", 12, c["muted"]),
        label(PAD + 150, 84, s["streak"], 30, c["accent"], "bold"),
        label(PAD + 150, 104, "주 연속", 12, c["muted"]),
    ]
    y = 140
    if not s["total"]:
        parts.append(label(PAD, y, "아직 완료한 고민이 없습니다", 13, c["muted"]))
        y += 10
    else:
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
        y += ROW + 14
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


def main():
    s = summarize(load_completed(TOPICS), datetime.now(KST).date())
    OUT.mkdir(exist_ok=True)
    for theme in THEMES:
        (OUT / f"card-{theme}.svg").write_text(render_svg(s, theme), encoding="utf-8")
    print(f"Card: {s['total']} completed, {s['streak']} week streak")


if __name__ == "__main__":
    main()
