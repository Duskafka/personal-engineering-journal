#!/usr/bin/env python3
"""Daily engineering topic generator (stdlib only).

Python talks to the AI providers and writes the topic file; git is done by the workflow.
Providers are tried in the order of config.json `provider_order`. In "fallback" mode one
without a key is skipped and one that fails hands over to the next; in "single" mode only
the first one is used.

Usage:
  journal.py topic   # env: EVENT_NAME, CATEGORY, KEYWORD, DIFFICULTY

CHECKLIST.md (one checkbox line per topic) is kept in step by card.py with sync_checklist.
"""
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from urllib.parse import quote

ROOT = Path(__file__).resolve().parent.parent
TOPICS = ROOT / "topics"
PROMPTS = ROOT / "prompts"
CHECKLIST = ROOT / "CHECKLIST.md"
KST = timezone(timedelta(hours=9))  # no DST, so a fixed offset is exact (and needs no tzdata on Windows)

PROVIDER_TYPES = ("openai", "copilot-cli")
PROVIDER_MODES = ("fallback", "single")
ENV_NAME = re.compile(r"[A-Z][A-Z0-9_]*")
URL_VAR = re.compile(r"\{([A-Z][A-Z0-9_]*)\}")
RETRYABLE = (429, 500, 502, 503, 504)
RETRY_DELAY = 10
COPILOT_PKG = "@github/copilot@1.0.121"  # pinned: bump deliberately after checking the changelog
COPILOT_TIMEOUT = 300

FIELDS = ("title", "labels", "difficulty", "background", "situation", "constraints", "options", "terms",
          "perspectives", "slug")
TEXT_FIELDS = ("title", "difficulty", "background", "situation", "slug")
# (min, max) items per difficulty. The single source: cmd_topic writes these counts into the request.
DIFFICULTY_COUNTS = {
    "초급": {"constraints": (2, 2), "options": (2, 2), "perspectives": (2, 2)},
    "중급": {"constraints": (2, 3), "options": (2, 3), "perspectives": (3, 3)},
    "고급": {"constraints": (3, 3), "options": (3, 4), "perspectives": (3, 4)},
}
COUNT_NAMES = {"constraints": "제약", "options": "선택지", "perspectives": "관점"}
TERMS_COUNT = (2, 4)
DIFFICULTIES = ("초급", "중급", "고급")
DIFFICULTY_COLORS = {"초급": "brightgreen", "중급": "yellow", "고급": "red"}
CATEGORY_COLOR = "1D76DB"
CATEGORY_NAME = re.compile(r"[a-z0-9]+(-[a-z0-9]+)*")  # safe as a badge file name and a shell argument
MAX_LABELS = 3
WEEKDAYS = ("mon", "tue", "wed", "thu", "fri", "sat", "sun")  # datetime.weekday() order
RECENT_LIMIT = 30
CHECKLIST_HEAD = ("# 주제 체크리스트\n\n매일 받은 주제가 맨 아래에 한 줄씩 쌓입니다. "
                  "고민을 마친 주제는 `[ ]`를 `[x]`로 바꿔 커밋하면 완료일이 자동으로 붙습니다.\n")
CHECK_LINE = re.compile(r"^\s*[-*] \[([ xX])\] .*?\]\((topics/\d{4}/\d{2}/[A-Za-z0-9_-]+\.md)\)")
DONE_STAMP = re.compile(r" · 완료 (\d{4}-\d{2}-\d{2})\s*$")


# ---------- AI providers ----------

class ProviderError(Exception):
    """One provider failed; chat() moves on to the next one."""


def load_config():
    return json.loads((ROOT / "config.json").read_text(encoding="utf-8"))


