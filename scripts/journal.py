#!/usr/bin/env python3
"""Daily engineering topic generator and Issue discussion helper (stdlib only).

Python only talks to the AI providers and formats text. All GitHub I/O is done
by `gh` in the workflows. Providers are tried in the order of config.json
`provider_order`. In "fallback" mode one without a key is skipped and one that fails
hands over to the next; in "single" mode only the first one is used.

Usage:
  journal.py topic                         # env: EVENT_NAME, CATEGORY, KEYWORD, DIFFICULTY, OPEN_TOPICS
  journal.py request <body.md>             # topic request Issue form -> category, keyword, difficulty outputs
  journal.py reply <thread.json> <out.md>  # env: OWNER
  journal.py conclude <thread.json> <out.md>  # env: OWNER; writes nothing unless the latest comment is /end
  journal.py archive <thread.json>         # env: OWNER
  journal.py stale <issues.json>           # env: OWNER; prints the open topic Issues to close as skipped
  CHECK=1 journal.py topic|reply|conclude|closed ...  # stop right before the AI call: write the
                                           # loading comment, output `loading` (nothing if there is no work)

<thread.json> is the output of `gh issue view N --json title,body,comments,url`.
"""
import json
import os
import random
import re
import shutil
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path
from urllib.parse import quote

ROOT = Path(__file__).resolve().parent.parent
TOPICS = ROOT / "topics"
PROMPTS = ROOT / "prompts"
LOADING_ART = ROOT / "assets" / "loading"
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
# Fixed, not AI-written: the opening question must always be easy, and the blanks map to 입장·근거·조건.
FIRST_COMMENT = (
    "## 첫 댓글\n\n"
    "관점을 모두 답할 필요는 없다. 하나만 골라 내 입장과 근거를 쓴다. "
    "어디서 시작할지 모르겠다면 아래 질문부터 답한다.\n\n"
    "> 지금 직관으로 고른다면 위 '비교할 선택지' 중 무엇인가? 이유 하나만 써 보자.\n\n"
    "답 형식 (선택 사항, 복사해서 채우기):\n\n"
    "```\n"
    "나는 ___를 고르겠다.\n"
    "이유: ___\n"
    "단, ___라면 다르게 고를 것 같다.\n"
    "```\n"
)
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
CATEGORY_COLOR = "1D76DB"  # same as the category labels (daily-topic.yml)
CATEGORY_NAME = re.compile(r"[a-z0-9]+(-[a-z0-9]+)*")  # safe as a GitHub label and a shell argument
MAX_LABELS = 3
MARKER = re.compile(r"<!-- file: (topics/\d{4}/\d{2}/[A-Za-z0-9_-]+\.md) -->")
WEEKDAYS = ("mon", "tue", "wed", "thu", "fri", "sat", "sun")  # datetime.weekday() order
REQUEST_FIELDS = {"분야": "category", "난이도": "difficulty", "키워드": "keyword"}  # Issue form labels
AUTO_CATEGORY = "자동(순환)"
COMMAND = re.compile(r"/([a-z]+)(?=\s|$)")
ARCHIVE_HEADER = "## 토론 기록"
CONCLUSION_HEADER = "## 결론"
CONCLUSION_MARK = "<!-- conclusion -->"
LOADING_MARK = "<!-- loading -->"  # 'AI is writing' placeholder; the workflow replaces it with the result
LOADING_TEXT = {"topic": "오늘의 주제를 고르는 중입니다", "reply": "반론을 준비하는 중입니다",
                "conclusion": "결론을 정리하는 중입니다"}
END = "end"  # /end: handled in code (conclude job), not a prompts/commands file
# argument checklist (Toulmin: claim+grounds, rebuttal, qualifier; plus alternatives and a settled position)
CHECKS = ("주장", "반례", "조건", "대안", "입장")  # 주장·근거, 반례 대응, 조건·한계, 대안 비교, 입장 정리
PROGRESS_LINE = re.compile(r"^[\s*_>-]*진행도[\s*_]*[:：](.*)$")
PROGRESS_MARK = re.compile(r"<!-- progress: ([01]{5}) -->")
# Discussion phases (Kaner's diamond: diverge, converge, close), kept as hidden marks in the bot replies
PHASE_MARK = re.compile(r"<!-- phase: (converge|close) -->")
TARGETS = CHECKS[:4]  # what a challenge reply aims at; 입장 is the converge question's job
TARGET_MARK = re.compile(r"<!-- target: (\S+) -->")  # the item a challenge reply aimed at, see pick_target
TONES = {"반말": "반말(~해, ~야)로 쓴다.", "존댓말": "존댓말(~해요, ~입니다)로 쓴다.",
         "평서체": "평서체(~다)로 쓰고, 질문은 '~는가?'로 끝낸다."}  # config.json reply_tone
