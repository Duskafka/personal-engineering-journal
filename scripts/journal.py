#!/usr/bin/env python3
"""Daily engineering topic generator and Issue discussion helper (stdlib only).

Python only talks to Gemini and formats text. All GitHub I/O is done by `gh`
in the workflows.

Usage:
  journal.py topic                         # env: EVENT_NAME, CATEGORY, KEYWORD
  journal.py reply <thread.json> <out.md>  # env: OWNER
  journal.py archive <thread.json>         # env: OWNER

<thread.json> is the output of `gh issue view N --json title,body,comments,url`.
"""
import json
import os
import re
import sys
import tempfile
import time
import urllib.error
import urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TOPICS = ROOT / "topics"
PROMPTS = ROOT / "prompts"
KST = timezone(timedelta(hours=9))  # no DST, so a fixed offset is exact (and needs no tzdata on Windows)
MODEL = os.environ.get("GEMINI_MODEL") or "gemini-3.8-flash"
API = "https://generativelanguage.googleapis.com/v1beta/models/{}:generateContent"

FIELDS = ("title", "labels", "difficulty", "background", "perspectives", "context", "slug")
TEXT_FIELDS = ("title", "difficulty", "background", "context", "slug")
DIFFICULTIES = ("초급", "중급", "고급")
CATEGORY_NAME = re.compile(r"[a-z0-9]+(-[a-z0-9]+)*")  # safe as a GitHub label and a shell argument
MAX_LABELS = 3
MARKER = re.compile(r"<!-- file: (topics/\d{4}/\d{2}/[A-Za-z0-9_-]+\.md) -->")
ARCHIVE_HEADER = "## 토론 기록"
RECENT_LIMIT = 30


# ---------- Gemini ----------

def gemini(system, contents, json_mode=False):
    key = os.environ.get("GEMINI_API_KEY")
    if not key:
        sys.exit("GEMINI_API_KEY is not set")
    body = {"system_instruction": {"parts": [{"text": system}]}, "contents": contents}
    if json_mode:
        body["generationConfig"] = {"responseMimeType": "application/json"}
    req = urllib.request.Request(
        API.format(MODEL),
        data=json.dumps(body).encode(),
        # Key goes in a header, never in the URL, so it cannot leak through logged URLs.
        headers={"Content-Type": "application/json", "x-goog-api-key": key},
    )
    for attempt in range(3):
        try:
            with urllib.request.urlopen(req, timeout=120) as resp:
                data = json.load(resp)
            break
        except urllib.error.HTTPError as e:
            detail = e.read().decode(errors="replace")[:2000]
            if e.code in (429, 500, 502, 503, 504) and attempt < 2:
                print(f"Gemini HTTP {e.code}, retrying", file=sys.stderr)
                time.sleep(15 * (attempt + 1))
                continue
            sys.exit(f"Gemini HTTP {e.code}: {detail}")
        except urllib.error.URLError as e:
            if attempt < 2:
                time.sleep(15 * (attempt + 1))
                continue
            sys.exit(f"Gemini network error: {e.reason}")
    try:
        parts = data["candidates"][0]["content"]["parts"]
    except (KeyError, IndexError):
        sys.exit(f"Gemini returned no candidates: {json.dumps(data, ensure_ascii=False)[:1000]}")
    text = "".join(p.get("text", "") for p in parts if not p.get("thought")).strip()
    if not text:
        sys.exit("Gemini returned empty text")
    return text


# ---------- topic ----------

def load_categories(cfg):
    cats = cfg.get("categories")
    if not isinstance(cats, list) or not cats:
        raise ValueError("config.json: categories must be a non-empty list")
    for c in cats:
        if not isinstance(c, str) or not CATEGORY_NAME.fullmatch(c):
            raise ValueError(f"config.json: bad category {c!r} (use lowercase kebab-case, e.g. distributed-systems)")
    return cats


def pick_labels(raw, primary, allowed):
    """Primary first, then the model's picks that exist in config. Unknown names are dropped, never created."""
    picks = [x for x in raw if isinstance(x, str)] if isinstance(raw, list) else []
    labels = [primary]
    for x in picks:
        if x in allowed and x not in labels:
            labels.append(x)
    return labels[:MAX_LABELS]