def load_providers(cfg):
    ps = cfg.get("providers")
    if not isinstance(ps, list) or not ps:
        raise ValueError("config.json: providers must be a non-empty list")
    for p in ps:
        if not isinstance(p, dict):
            raise ValueError(f"config.json: provider must be an object: {p!r}")
        for f in ("name", "key_env", "model"):
            if not isinstance(p.get(f), str) or not p[f].strip():
                raise ValueError(f"config.json: provider {p.get('name')!r} needs a non-empty {f!r}")
        if not ENV_NAME.fullmatch(p["key_env"]):
            raise ValueError(f"config.json: provider {p['name']!r} key_env must look like MY_API_KEY")
        kind = p.get("type", "openai")
        if kind not in PROVIDER_TYPES:
            raise ValueError(f"config.json: provider {p['name']!r} type must be one of {PROVIDER_TYPES}")
        if kind == "openai" and not (isinstance(p.get("url"), str) and p["url"].startswith("https://")):
            raise ValueError(f"config.json: provider {p['name']!r} needs an https:// url")
    by_name = {p["name"]: p for p in ps}
    if len(by_name) != len(ps):
        raise ValueError("config.json: provider names must be unique")
    order = cfg.get("provider_order", list(by_name))  # missing: array order
    if (not isinstance(order, list) or not order or not all(isinstance(n, str) for n in order)
            or len(set(order)) != len(order)):
        raise ValueError("config.json: provider_order must be a non-empty list of provider names without duplicates")
    unknown = [n for n in order if n not in by_name]
    if unknown:
        raise ValueError(f"config.json: unknown provider in provider_order: {', '.join(unknown)} "
                         f"(defined: {', '.join(by_name)})")
    mode = cfg.get("provider_mode", "fallback")
    if mode not in PROVIDER_MODES:
        raise ValueError(f"config.json: provider_mode must be one of {PROVIDER_MODES}, got {mode!r}")
    return [by_name[n] for n in order], mode


def resolve_url(url, env):
    """Fill {ENV_NAME} placeholders (e.g. a Cloudflare account id) from the environment."""
    def fill(m):
        value = env.get(m.group(1), "").strip()
        if not value:
            raise ProviderError(f"{m.group(1)} not set")
        return value
    return URL_VAR.sub(fill, url)


def call_openai(p, key, system, messages):
    """Any OpenAI-compatible /chat/completions endpoint (Gemini, Groq, Cloudflare, ...)."""
    req = urllib.request.Request(
        resolve_url(p["url"], os.environ),
        data=json.dumps({"model": p["model"], "messages": [{"role": "system", "content": system}, *messages]}).encode(),
        # Key goes in a header, never in the URL, so it cannot leak through logged URLs.
        # Explicit User-Agent: Cloudflare-fronted APIs (Groq) block urllib's default one with 403 "error code: 1010".
        headers={"Content-Type": "application/json", "Authorization": f"Bearer {key}", "User-Agent": "engineering-journal/1.0"},
    )
    for attempt in range(2):
        try:
            with urllib.request.urlopen(req, timeout=120) as resp:
                data = json.load(resp)
            break
        except urllib.error.HTTPError as e:
            detail = e.read().decode(errors="replace")[:500]
            if e.code in RETRYABLE and attempt == 0:
                time.sleep(RETRY_DELAY)
                continue
            raise ProviderError(f"HTTP {e.code}: {detail}")
        except (urllib.error.URLError, TimeoutError) as e:
            if attempt == 0:
                time.sleep(RETRY_DELAY)
                continue
            raise ProviderError(f"network error: {getattr(e, 'reason', e)}")
        except ValueError:
            raise ProviderError("response is not JSON")
    try:
        text = (data["choices"][0]["message"]["content"] or "").strip()
    except (KeyError, IndexError, TypeError):
        raise ProviderError(f"unexpected response: {json.dumps(data, ensure_ascii=False)[:300]}")
    if not text:
        raise ProviderError("empty response")
    return text