CONVERGE_MARK = "<!-- phase: converge -->"
CLOSE_MARK = "<!-- phase: close -->"
CONVERGE_NOTE = ("\n\n> 답을 댓글로 쓰면 됩니다. 답을 쓴 뒤 다른 댓글 없이 Issue를 Close하면(또는 댓글창에 쓰고 "
                 "'Close with comment') 그 답이 그대로 결론 문장이 됩니다.")
CLOSE_TEXT = ("입장 정리를 확인했습니다. Issue를 Close하면 방금 쓴 답을 결론 문장으로 삼아 결론을 정리합니다. "
              "더 이어가고 싶으면 댓글을 계속 다세요. 다시 반론과 질문으로 답하고, 결론은 마지막 입장으로 정리합니다.")
CODE = re.compile(r"```.*?```|`[^`\n]*`", re.S)
DONE_PREFIX = "완료: "
SKIP_PREFIX = "건너뜀: "  # closed as not planned (or duplicate): kept in the record, not counted as done
CLOSE_COMMENT_SECONDS = 10  # 'Close with comment' posts the comment, then closes within a second or two
RECENT_LIMIT = 30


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
    """topic_days (default: every day) and max_open_topics (default 0 = no limit)."""
    days = cfg.get("topic_days", list(WEEKDAYS))
    if (not isinstance(days, list) or not days or not all(isinstance(d, str) for d in days)
            or len(set(days)) != len(days) or not set(days) <= set(WEEKDAYS)):
        raise ValueError(f"config.json: topic_days must be a non-empty list of {', '.join(WEEKDAYS)} without duplicates")
    limit = cfg.get("max_open_topics", 0)
    if type(limit) is not int or limit < 0:  # type() check: bool is an int subclass
        raise ValueError("config.json: max_open_topics must be an integer >= 0 (0 = no limit)")
    return days, limit


def load_skip_days(cfg):
    """skip_after_days: a topic with no comment of mine this many days after it opened is closed as skipped (0 = never)."""
    days = cfg.get("skip_after_days", 0)
    if type(days) is not int or days < 0:  # type() check: bool is an int subclass
        raise ValueError("config.json: skip_after_days must be an integer >= 0 (0 = never)")
    return days


def skip_reason(days, limit, now, exists_today, open_topics):
    """Why a scheduled run should not create a topic, or None. open_topics is None when unknown."""
    if exists_today:
        return f"topic for {now:%Y-%m-%d} already exists"
    day = WEEKDAYS[now.weekday()]
    if day not in days:
        return f"{day} is not in topic_days"
    if limit and open_topics is not None and open_topics >= limit:
        return f"{open_topics} topics are open (max_open_topics: {limit})"
    return None


def parse_request(body):
    """Topic request Issue form body ("### 분야\\n\\ndatabase ...") -> category, difficulty, keyword."""
    out = dict.fromkeys(REQUEST_FIELDS.values(), "")
    parts = re.split(r"^### +(.+?)\s*$", (body or "").replace("\r\n", "\n"), flags=re.M)
    for label, value in zip(parts[1::2], parts[2::2]):
        key = REQUEST_FIELDS.get(label)
        if key:
            value = " ".join(value.split())  # one line, so it is safe in GITHUB_OUTPUT
            out[key] = "" if value in ("_No response_", AUTO_CATEGORY) else value
    return out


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
    t["title"] = " ".join(t["title"].split())  # single line: used as Issue title and output value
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
        f"## 생각해 볼 관점\n\n{bullets(t['perspectives'])}\n\n"
        f"{FIRST_COMMENT}"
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


def signature(model):
    """Which AI wrote this, for Issue bodies and reply comments.
    Code span: a model id like "@cf/..." must not turn into a GitHub @mention."""
    return f"\n\n<sub>— `{model}`</sub>\n"


def command_help():
    """'**댓글 명령어** ...' line from each command file's first line ("# 실마리 하나만"), then the /end line."""
    cmds = load_commands()
    items = " · ".join(f"`/{name}` {text.splitlines()[0].lstrip('# ').strip()}" for name, text in cmds.items())
    line = f"**댓글 명령어** (댓글 맨 앞에 쓰면 그 답글만 바뀜): {items}\n\n" if cmds else ""
    return line + ("**마무리**: Issue를 Close하면 결론을 정리해 댓글로 닮. 'Close with comment'로 쓴 댓글은 그대로 결론이 됨. "
                   f"댓글 맨 앞 `/{END}`(또는 `/{END} 내 결론`)도 같음. 'Close as not planned'는 결론 없이 기록만 남김\n\n")