def parse_topic(text, primary, allowed):
    """Parse and validate the model's JSON. Raises ValueError on anything off-spec."""
    text = re.sub(r"^```(?:json)?\s*|\s*```$", "", text.strip())
    t = json.loads(text)
    if not isinstance(t, dict):
        raise ValueError("not an object")
    for f in FIELDS:
        if f not in t:
            raise ValueError(f"missing field: {f}")
    for f in TEXT_FIELDS:
        if not isinstance(t[f], str) or not t[f].strip():
            raise ValueError(f"empty field: {f}")
    t["labels"] = pick_labels(t["labels"], primary, allowed)
    p = t["perspectives"]
    if not isinstance(p, list) or not 2 <= len(p) <= 4 or not all(isinstance(x, str) and x.strip() for x in p):
        raise ValueError("perspectives must be 2-4 non-empty strings")
    if t["difficulty"] not in DIFFICULTIES:
        raise ValueError(f"bad difficulty: {t['difficulty']}")
    t["title"] = " ".join(t["title"].split())  # single line: used as Issue title and output value
    return t


def slugify(s):
    return re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")[:60].strip("-") or "topic"


def render(t, day):
    perspectives = "\n".join(f"- {x.strip()}" for x in t["perspectives"])
    return (
        "---\n"
        f"date: {day}\n"
        f"title: {json.dumps(t['title'], ensure_ascii=False)}\n"
        f"category: {t['labels'][0]}\n"
        f"labels: [{', '.join(t['labels'])}]\n"
        f"difficulty: {t['difficulty']}\n"
        "---\n\n"
        f"# {t['title']}\n\n"
        f"- 분야: {', '.join(t['labels'])}\n"
        f"- 난이도: {t['difficulty']}\n\n"
        f"## 고민 배경\n\n{t['background'].strip()}\n\n"
        f"## 생각해 볼 관점\n\n{perspectives}\n\n"
        f"## 실무 맥락\n\n{t['context'].strip()}\n"
    )


def strip_frontmatter(md):
    return re.sub(r"\A---\n.*?\n---\n+", "", md, flags=re.S)


def recent_titles(topics_dir, limit=RECENT_LIMIT):
    titles = []
    for path in sorted(topics_dir.glob("*/*/*.md"))[-limit:]:
        for line in path.read_text(encoding="utf-8").splitlines():
            if line.startswith("title: "):
                titles.append(json.loads(line[len("title: "):]))
                break
    return titles


def issue_body(md, rel_path):
    return (
        f"{strip_frontmatter(md)}\n---\n\n"
        "**진행 방법**\n"
        "1. 첫 댓글에 토론 전 나의 생각을 적는다.\n"
        "2. 댓글을 달 때마다 Gemini가 반론과 후속 질문을 단다. 결론은 대신 내리지 않는다.\n"
        "3. 마지막 댓글에 최종 생각과 처음과 달라진 점을 적고 Issue를 Close한다. 토론 전체가 기록 파일에 정리된다.\n\n"
        f"<!-- file: {rel_path} -->\n"
    )


def set_output(**kv):
    out = os.environ.get("GITHUB_OUTPUT")
    if not out:
        for k, v in kv.items():
            print(f"{k}={v}")
        return
    with open(out, "a", encoding="utf-8") as f:
        for k, v in kv.items():
            f.write(f"{k}={v}\n")