def copilot_prompt(system, messages):
    """The CLI takes one prompt, so the conversation is flattened with role tags."""
    tags = {"user": "사용자", "assistant": "AI"}
    convo = "\n\n".join(f"[{tags[m['role']]}]\n{m['content']}" for m in messages)
    return (
        f"{system}\n\n---\n\n"
        "아래 대화의 마지막 [사용자] 메시지에 답하라. 도구는 쓰지 말고, 답변 텍스트만 출력하라.\n\n"
        f"{convo}"
    )


def call_copilot(p, key, system, messages):
    """GitHub Copilot CLI, authenticated by the workflow's GITHUB_TOKEN (copilot-requests: write)."""
    npx = shutil.which("npx")
    if not npx:
        raise ProviderError("npx not found")
    # ponytail: relies only on -p/-s/--model; tool use is denied because non-interactive runs
    # reject anything not pre-approved. Add --available-tools/--deny-tool if a future CLI changes that.
    with tempfile.TemporaryDirectory() as empty:
        # Empty cwd (no repo files) and a minimal env (no other AI keys) for an agent that reads untrusted text.
        env = {"PATH": os.environ.get("PATH", ""), "HOME": os.environ.get("HOME", empty), "GITHUB_TOKEN": key}
        cmd = [npx, "-y", COPILOT_PKG, "-p", copilot_prompt(system, messages), "-s", "--model", p["model"]]
        try:
            r = subprocess.run(cmd, cwd=empty, env=env, capture_output=True, text=True,
                               encoding="utf-8", errors="replace", timeout=COPILOT_TIMEOUT)
        except subprocess.TimeoutExpired:
            raise ProviderError(f"timed out after {COPILOT_TIMEOUT}s")
        except OSError as e:
            raise ProviderError(f"could not start: {e}")
    if r.returncode != 0:
        raise ProviderError(f"exit {r.returncode}: {(r.stderr or r.stdout).strip()[-500:]}")
    text = r.stdout.strip()
    if not text:
        raise ProviderError("empty response")
    return text


def chat(system, messages, providers, mode="fallback"):
    """Try providers in order ("single": only the first). Returns (text, "name/model") or exits listing every failure."""
    errors = []
    for p in providers[:1] if mode == "single" else providers:
        label = f"{p['name']}/{p['model']}"
        key = os.environ.get(p["key_env"], "").strip()
        if not key:
            errors.append(f"{p['name']}: skipped ({p['key_env']} not set)")
            print(errors[-1], file=sys.stderr)
            continue
        call = call_copilot if p.get("type") == "copilot-cli" else call_openai
        try:
            text = call(p, key, system, messages)
        except ProviderError as e:
            errors.append(f"{p['name']}: {e}")
            print(f"{label} failed: {e}", file=sys.stderr)
            continue
        print(f"Answered by {label}", file=sys.stderr)
        return text, label
    sys.exit(f"All providers failed (provider_mode: {mode}):\n" + "\n".join(f"- {x}" for x in errors))


# ---------- topic ----------

def pick_difficulty(cfg, override):
    """The manual-run input wins; empty or "config" means config.json difficulty."""
    value = (override or "").strip()
    source = "difficulty input"
    if value in ("", "config"):
        value, source = cfg.get("difficulty"), "config.json difficulty"
    if value not in DIFFICULTIES:
        raise ValueError(f"{source} must be one of {', '.join(DIFFICULTIES)}, got {value!r}")
    return value


def load_schedule(cfg):
    """topic_days (default: every day). Unchecked topics never block a new one: they pile up in CHECKLIST.md."""
    days = cfg.get("topic_days", list(WEEKDAYS))
    if (not isinstance(days, list) or not days or not all(isinstance(d, str) for d in days)
            or len(set(days)) != len(days) or not set(days) <= set(WEEKDAYS)):
        raise ValueError(f"config.json: topic_days must be a non-empty list of {', '.join(WEEKDAYS)} without duplicates")
    return days