def issue_body(md, rel_path, model):
    # The blank line before "---" matters: right under text it would turn that line into a heading.
    # The same guidance is in every Issue, so it is folded. GitHub renders Markdown inside <details>
    # only with a blank line after </summary> and before </details>.
    return (
        f"{strip_frontmatter(md).rstrip()}{signature(model)}\n---\n\n"
        "<details>\n<summary>진행 방법 · 댓글 명령어 · 마무리</summary>\n\n"
        "**진행 방법**\n"
        "1. 위 '첫 댓글' 안내대로 토론 전 나의 생각을 적는다.\n"
        "2. 댓글을 달 때마다 AI가 반론 하나와 질문 하나로 답한다. 결론은 대신 내리지 않는다. "
        "모르겠으면 모르겠다고 써도 된다: 실마리를 주고, 그래도 모르면 '다음에 공부할 것'으로 남긴다.\n"
        "3. 충분히 깊어지면 AI가 최종 입장을 묻는다. 댓글로 답한 뒤 Close하거나, 댓글창에 쓰고 "
        "'Close with comment'를 누르면 그 답이 결론 문장이 된다.\n"
        "4. Issue를 Close하면 결론(근거, 조건, 달라진 점, 공부할 것)이 댓글로 정리되고 "
        "토론 전체가 기록 파일에 남는다.\n\n"
        f"{command_help()}"
        "</details>\n\n"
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


def loading_body(kind):
    """CodeRabbit-style placeholder: a random animated ASCII art (one of LOADING_ART/*.svg, its <title> as alt)
    and what the AI is doing. Adding an SVG to the folder adds an art."""
    art = random.choice(sorted(LOADING_ART.glob("*.svg")))
    alt = re.search(r"<title>(.*?)</title>", art.read_text(encoding="utf-8"))[1]
    img = (f"https://raw.githubusercontent.com/{os.environ.get('GITHUB_REPOSITORY', '')}/main/"
           f"{art.relative_to(ROOT).as_posix()}")
    return (f'{LOADING_MARK}\n> [!NOTE]\n> <img src="{img}" width="256" alt="{alt}">\n>\n'
            f"> {LOADING_TEXT[kind]}. 1~2분 걸릴 수 있습니다. 끝나면 이 자리가 결과로 바뀝니다.\n")


def check_only(kind):
    """CHECK=1 run: the AI call comes next, so write the loading text, output its path and stop.
    The workflow shows it only then, so a run with nothing to do never flashes a loading comment."""
    if not os.environ.get("CHECK"):
        return False
    path = Path(os.environ.get("RUNNER_TEMP") or tempfile.gettempdir()) / "loading.md"
    path.write_text(loading_body(kind), encoding="utf-8")
    set_output(loading=str(path))
    return True


def cmd_topic():
    now = datetime.now(KST)
    day = now.strftime("%Y-%m-%d")
    month_dir = TOPICS / now.strftime("%Y/%m")
    cfg = load_config()
    try:
        cats = load_categories(cfg)
        providers, mode = load_providers(cfg)
        difficulty = pick_difficulty(cfg, os.environ.get("DIFFICULTY"))
        days, limit = load_schedule(cfg)
        system = with_profile((PROMPTS / "topic-generator.md").read_text(encoding="utf-8"), cfg)
    except ValueError as e:
        sys.exit(str(e))
    if os.environ.get("EVENT_NAME") == "schedule":  # manual runs and Issue requests always create a topic
        count = os.environ.get("OPEN_TOPICS", "").strip()
        reason = skip_reason(days, limit, now, any(month_dir.glob(f"{day}-*.md")),
                             int(count) if count.isdigit() else None)
        if reason:
            print(f"Skipping scheduled topic: {reason}")
            return
    category = os.environ.get("CATEGORY", "").strip() or cats[now.toordinal() % len(cats)]
    if category not in cats:
        sys.exit(f"Unknown category {category!r}. Add it to config.json first. Valid: {', '.join(cats)}")
    keyword = os.environ.get("KEYWORD", "").strip()
    if check_only("topic"):
        return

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

    base =f"{day}-{slugify(t['slug'])}"
    path = month_dir / f"{base}.md"
    n = 2
    while path.exists():
        path = month_dir / f"{base}-{n}.md"
        n += 1
    month_dir.mkdir(parents=True, exist_ok=True)
    md = render(t, day, model)
    path.write_text(md, encoding="utf-8")
    rel = path.relative_to(ROOT).as_posix()

    body_file = Path(os.environ.get("RUNNER_TEMP") or tempfile.gettempdir()) / "issue.md"
    body_file.write_text(issue_body(md, rel, model), encoding="utf-8")
    set_output(
        path=rel,
        title=f"[{day}] {t['title']}",
        issue_body=str(body_file),
        labels=",".join(["topic", *t["labels"]]),
    )
    print(f"Wrote {rel}")


def cmd_request(body_path):
    """Values are checked later by cmd_topic, which fails the run (and the workflow reports it on the Issue)."""
    set_output(**parse_request(Path(body_path).read_text(encoding="utf-8")))


# ---------- discussion ----------

def is_bot(login):
    return login.startswith("github-actions")  # gh prints "github-actions", REST prints "github-actions[bot]"


def thread_comments(thread, owner):
    """Owner and bot comments only; strangers on a public Issue are ignored.
    A loading comment left by a cancelled run is not a turn."""
    for c in thread.get("comments", []):
        login = (c.get("author") or {}).get("login", "")
        if (login == owner or is_bot(login)) and LOADING_MARK not in c.get("body", ""):
            yield login, c


def load_commands():
    """Comment commands: one prompts/commands/<name>.md per command. Adding a file adds a command."""
    return {p.stem: p.read_text(encoding="utf-8").strip() for p in sorted((PROMPTS / "commands").glob("*.md"))}


def split_command(body, known):
    """'/hint 내 생각은...' -> ('hint', '내 생각은...'). Only known names count, so '/api 설계는...' stays text."""
    text = body.strip()
    m = COMMAND.match(text)
    if m and m.group(1) in known:
        return m.group(1), text[m.end():].strip()
    return None, body


def latest_mine(thread, owner):
    mine = [c["body"] for login, c in thread_comments(thread, owner) if not is_bot(login)]
    return mine[-1] if mine else None


def end_text(body):
    """'/end 내 결론' -> '내 결론', bare '/end' -> '', anything else (also '/endpoint ...') -> None."""
    name, rest = split_command(body or "", {END})
    return rest if name == END else None


def load_profile(cfg):
    """(experience_years, stack): who the AI writes for. 0 years = student or job seeker."""
    years, stack = cfg.get("experience_years", 0), cfg.get("stack", [])
    if type(years) is not int or years < 0:
        raise ValueError("config.json: experience_years must be an integer >= 0 (0 = student or job seeker)")
    if not isinstance(stack, list) or not all(isinstance(s, str) and s.strip() for s in stack):
        raise ValueError("config.json: stack must be a list of non-empty strings")
    return years, [s.strip() for s in stack]


def with_profile(system, cfg):
    """Append the user's experience and stack to a system prompt (topic, reply, conclusion)."""
    years, stack = load_profile(cfg)
    who = "0년차 (학생·취업 준비, 실무 운영 경험은 적음)" if years == 0 else f"{years}년차 백엔드 개발자"
    lines = [f"- 경력: {who}"] + ([f"- 주 스택: {', '.join(stack)}"] if stack else [])
    return (f"{system.rstrip()}\n\n## 사용자\n\n" + "\n".join(lines)
            + "\n\n설명 깊이, 용어, 예시는 이 경력과 스택에 맞춘다.\n")


def load_wrap_up(cfg):
    """wrap_up rule: ask the converge question once I wrote min_comments comments and min_checks items are met."""
    w = cfg.get("wrap_up", {})
    n, k = (w.get("min_comments", 3), w.get("min_checks", 4)) if isinstance(w, dict) else (None, None)
    if type(n) is not int or n < 1 or type(k) is not int or not 1 <= k <= len(CHECKS):
        raise ValueError(f"config.json: wrap_up needs min_comments >= 1 and min_checks 1-{len(CHECKS)}")
    return n, k


def split_progress(text):
    """AI reply -> (reply without its '진행도:' line, met checklist keys). Keys are None if the line is off-format."""
    lines = text.rstrip().splitlines()
    idx = next((i for i in reversed(range(len(lines))) if PROGRESS_LINE.match(lines[i])), None)
    if idx is None:
        return text.rstrip(), None
    body = "\n".join(lines[:idx] + lines[idx + 1:]).rstrip()
    marks = {k: v.upper() for k, v in re.findall(r"(\w+)\s*=\s*([OoXx])", PROGRESS_LINE.match(lines[idx]).group(1))}
    if any(k not in marks for k in CHECKS):
        return body, None
    return body, {k for k in CHECKS if marks[k] == "O"}


def previous_progress(thread, owner):
    """Items met in earlier replies: progress only goes up, so a weak model cannot flip them back."""
    done = set()
    for login, c in thread_comments(thread, owner):
        if is_bot(login):
            for m in PROGRESS_MARK.finditer(c["body"]):
                done |= {k for k, bit in zip(CHECKS, m.group(1)) if bit == "1"}
    return done


def progress_block(checked):
    """Hidden progress marker, read back by previous_progress. The checklist itself is never shown in the reply."""
    return f"\n\n<!-- progress: {''.join('1' if k in checked else '0' for k in CHECKS)} -->"


def has_text(body, commands):
    """A comment with something to say: a bare command ('/hint') is not one."""
    return bool(split_command(body, {*commands, END})[1].strip())


def reply_phase(thread, owner, rule, command, commands=()):
    """Phase of the next reply: challenge (one rebuttal, one question), converge (ask my final position, once),
    close (fixed wrap-up after I answered it, no AI). After close it is challenge again; a command never moves it.
    A comment with only a command does not count towards min_comments."""
    comments = list(thread_comments(thread, owner))
    marks = {m for login, c in comments if is_bot(login) for m in PHASE_MARK.findall(c["body"])}
    if command or "close" in marks:
        return "challenge"
    if "converge" in marks:
        return "close"
    mine = sum(1 for login, c in comments if not is_bot(login) and has_text(c["body"], commands))
    min_comments, min_checks = rule
    return "converge" if mine >= min_comments and len(previous_progress(thread, owner)) >= min_checks else "challenge"


def question_count(text):
    """Question marks outside code: a SQL '?' placeholder is not a question."""
    plain = CODE.sub("", text)
    return plain.count("?") + plain.count("？")


def build_messages(thread, owner, commands=()):
    topic = MARKER.sub("", thread["body"]).strip()
    turns = [("user", f"오늘의 주제:\n{thread['title']}\n\n{topic}")]
    for login, c in thread_comments(thread, owner):
        role = "assistant" if is_bot(login) else "user"
        body = c["body"]
        if role == "user":
            body = split_command(body, {*commands, END})[1] or "(추가 의견 없음)"
        if turns[-1][0] == role:  # merge consecutive turns of the same role
            turns[-1] = (role, f"{turns[-1][1]}\n\n{body}")
        else:
            turns.append((role, body))
    return [{"role": r, "content": t} for r, t in turns]


def reply_system(thread, owner, commands, phase="challenge"):
    """Discussion prompt, plus the instruction of a command at the start of the latest owner comment,
    the converge instruction, or (a plain challenge) the checklist items not met yet."""
    system = (PROMPTS / "discussion.md").read_text(encoding="utf-8")
    name = split_command(latest_mine(thread, owner) or "", commands)[0]
    if name:
        system += (f"\n\n## 이번 답글 지시 (/{name})\n\n"
                   "아래 지시는 위의 '형식'보다 우선한다. '범위', '하지 않는 것', '진행도', 한국어 규칙은 그대로 지킨다.\n\n"
                   f"{commands[name]}\n")
    elif phase == "converge":
        system += ("\n\n## 이번 답글: 수렴\n\n"
                   "아래 지시는 위의 '역할', '질문 유형', '되물을 때', '형식'보다 우선한다. "
                   "'하지 않는 것', '진행도', 한국어 규칙은 그대로 지킨다.\n\n"
                   "- 반론하지 않는다. 질문도 쓰지 않는다. 입장을 정리하는 질문은 시스템이 답글 뒤에 붙인다.\n"
                   "- 사용자가 되물었으면 뜻을 한두 문장으로 푼다. AI의 생각을 물었으면 위 'AI의 생각을 물을 때'대로 "
                   "관점만 밝힌다. 그 밖에는 남은 쟁점을 한 문장으로만 짚는다.\n"
                   "- 사용자의 입장을 대신 정리하지 않는다.\n")
    else:
        target, todo = pick_target(thread, owner)
        if target:
            system += ("\n\n## 이번 답글이 겨냥할 항목\n\n"
                       f"{target}. 아직 채우지 못한 항목은 {', '.join(todo)}이다 (지난 답글까지의 판정). "
                       "이번 댓글로 이미 채웠다면 남은 다른 항목을 겨냥한다.\n")
    options = topic_bullets(thread, "비교할 선택지")
    if options:  # last, so a long thread cannot push the decision out of the model's view
        numbers = topic_bullets(thread, "실무 맥락")
        system = (system.rstrip() + "\n\n## 이번 토론의 선택지\n\n" + bullets(options) + "\n\n"
                   + (f"실무 맥락 수치: {' · '.join(numbers)}\n\n" if numbers else "")
                   + "반론, 반례, 실마리, 질문은 모두 위 선택지 중 무엇을 고를지를 가르는 논점만 다룬다. "
                   "모든 선택지에 똑같이 걸리는 한계(예: DB 커넥션 풀, DB 처리량)는 쓰지 않는다. "
                   "질문에는 위 선택지 이름을 하나 이상 쓴다.\n")
    return system


def topic_bullets(thread, heading):
    """Bullets under '## heading' in the Issue body (see render), or [] for a body without that section."""
    body = thread["body"].replace("\r\n", "\n")
    m = re.search(rf"^## {re.escape(heading)}\n(.*?)(?=^## |\Z)", body, re.M | re.S)
    return [line[2:].strip() for line in m[1].splitlines() if line.startswith("- ")] if m else []


def converge_question(thread):
    """Fixed, not AI-written: a weak model asked about the latest tangent instead of the topic's options (#6)."""
    options = topic_bullets(thread, "비교할 선택지")
    among = ", ".join(f"'{o}'" for o in options) if options else "'비교할 선택지'"
    return (f"\n\n**입장 정리**: 처음 고른 선택지와 지금 고르는 선택지는 {among} 중 무엇이고, "
            "달라졌다면 무엇 때문인가요?")


def pick_target(thread, owner):
    """(item, items not met yet) for a plain challenge reply: the first item not met yet, skipping the one
    the last challenge reply aimed at while another is left, so one item the model keeps judging unmet
    cannot pin the whole discussion to the same point."""
    todo = [k for k in TARGETS if k not in previous_progress(thread, owner)]
    aimed = [m for login, c in thread_comments(thread, owner) if is_bot(login) for m in TARGET_MARK.findall(c["body"])]
    last = aimed[-1] if aimed else None
    return next((k for k in todo if k != last), todo[0] if todo else None), todo


def reply_tone(cfg):
    """System prompt section for config.json reply_tone (default 존댓말), so replies never mix registers."""
    tone = cfg.get("reply_tone", "존댓말")
    if tone not in TONES:
        raise ValueError(f"config.json: reply_tone must be one of {', '.join(TONES)}, got {tone!r}")
    return f"\n## 말투\n\n{TONES[tone]} 토론 내내 다른 말투를 섞지 않는다.\n"


def cmd_reply(thread_path, out_path):
    thread = json.loads(Path(thread_path).read_text(encoding="utf-8"))
    owner = os.environ["OWNER"]
    if end_text(latest_mine(thread, owner)) is not None:
        print(f"Latest comment is /{END}, the conclude job handles it")
        return
    commands = load_commands()
    messages = build_messages(thread, owner, commands)
    if messages[-1]["role"] != "user":
        print("Last turn is already a reply, nothing to do")
        return
    try:
        cfg = load_config()
        providers, mode = load_providers(cfg)
        command = split_command(latest_mine(thread, owner) or "", commands)[0]
        phase = reply_phase(thread, owner, load_wrap_up(cfg), command, commands)
        system = with_profile(reply_system(thread, owner, commands, phase), cfg) + reply_tone(cfg)
    except ValueError as e:
        sys.exit(str(e))
    if check_only("reply"):
        return
    if phase == "close":  # I answered the converge question: a fixed wrap-up, no AI call
        Path(out_path).write_text(f"{CLOSE_TEXT}\n\n{CLOSE_MARK}\n", encoding="utf-8")
        return
    ask = system
    limit = 0 if phase == "converge" else 1  # converge: the code appends the only question
    for attempt in range(2):  # one retry when the reply asks too many questions; then it is posted as is
        text, model = chat(ask, messages, providers, mode)
        body, checked = split_progress(text)
        n = question_count(body)
        if n <= limit:
            break
        print(f"{model} asked {n} questions", file=sys.stderr)
        ask = system + (f"\n\n## 다시 쓰기\n\n방금 쓴 답글에 물음표가 {n}개 있었다. "
                        + ("모든 문장을 평서문으로 바꾼다.\n" if limit == 0 else
                           "반론은 평서문으로 바꾸고, 질문은 마지막 한 문장만 남긴다.\n"))
    if checked is not None:  # off-format progress line: leave progress out of this reply
        body += progress_block(checked | previous_progress(thread, owner))
    target = pick_target(thread, owner)[0] if phase == "challenge" and not command else None
    if target:  # what this reply aimed at, so the next one moves on
        body += f"\n\n<!-- target: {target} -->"
    if phase == "converge":
        body += f"{converge_question(thread)}{CONVERGE_NOTE}\n\n{CONVERGE_MARK}"
    Path(out_path).write_text(body + signature(model), encoding="utf-8")


CONCLUSION_LISTS = ("reasons", "corrections", "conditions", "to_study", "supplement")


def parse_conclusion(text, mine):
    """Validate the conclusion JSON. 'conclusion' may be empty only when I wrote it myself (mine)."""
    c = json_object(text)
    c.setdefault("corrections", [])  # the newest field: a model that leaves it out found nothing to correct
    for f in ("conclusion", "choice", "changes"):  # no default for choice: '' reads as '고르지 않음'
        if not isinstance(c.get(f), str):
            raise ValueError(f"{f} must be a string")
    for f in CONCLUSION_LISTS:
        v = c.get(f)
        if not isinstance(v, list) or not all(isinstance(x, str) and x.strip() for x in v):
            raise ValueError(f"{f} must be a list of non-empty strings")
    if not mine and not c["conclusion"].strip():
        raise ValueError("empty conclusion")
    return c


def render_conclusion(c, mine, model):
    """Conclusion comment. My own sentence (after /end) is kept verbatim; the AI only organises the rest."""
    def items(xs, empty):
        return "\n".join(f"- {' '.join(x.split())}" for x in xs) or f"- {empty}"

    # No block at all when there is nothing to correct: '없음' would read as 'the AI checked every fact'.
    fixes = f"**AI 사실 확인**\n\n{items(c['corrections'], '')}\n\n" if c["corrections"] else ""
    return (
        f"{CONCLUSION_HEADER}\n\n{(mine or c['conclusion']).strip()}\n\n"
        f"**고른 선택지**: {' '.join(c['choice'].split()) or '고르지 않음'}\n\n"
        f"**근거**\n\n{items(c['reasons'], '토론에서 다루지 않음')}\n\n"
        f"{fixes}"
        f"**적용 조건과 한계**\n\n{items(c['conditions'], '토론에서 다루지 않음')}\n\n"
        f"**처음과 달라진 점**\n\n{c['changes'].strip() or '토론에서 다루지 않음'}\n\n"
        f"**다음에 공부할 것**\n\n{items(c['to_study'], '없음')}\n\n"
        f"**AI 보충: 놓친 관점과 남은 질문**\n\n{items(c['supplement'], '없음')}\n\n"
        f"<sub>결론 문장: {'직접 작성' if mine else 'AI가 토론에서 정리'}</sub>{signature(model)}{CONCLUSION_MARK}\n"
    )


def write_conclusion(thread, owner, mine, out_path):
    """Ask the AI for the conclusion and write the comment. mine: my own conclusion sentence, or ''."""
    try:
        cfg = load_config()
        providers, mode = load_providers(cfg)
        system = with_profile((PROMPTS / "conclusion.md").read_text(encoding="utf-8"), cfg)
    except ValueError as e:
        sys.exit(str(e))
    if check_only("conclusion"):
        return
    if mine:
        system += ("\n\n## 사용자가 직접 쓴 결론\n\n"
                   f"{mine}\n\n결론 문장은 사용자가 이미 썼다. conclusion 필드는 빈 문자열로 두고, "
                   "나머지 필드는 이 결론과 토론을 바탕으로 정리한다.\n")
    messages = build_messages(thread, owner, load_commands())
    if messages[-1]["role"] != "user":  # a reply to an earlier comment landed after /end
        messages.append({"role": "user", "content": "(토론을 마무리한다)"})
    for attempt in range(2):  # one retry when the model breaks the JSON contract
        text, model = chat(system, messages, providers, mode)
        try:
            c = parse_conclusion(text, mine)
            break
        except ValueError as e:
            print(f"Invalid conclusion from {model}: {e}", file=sys.stderr)
    else:
        sys.exit("No valid conclusion returned")
    Path(out_path).write_text(render_conclusion(c, mine, model), encoding="utf-8")


def cmd_conclude(thread_path, out_path):
    thread = json.loads(Path(thread_path).read_text(encoding="utf-8"))
    owner = os.environ["OWNER"]
    mine = end_text(latest_mine(thread, owner))
    if mine is None:
        print(f"Latest comment is not /{END}, nothing to do")
        return
    write_conclusion(thread, owner, mine or converge_answer(thread, owner), out_path)


def close_comment(thread, owner):
    """Text written with 'Close with comment': the last comment is mine and lands right before closedAt.
    ponytail: a time window; a normal comment followed by Close within the window is taken as the conclusion too."""
    comments = thread.get("comments", [])
    if not comments or not thread.get("closedAt"):
        return ""
    last = comments[-1]
    if (last.get("author") or {}).get("login") != owner:
        return ""
    gap = (to_kst(thread["closedAt"]) - to_kst(last["createdAt"])).total_seconds()
    return last["body"].strip() if 0 <= gap <= CLOSE_COMMENT_SECONDS else ""


def converge_answer(thread, owner):
    """My answer to the converge question when I wrapped up right after it (Close or a bare /end), else ''.
    Only the fixed close reply may follow the answer: any other AI reply, or a comment of mine after the
    close reply, means the discussion went on, so the AI sums up my latest position instead."""
    comments = list(thread_comments(thread, owner))
    start = max((i for i, (login, c) in enumerate(comments) if is_bot(login) and CONVERGE_MARK in c["body"]),
                default=None)
    if start is None:
        return ""
    answer, closed = [], False
    for login, c in comments[start + 1:]:
        if is_bot(login):
            if closed or CLOSE_MARK not in c["body"]:
                return ""
            closed = True
        elif end_text(c["body"]) == "":  # bare /end
            continue
        elif closed:
            return ""
        else:
            answer.append(c["body"].strip())
    return "\n\n".join(answer)


def cmd_closed(thread_path, out_path):
    """The owner closed the Issue as completed: write a conclusion unless there is nothing new to conclude."""
    thread = json.loads(Path(thread_path).read_text(encoding="utf-8"))
    owner = os.environ["OWNER"]
    comments = list(thread_comments(thread, owner))
    if end_text(latest_mine(thread, owner)) is not None:
        print(f"Latest comment is /{END}, the conclude job handles it")
        return
    last_concl = max((i for i, (login, c) in enumerate(comments) if is_bot(login) and CONCLUSION_MARK in c["body"]),
                     default=-1)
    if not any(not is_bot(login) and end_text(c["body"]) != "" for login, c in comments[last_concl + 1:]):
        print("No comment of mine since the last conclusion, nothing to conclude")
        return
    write_conclusion(thread, owner, close_comment(thread, owner) or converge_answer(thread, owner), out_path)


def extract_path(body):
    m = MARKER.search(body or "")
    if not m or ".." in m.group(1):
        raise ValueError("no valid file marker in Issue body")
    return m.group(1)


def to_kst(iso):
    return datetime.fromisoformat(iso.replace("Z", "+00:00")).astimezone(KST)


def archive_text(existing, thread, owner):
    """Replace (or add) the conclusion and discussion sections, so closing twice stays idempotent.
    The latest /end conclusion comment becomes '## 결론' above the discussion and is not repeated in it."""
    head = re.split(rf"\n(?:{CONCLUSION_HEADER}|{ARCHIVE_HEADER})\n", existing, maxsplit=1)[0].rstrip("\n")
    comments = list(thread_comments(thread, owner))
    conclusion = next((c for login, c in reversed(comments) if is_bot(login) and CONCLUSION_MARK in c["body"]), None)
    out = [head, ""]
    if conclusion:
        out += [conclusion["body"].strip(), ""]
    out += [ARCHIVE_HEADER, "", f"> 원본 Issue: {thread['url']}"]
    if thread.get("closedAt"):  # completion (or skip) date, read by card.py for the stats and the index
        prefix = DONE_PREFIX if thread.get("stateReason") in (None, "", "COMPLETED") else SKIP_PREFIX
        out += [">", f"> {prefix}{to_kst(thread['closedAt']):%Y-%m-%d}"]
    out.append("")
    for login, c in comments:
        if c is conclusion or (not is_bot(login) and end_text(c["body"]) == ""):  # bare /end is not a turn
            continue
        who = "AI" if is_bot(login) else login
        out += [f"### {who} · {to_kst(c['createdAt']):%Y-%m-%d %H:%M}", "", c["body"].strip(), ""]
    return "\n".join(out)


def cmd_archive(thread_path):
    thread = json.loads(Path(thread_path).read_text(encoding="utf-8"))
    rel = extract_path(thread["body"])
    path = ROOT / rel
    if not path.is_file():
        sys.exit(f"Topic file not found: {rel}")
    path.write_text(archive_text(path.read_text(encoding="utf-8"), thread, os.environ["OWNER"]), encoding="utf-8")
    print(f"Archived discussion into {rel}")


def stale_topics(issues, owner, days, now):
    """Open topic Issues (`gh issue list --json number,createdAt,stateReason,comments`) with no comment of mine
    `days` or more KST dates after they opened. One I reopened is kept: I brought it back on purpose."""
    if not days:
        return []
    return [i["number"] for i in issues
            if i.get("stateReason") != "REOPENED"
            and not any((c.get("author") or {}).get("login") == owner for c in i.get("comments", []))
            and (now.date() - to_kst(i["createdAt"]).date()).days >= days]


def cmd_stale(issues_path):
    try:
        days = load_skip_days(load_config())
    except ValueError as e:
        sys.exit(str(e))
    issues = json.loads(Path(issues_path).read_text(encoding="utf-8"))
    for n in stale_topics(issues, os.environ["OWNER"], days, datetime.now(KST)):
        print(n)


if __name__ == "__main__":
    cmds = {"topic": cmd_topic, "request": cmd_request, "reply": cmd_reply, "conclude": cmd_conclude,
            "closed": cmd_closed, "archive": cmd_archive, "stale": cmd_stale}
    if len(sys.argv) < 2 or sys.argv[1] not in cmds:
        sys.exit(__doc__)
    cmds[sys.argv[1]](*sys.argv[2:])