def cmd_topic():
    now = datetime.now(KST)
    day = now.strftime("%Y-%m-%d")
    month_dir = TOPICS / now.strftime("%Y/%m")
    if os.environ.get("EVENT_NAME") == "schedule" and any(month_dir.glob(f"{day}-*.md")):
        print(f"Topic for {day} already exists, skipping")
        return

    cfg = json.loads((ROOT / "config.json").read_text(encoding="utf-8"))
    try:
        cats = load_categories(cfg)
    except ValueError as e:
        sys.exit(str(e))
    category = os.environ.get("CATEGORY", "").strip() or cats[now.toordinal() % len(cats)]
    if category not in cats:
        sys.exit(f"Unknown category {category!r}. Add it to config.json first. Valid: {', '.join(cats)}")
    keyword = os.environ.get("KEYWORD", "").strip()

    request = (
        f"주 분야 (primary category): {category}\n"
        f"선택 가능한 분야 목록 (labels는 여기서만 고를 것): {', '.join(cats)}\n"
        f"난이도: {cfg['difficulty']}\n"
    )
    if keyword:
        request += f"함께 고려할 키워드: {keyword}\n"
    recent = recent_titles(TOPICS)
    if recent:
        request += "\n최근 다룬 주제 (겹치지 않게 할 것):\n" + "\n".join(f"- {x}" for x in recent) + "\n"

    system = (PROMPTS / "topic-generator.md").read_text(encoding="utf-8")
    contents = [{"role": "user", "parts": [{"text": request}]}]
    for attempt in range(2):  # one retry when the model breaks the JSON contract
        try:
            t = parse_topic(gemini(system, contents, json_mode=True), category, cats)
            break
        except ValueError as e:  # json.JSONDecodeError is a ValueError
            print(f"Invalid topic response: {e}", file=sys.stderr)
    else:
        sys.exit("Gemini did not return a valid topic; no file written")

    base = f"{day}-{slugify(t['slug'])}"
    path = month_dir / f"{base}.md"
    n = 2
    while path.exists():
        path = month_dir / f"{base}-{n}.md"
        n += 1
    month_dir.mkdir(parents=True, exist_ok=True)
    md = render(t, day)
    path.write_text(md, encoding="utf-8")
    rel = path.relative_to(ROOT).as_posix()

    body_file = Path(os.environ.get("RUNNER_TEMP") or tempfile.gettempdir()) / "issue.md"
    body_file.write_text(issue_body(md, rel), encoding="utf-8")
    set_output(
        path=rel,
        title=f"[{day}] {t['title']}",
        issue_body=str(body_file),
        labels=",".join(["topic", *t["labels"]]),
    )
    print(f"Wrote {rel}")


# ---------- discussion ----------

def is_bot(login):
    return login.startswith("github-actions")  # gh prints "github-actions", REST prints "github-actions[bot]"


def thread_comments(thread, owner):
    """Owner and bot comments only; strangers on a public Issue are ignored."""
    for c in thread.get("comments", []):
        login = (c.get("author") or {}).get("login", "")
        if login == owner or is_bot(login):
            yield login, c


def build_contents(thread, owner):
    topic = MARKER.sub("", thread["body"]).strip()
    turns = [("user", f"오늘의 주제:\n{thread['title']}\n\n{topic}")]
    for login, c in thread_comments(thread, owner):
        role = "model" if is_bot(login) else "user"
        if turns[-1][0] == role:  # merge consecutive turns of the same role
            turns[-1] = (role, f"{turns[-1][1]}\n\n{c['body']}")
        else:
            turns.append((role, c["body"]))
    return [{"role": r, "parts": [{"text": t}]} for r, t in turns]


def cmd_reply(thread_path, out_path):
    thread = json.loads(Path(thread_path).read_text(encoding="utf-8"))
    contents = build_contents(thread, os.environ["OWNER"])
    if contents[-1]["role"] != "user":
        print("Last turn is already a reply, nothing to do")
        return
    system = (PROMPTS / "discussion.md").read_text(encoding="utf-8")
    Path(out_path).write_text(gemini(system, contents), encoding="utf-8")


def extract_path(body):
    m = MARKER.search(body or "")
    if not m or ".." in m.group(1):
        raise ValueError("no valid file marker in Issue body")
    return m.group(1)


def archive_text(existing, thread, owner):
    """Replace (or add) the discussion section, so closing twice stays idempotent."""
    head = existing.split(f"\n{ARCHIVE_HEADER}\n", 1)[0].rstrip("\n")
    out = [head, "", ARCHIVE_HEADER, "", f"> 원본 Issue: {thread['url']}", ""]
    for login, c in thread_comments(thread, owner):
        who = "Gemini" if is_bot(login) else login
        when = datetime.fromisoformat(c["createdAt"].replace("Z", "+00:00")).astimezone(KST)
        out += [f"### {who} · {when:%Y-%m-%d %H:%M}", "", c["body"].strip(), ""]
    return "\n".join(out)


def cmd_archive(thread_path):
    thread = json.loads(Path(thread_path).read_text(encoding="utf-8"))
    rel = extract_path(thread["body"])
    path = ROOT / rel
    if not path.is_file():
        sys.exit(f"Topic file not found: {rel}")
    path.write_text(archive_text(path.read_text(encoding="utf-8"), thread, os.environ["OWNER"]), encoding="utf-8")
    print(f"Archived discussion into {rel}")


if __name__ == "__main__":
    cmds = {"topic": cmd_topic, "reply": cmd_reply, "archive": cmd_archive}
    if len(sys.argv) < 2 or sys.argv[1] not in cmds:
        sys.exit(__doc__)
    cmds[sys.argv[1]](*sys.argv[2:])