def skip_reason(days, now, exists_today):
    """Why a scheduled run should not create a topic, or None."""
    if exists_today:
        return f"topic for {now:%Y-%m-%d} already exists"
    day = WEEKDAYS[now.weekday()]
    if day not in days:
        return f"{day} is not in topic_days"
    return None


def load_categories(cfg):
    cats = cfg.get("categories")
    if not isinstance(cats, list) or not cats:
        raise ValueError("config.json: categories must be a non-empty list")
    for c in cats:
        if not isinstance(c, str) or not CATEGORY_NAME.fullmatch(c):
            raise ValueError(f"config.json: bad category {c!r} (use lowercase kebab-case, e.g. api-design)")
    return cats


def pick_labels(raw, primary, allowed):
    """Primary first, then the model's picks that exist in config. Unknown names are dropped, never created."""
    picks = [x for x in raw if isinstance(x, str)] if isinstance(raw, list) else []
    labels = [primary]
    for x in picks:
        if x in allowed and x not in labels:
            labels.append(x)
    return labels[:MAX_LABELS]


def json_object(text):
    """No provider-specific JSON mode: take the outermost {...}, which also drops code fences and chatter."""
    start, end = text.find("{"), text.rfind("}")
    if start == -1 or end < start:
        raise ValueError("no JSON object in response")
    obj = json.loads(text[start:end + 1])  # json.JSONDecodeError is a ValueError
    if not isinstance(obj, dict):
        raise ValueError("not an object")
    return obj


def count_text(difficulty):
    """'제약 2개, 선택지 2~3개, 관점 3개' for the request."""
    return ", ".join(f"{COUNT_NAMES[f]} {lo}개" if lo == hi else f"{COUNT_NAMES[f]} {lo}~{hi}개"
                     for f, (lo, hi) in DIFFICULTY_COUNTS[difficulty].items())


def parse_topic(text, primary, allowed, difficulty):
    """Parse and validate the model's JSON against the requested difficulty. Raises ValueError on anything off-spec."""
    t = json_object(text)
    for f in FIELDS:
        if f not in t:
            raise ValueError(f"missing field: {f}")
    for f in TEXT_FIELDS:
        if not isinstance(t[f], str) or not t[f].strip():
            raise ValueError(f"empty field: {f}")
    t["labels"] = pick_labels(t["labels"], primary, allowed)
    for f, (lo, hi) in {**DIFFICULTY_COUNTS[difficulty], "terms": TERMS_COUNT}.items():
        xs = t[f]
        if not isinstance(xs, list) or len(xs) < lo or not all(isinstance(x, str) and x.strip() for x in xs):
            raise ValueError(f"{f} must be at least {lo} non-empty strings")
        if f == "terms" and len(xs) > hi:
            raise ValueError(f"terms must be at most {hi}")
        # ponytail: extra items are cut, not rejected, so one surplus item does not cost the day's topic
        t[f] = xs[:hi]
    if t["difficulty"] not in DIFFICULTIES:
        raise ValueError(f"bad difficulty: {t['difficulty']}")
    t["difficulty"] = difficulty  # what was asked for, even if the model labelled it differently
    t["title"] = " ".join(t["title"].split())  # single line: used in the checklist line and the commit message
    return t


def slugify(s):
    return re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")[:60].strip("-") or "topic"


def bullets(xs):
    return "\n".join(f"- {x.strip()}" for x in xs)


def term_line(x):
    """'멱등성(idempotency): 뜻' -> '**멱등성(idempotency)**: 뜻'. No colon: left as is."""
    name, sep, rest = x.strip().partition(":")
    return f"**{name.strip()}**: {rest.strip()}" if sep and name.strip() else x.strip()


def badge(label, message, color):
    """shields.io static badge. '-' and '_' separate parts of the path, so they are doubled.
    The alt text keeps the value readable where images are not shown (and for the AI)."""
    def esc(s):
        return quote(s.replace("-", "--").replace("_", "__"), safe="")
    return f"![{label}: {message}](https://img.shields.io/badge/{esc(label)}-{esc(message)}-{color}?style=flat-square)"


def render(t, day, model):
    return (
        "---\n"
        f"date: {day}\n"
        f"title: {json.dumps(t['title'], ensure_ascii=False)}\n"
        f"category: {t['labels'][0]}\n"
        f"labels: [{', '.join(t['labels'])}]\n"
        f"difficulty: {t['difficulty']}\n"
        f"model: {json.dumps(model)}\n"
        "---\n\n"
        f"# {t['title']}\n\n"
        f"{badge('분야', ' · '.join(t['labels']), CATEGORY_COLOR)}\n\n"
        f"{badge('난이도', t['difficulty'], DIFFICULTY_COLORS[t['difficulty']])}\n\n"
        f"## 고민 배경\n\n{t['background'].strip()}\n\n"
        f"## 실무 맥락\n\n{t['situation'].strip()}\n\n{bullets(t['constraints'])}\n\n"
        f"## 비교할 선택지\n\n{bullets(t['options'])}\n\n"
        f"## 핵심 용어\n\n{bullets(term_line(x) for x in t['terms'])}\n\n"
        f"## 생각해 볼 관점\n\n{bullets(t['perspectives'])}\n"
    )


def recent_titles(topics_dir, limit=RECENT_LIMIT):
    titles = []
    for path in sorted(topics_dir.glob("*/*/*.md"))[-limit:]:
        for line in path.read_text(encoding="utf-8").splitlines():
            if line.startswith("title: "):
                titles.append(json.loads(line[len("title: "):]))
                break
    return titles


def set_output(**kv):
    out = os.environ.get("GITHUB_OUTPUT")
    if not out:
        for k, v in kv.items():
            print(f"{k}={v}")
        return
    with open(out, "a", encoding="utf-8") as f:
        for k, v in kv.items():
            f.write(f"{k}={v}\n")


def load_profile(cfg):
    """(experience_years, stack): who the AI writes for. 0 years = student or job seeker."""
    years, stack = cfg.get("experience_years", 0), cfg.get("stack", [])
    if type(years) is not int or years < 0:
        raise ValueError("config.json: experience_years must be an integer >= 0 (0 = student or job seeker)")
    if not isinstance(stack, list) or not all(isinstance(s, str) and s.strip() for s in stack):
        raise ValueError("config.json: stack must be a list of non-empty strings")
    return years, [s.strip() for s in stack]


def with_profile(system, cfg):
    """Append the user's experience and stack to the topic prompt."""
    years, stack = load_profile(cfg)
    who = "0년차 (학생·취업 준비, 실무 운영 경험은 적음)" if years == 0 else f"{years}년차 백엔드 개발자"
    lines = [f"- 경력: {who}"] + ([f"- 주 스택: {', '.join(stack)}"] if stack else [])
    return (f"{system.rstrip()}\n\n## 사용자\n\n" + "\n".join(lines)
            + "\n\n설명 깊이, 용어, 예시는 이 경력과 스택에 맞춘다.\n")


def cmd_topic():
    now = datetime.now(KST)
    day = now.strftime("%Y-%m-%d")
    month_dir = TOPICS / now.strftime("%Y/%m")
    cfg = load_config()
    try:
        cats = load_categories(cfg)
        providers, mode = load_providers(cfg)
        difficulty = pick_difficulty(cfg, os.environ.get("DIFFICULTY"))
        days = load_schedule(cfg)
        system = with_profile((PROMPTS / "topic-generator.md").read_text(encoding="utf-8"), cfg)
    except ValueError as e:
        sys.exit(str(e))
    if os.environ.get("EVENT_NAME") == "schedule":  # a manual run always creates a topic
        reason = skip_reason(days, now, any(month_dir.glob(f"{day}-*.md")))
        if reason:
            print(f"Skipping scheduled topic: {reason}")
            return
    category = os.environ.get("CATEGORY", "").strip() or cats[now.toordinal() % len(cats)]
    if category not in cats:
        sys.exit(f"Unknown category {category!r}. Add it to config.json first. Valid: {', '.join(cats)}")
    keyword = os.environ.get("KEYWORD", "").strip()

    request = (
        f"주 분야 (primary category): {category}\n"
        f"선택 가능한 분야 목록 (labels는 여기서만 고를 것): {', '.join(cats)}\n"
        f"난이도: {difficulty}\n"
        f"개수 (정확히 지킬 것): {count_text(difficulty)}\n"
    )
    if keyword:
        request += f"함께 고려할 키워드: {keyword}\n"
    recent = recent_titles(TOPICS)
    if recent:
        request += "\n최근 다룬 주제 (겹치지 않게 할 것):\n" + "\n".join(f"- {x}" for x in recent) + "\n"

    messages = [{"role": "user", "content": request}]
    for attempt in range(2):  # one retry when the model breaks the JSON contract
        text, model = chat(system, messages, providers, mode)
        try:
            t = parse_topic(text, category, cats, difficulty)
            break
        except ValueError as e:  # json.JSONDecodeError is a ValueError
            print(f"Invalid topic response from {model}: {e}", file=sys.stderr)
    else:
        sys.exit("No valid topic returned; no file written")

    base = f"{day}-{slugify(t['slug'])}"
    path = month_dir / f"{base}.md"
    n = 2
    while path.exists():
        path = month_dir / f"{base}-{n}.md"
        n += 1
    month_dir.mkdir(parents=True, exist_ok=True)
    path.write_text(render(t, day, model), encoding="utf-8")
    rel = path.relative_to(ROOT).as_posix()
    set_output(path=rel, title=f"[{day}] {t['title']}")
    print(f"Wrote {rel}")


# ---------- checklist ----------

def link_text(s):
    return s.replace("\\", "\\\\").replace("[", "\\[").replace("]", "\\]")


def sync_checklist(text, topics, today):
    """CHECKLIST.md brought up to date: a '- [ ]' line at the end for each topic not listed yet
    (topics: (path from the repo root, date, title) in path order), and ' · 완료 today' on a checked line
    without a date, removed again from an unchecked one. Lines are matched by their topics/ link and
    never removed, so the header and my own notes stay."""
    lines = (text or CHECKLIST_HEAD).rstrip("\n").split("\n")
    listed = set()
    for i, line in enumerate(lines):
        m = CHECK_LINE.match(line)
        if not m:
            continue
        listed.add(m[2])
        stamp = DONE_STAMP.search(line)
        if m[1] != " " and not stamp:
            lines[i] = f"{line.rstrip()} · 완료 {today}"
        elif m[1] == " " and stamp:
            lines[i] = line[:stamp.start()]
    new = [f"- [ ] {day} · [{link_text(title)}]({path})" for path, day, title in topics if path not in listed]
    if new and lines[-1].strip() and not re.match(r"\s*[-*] ", lines[-1]):  # a blank line after the header text
        new.insert(0, "")
    return "\n".join(lines + new) + "\n"


def checklist_done(text):
    """{topics/... path: completion date} of the checked lines with a date. A date I mistyped is ignored."""
    done = {}
    for line in (text or "").splitlines():
        m, stamp = CHECK_LINE.match(line), DONE_STAMP.search(line)
        if m and m[1] != " " and stamp:
            try:
                done[m[2]] = date.fromisoformat(stamp[1])
            except ValueError:
                print(f"Ignoring bad completion date in CHECKLIST.md: {line.strip()}", file=sys.stderr)
    return done


if __name__ == "__main__":
    if sys.argv[1:] != ["topic"]:
        sys.exit(__doc__)
    cmd_topic()


