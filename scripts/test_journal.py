"""Plain-assert self-check for journal.py. Run: python scripts/test_journal.py"""
import json
import random
import re
import tempfile
import xml.etree.ElementTree as ET
from pathlib import Path

import journal
import loading_art

CATS = ["database", "distributed-systems", "network", "testing"]
VALID = {
    "title": "캐시 무효화는\n언제 포기해야 하는가?",
    "labels": ["distributed-systems", "database"],
    "difficulty": "중급",
    "background": "배경",
    "situation": "상황",
    "constraints": ["트래픽: 평소의 8배", "지연: p99 500ms"],
    "options": ["선택지 1", "선택지 2"],
    "terms": ["멱등성(idempotency): 여러 번 해도 결과가 같음", "콜론 없는 용어"],
    "perspectives": ["관점 1", "관점 2", "관점 3"],  # 중급: exactly 3
    "slug": "When Cache Invalidation?",
}


def raises(fn, *args):
    try:
        fn(*args)
    except ValueError:
        return True
    return False


def parse(obj_or_text, primary="distributed-systems", difficulty="중급"):
    text = obj_or_text if isinstance(obj_or_text, str) else json.dumps(obj_or_text, ensure_ascii=False)
    return journal.parse_topic(text, primary, CATS, difficulty)


def test_parse_topic():
    t = parse("```json\n" + json.dumps(VALID, ensure_ascii=False) + "\n```")
    assert t["title"] == "캐시 무효화는 언제 포기해야 하는가?"  # newline flattened
    assert t["labels"] == ["distributed-systems", "database"]
    # models without a JSON mode may wrap the object in prose
    assert parse("다음은 주제입니다:\n" + json.dumps(VALID, ensure_ascii=False) + "\n도움이 되길!")["slug"]
    assert raises(parse, "not json")
    assert raises(parse, "} {")
    assert raises(parse, "[]")
    for field in journal.FIELDS:
        assert raises(parse, {k: v for k, v in VALID.items() if k != field})
    assert raises(parse, {**VALID, "perspectives": ["only one"]})
    assert raises(parse, {**VALID, "constraints": ["a"]})
    assert parse({**VALID, "constraints": ["a", "b", "c", "d"]})["constraints"] == ["a", "b", "c"]  # surplus cut
    assert raises(parse, {**VALID, "perspectives": ["a", "b"]})  # 중급 needs 3
    assert raises(parse, {**VALID, "options": ["a", " "]})
    assert raises(parse, {**VALID, "terms": ["a"] * 5})
    assert raises(parse, {**VALID, "terms": "a: b"})
    assert raises(parse, {**VALID, "difficulty": "어려움"})
    easy = parse({**VALID, "difficulty": "고급"}, difficulty="초급")
    assert easy["difficulty"] == "초급"  # what was asked for, whatever the model wrote
    assert easy["perspectives"] == ["관점 1", "관점 2"] and len(easy["options"]) == 2
    assert raises(parse, VALID, "distributed-systems", "고급")  # 고급 needs 3 constraints and 3 options
    assert parse({**VALID, "constraints": ["a", "b", "c"], "options": ["x", "y", "z"]}, difficulty="고급")
    assert journal.count_text("초급") == "제약 2개, 선택지 2개, 관점 2개"
    assert journal.count_text("중급") == "제약 2~3개, 선택지 2~3개, 관점 3개"
    assert raises(parse, {**VALID, "situation": "  "})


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
    md = journal.render(t, "2026-12-08", "cloudflare/@cf/openai/gpt-oss-120b")
    assert md.startswith("---\ndate: 2026-12-08\n")
    assert "category: distributed-systems\nlabels: [distributed-systems, database]\n" in md
    assert 'model: "cloudflare/@cf/openai/gpt-oss-120b"\n' in md
    shield = "https://img.shields.io/badge/"
    assert (f"![분야: distributed-systems · database]"
            f"({shield}%EB%B6%84%EC%95%BC-distributed--systems%20%C2%B7%20database-1D76DB?style=flat-square)\n\n"
            f"![난이도: 중급]({shield}%EB%82%9C%EC%9D%B4%EB%8F%84-%EC%A4%91%EA%B8%89-yellow?style=flat-square)\n\n") in md
    assert journal.badge("a", "x_y z", "red").endswith("/a-x__y%20z-red?style=flat-square)")
    assert "# 캐시 무효화는 언제 포기해야 하는가?" in md
    assert "- 관점 2" in md
    order = ["## 고민 배경", "## 실무 맥락", "## 비교할 선택지", "## 핵심 용어", "## 생각해 볼 관점", "## 첫 댓글"]
    assert [md.index(h) for h in order] == sorted(md.index(h) for h in order)
    assert "## 실무 맥락\n\n상황\n\n- 트래픽: 평소의 8배\n- 지연: p99 500ms\n" in md
    assert "- **멱등성(idempotency)**: 여러 번 해도 결과가 같음\n- 콜론 없는 용어\n" in md
    body = journal.issue_body(md, "topics/2026/12/2026-12-08-x.md", "gemini/gemini-3.8-flash")
    assert not body.startswith("---")
    assert "> 지금 직관으로 고른다면 위 '비교할 선택지' 중 무엇인가?" in md
    assert "```\n나는 ___를 고르겠다.\n이유: ___\n단, ___라면 다르게 고를 것 같다.\n```\n" in md
    assert "확신도" not in md and "확신도" not in body  # nobody is asked to rate confidence
    sig = "다르게 고를 것 같다.\n```\n\n<sub>— `gemini/gemini-3.8-flash`</sub>\n\n---\n\n<details>\n<summary>"
    assert sig in body  # signature right under the topic, blank line before the divider
    # the guidance repeated in every Issue is folded: blank lines inside <details> so its Markdown renders
    assert "</summary>\n\n**진행 방법**\n" in body and "`/hint`" in body
    assert body.index("**진행 방법**") < body.index("\n\n</details>\n\n<!-- file: ") and "## 첫 댓글" not in body.split("<details>")[1]
    assert journal.extract_path(body) == "topics/2026/12/2026-12-08-x.md"
    # the reply reads the options and numbers back from the Issue body, also when GitHub stored it with CRLF
    for b in (body, body.replace("\n", "\r\n")):
        assert journal.topic_bullets({"body": b}, "비교할 선택지") == ["선택지 1", "선택지 2"]
        assert journal.topic_bullets({"body": b}, "실무 맥락") == ["트래픽: 평소의 8배", "지연: p99 500ms"]
    assert journal.topic_bullets(THREAD, "비교할 선택지") == []  # an older body without the section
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


def test_build_messages_and_copilot_prompt():
    m = journal.build_messages(THREAD, "me")
    assert [x["role"] for x in m] == ["user", "assistant", "user"]
    first = m[0]["content"]
    assert "topic body" in first and "first" in first and "<!--" not in first
    assert all("spam" not in x["content"] for x in m)
    prompt = journal.copilot_prompt("SYSTEM RULES", m)
    assert prompt.startswith("SYSTEM RULES")
    assert prompt.rstrip().endswith("[사용자]\nsecond")
    assert "[AI]\ncounter" in prompt


def test_schedule():
    assert journal.load_schedule({}) == (list(journal.WEEKDAYS), 0)  # defaults: every day, no limit
    assert journal.load_schedule({"topic_days": ["mon", "fri"], "max_open_topics": 3}) == (["mon", "fri"], 3)
    for bad in ([], ["mon", "mon"], ["monday"], "mon", [1]):
        assert raises(journal.load_schedule, {"topic_days": bad}), bad
    for bad in (-1, 1.5, "3", True, None):
        assert raises(journal.load_schedule, {"max_open_topics": bad}), bad
    journal.load_schedule(json.loads((journal.ROOT / "config.json").read_text(encoding="utf-8")))

    wed = journal.datetime(2026, 12, 9, 8, tzinfo=journal.KST)
    weekdays = ["mon", "tue", "wed", "thu", "fri"]
    assert journal.skip_reason(weekdays, 3, wed, False, 2) is None
    assert "already exists" in journal.skip_reason(weekdays, 3, wed, True, 0)
    assert "sat is not in topic_days" in journal.skip_reason(weekdays, 3, wed.replace(day=12), False, 0)
    assert "3 topics are open" in journal.skip_reason(weekdays, 3, wed, False, 3)
    assert journal.skip_reason(weekdays, 0, wed, False, 99) is None  # 0 = no limit
    assert journal.skip_reason(weekdays, 3, wed, False, None) is None  # count unknown: don't block


def test_stale_topics():
    def issue(n, created, logins=(), reason=""):
        return {"number": n, "createdAt": created, "stateReason": reason,
                "comments": [{"author": {"login": x}, "body": "x"} for x in logins]}

    now = journal.datetime(2026, 12, 13, 7, 17, tzinfo=journal.KST)  # the scheduled run
    issues = [issue(5, "2026-12-10T11:00:40Z"),                     # 12-10 20:00 KST: 3 days, skipped
              issue(6, "2026-12-10T15:30:00Z"),                     # 12-11 00:30 KST: 2 days (3 by the UTC date)
              issue(7, "2026-12-01T00:00:00Z", ["me"]),              # a comment of mine, even a bare /hint: kept
              issue(8, "2026-12-01T00:00:00Z", ["stranger", "github-actions"]),  # nobody else's counts
              issue(9, "2026-12-01T00:00:00Z", reason="REOPENED")]  # brought back on purpose: kept
    assert journal.stale_topics(issues, "me", 3, now) == [5, 8]
    assert journal.stale_topics(issues, "me", 4, now) == [8]
    assert journal.stale_topics(issues, "me", 0, now) == []  # 0 = never
    assert journal.load_skip_days({}) == 0 and journal.load_skip_days({"skip_after_days": 3}) == 3
    for bad in (-1, 1.5, "3", True, None):
        assert raises(journal.load_skip_days, {"skip_after_days": bad}), bad
    journal.load_skip_days(json.loads((journal.ROOT / "config.json").read_text(encoding="utf-8")))


def test_parse_request():
    form = ("### 분야\n\ndatabase\n\n### 난이도\n\n고급\n\n### 키워드\n\n  낙관적   락 \n")
    assert journal.parse_request(form) == {"category": "database", "difficulty": "고급", "keyword": "낙관적 락"}
    empty = "### 분야\r\n\r\n자동(순환)\r\n\r\n### 난이도\r\n\r\nconfig\r\n\r\n### 키워드\r\n\r\n_No response_\r\n"
    assert journal.parse_request(empty) == {"category": "", "difficulty": "config", "keyword": ""}
    assert journal.parse_request(None) == {"category": "", "difficulty": "", "keyword": ""}
    # a multi-line value cannot break out of GITHUB_OUTPUT
    assert "\n" not in journal.parse_request("### 키워드\n\na\nevil=1\n")["keyword"]


def test_request_template_matches_config():
    template = (journal.ROOT / ".github" / "ISSUE_TEMPLATE" / "topic-request.yml").read_text(encoding="utf-8")
    block = template.split("label: 분야", 1)[1].split("default:", 1)[0]
    options = [line.strip()[2:] for line in block.splitlines() if line.strip().startswith("- ")]
    cfg = json.loads((journal.ROOT / "config.json").read_text(encoding="utf-8"))
    assert options == [journal.AUTO_CATEGORY, *cfg["categories"]], "update topic-request.yml after changing categories"
    assert all(f"label: {label}" in template for label in journal.REQUEST_FIELDS)


def test_profile():
    assert journal.load_profile({}) == (0, [])
    assert journal.load_profile({"experience_years": 2, "stack": [" Java ", "Kafka"]}) == (2, ["Java", "Kafka"])
    for bad in ({"experience_years": -1}, {"experience_years": True}, {"experience_years": "1"},
                {"stack": "Java"}, {"stack": ["Java", " "]}):
        assert raises(journal.load_profile, bad), bad
    student = journal.with_profile("시스템\n", {"experience_years": 0, "stack": ["Java", "Redis"]})
    assert student == ("시스템\n\n## 사용자\n\n- 경력: 0년차 (학생·취업 준비, 실무 운영 경험은 적음)\n"
                       "- 주 스택: Java, Redis\n\n설명 깊이, 용어, 예시는 이 경력과 스택에 맞춘다.\n")
    senior = journal.with_profile("s", {"experience_years": 3})
    assert "- 경력: 3년차 백엔드 개발자\n\n" in senior and "주 스택" not in senior  # no stack line when empty
    real = json.loads((journal.ROOT / "config.json").read_text(encoding="utf-8"))
    journal.load_profile(real)  # shipped config stays valid


def test_topic_prompt_describes_every_category():
    prompt = (journal.PROMPTS / "topic-generator.md").read_text(encoding="utf-8")
    cfg = json.loads((journal.ROOT / "config.json").read_text(encoding="utf-8"))
    missing = [c for c in cfg["categories"] if f"- `{c}`:" not in prompt]
    assert not missing, f"describe {missing} under '## 분야' in prompts/topic-generator.md"


def test_commands():
    cmds = journal.load_commands()
    assert set(cmds) >= {"hint", "deeper", "example", "interview"}
    assert all(text.startswith("# ") for text in cmds.values())  # first line is the help text
    assert journal.split_command("/hint 막혔어요", cmds) == ("hint", "막혔어요")
    assert journal.split_command("  /deeper\n", cmds) == ("deeper", "")
    assert journal.split_command("/api 설계는 이렇게", cmds) == (None, "/api 설계는 이렇게")  # unknown: plain text
    assert journal.split_command("/hinting", cmds)[0] is None
    assert journal.split_command("생각: /hint", cmds)[0] is None  # only at the start

    thread = {**THREAD, "comments": THREAD["comments"] + [
        {"author": {"login": "github-actions"}, "body": "q2", "createdAt": "2026-12-08T00:04:00Z"},
        {"author": {"login": "me"}, "body": "/example", "createdAt": "2026-12-08T00:05:00Z"},
    ]}
    m = journal.build_messages(thread, "me", cmds)
    assert m[-1] == {"role": "user", "content": "(추가 의견 없음)"}
    system = journal.reply_system(thread, "me", cmds)
    assert "## 이번 답글 지시 (/example)" in system and cmds["example"] in system
    plain = journal.reply_system(THREAD, "me", cmds)
    assert "이번 답글 지시" not in plain
    help_line = journal.command_help()
    assert "`/hint` 실마리 하나만" in help_line


def test_signature_never_mentions():
    assert "`cloudflare/@cf/openai/gpt-oss-120b`" in journal.signature("cloudflare/@cf/openai/gpt-oss-120b")


def test_archive_idempotent():
    once = journal.archive_text("# Topic\n", THREAD, "me")
    assert "## 토론 기록" in once and "### AI · 2026-12-08 09:02" in once
    assert "spam" not in once
    assert "완료:" not in once  # no closedAt, no completion line
    assert journal.archive_text(once, THREAD, "me") == once


def test_archive_completion_date():
    # closed at 16:00 UTC = 01:00 KST next day
    closed = journal.archive_text("# Topic\n", {**THREAD, "closedAt": "2026-12-08T16:00:00Z"}, "me")
    assert "> 원본 Issue: https://github.com/o/r/issues/1\n>\n> 완료: 2026-12-09\n" in closed
    reclosed = journal.archive_text(closed, {**THREAD, "closedAt": "2026-12-20T01:00:00Z"}, "me")
    assert "> 완료: 2026-12-20" in reclosed and "2026-12-09" not in reclosed
    # closed as not planned: a skip line instead; reopened and closed as completed: done again
    skipped = journal.archive_text("# Topic\n", {**THREAD, "closedAt": "2026-12-08T10:00:00Z",
                                                 "stateReason": "NOT_PLANNED"}, "me")
    assert "> 건너뜀: 2026-12-08\n" in skipped and "완료:" not in skipped
    done = journal.archive_text(skipped, {**THREAD, "closedAt": "2026-12-09T10:00:00Z", "stateReason": "COMPLETED"}, "me")
    assert "> 완료: 2026-12-09\n" in done and "건너뜀" not in done


PROVIDERS = [
    {"name": "a", "url": "https://a.example/v1/chat/completions", "key_env": "KEY_A", "model": "m1"},
    {"name": "b", "type": "copilot-cli", "key_env": "KEY_B", "model": "auto"},
    {"name": "c", "url": "https://c.example/{ACCOUNT}/chat", "key_env": "KEY_C", "model": "m3"},
]


def test_provider_order_and_mode():
    load = lambda **extra: journal.load_providers({"providers": PROVIDERS, **extra})
    assert load() == (PROVIDERS, "fallback")  # no order: array order, default mode
    ps, mode = load(provider_order=["c", "a"], provider_mode="single")
    assert [p["name"] for p in ps] == ["c", "a"] and mode == "single"  # b left out = not used
    for bad in ([], ["a", "a"], ["a", "zzz"], "a", [1], None):
        assert raises(lambda: load(provider_order=bad)), bad
    assert raises(lambda: load(provider_mode="rotation"))
    assert raises(journal.load_providers, {"providers": [PROVIDERS[0], PROVIDERS[0]]})  # duplicate names
    cfg = json.loads((journal.ROOT / "config.json").read_text(encoding="utf-8"))
    ps, mode = journal.load_providers(cfg)
    assert ps[0]["name"] == "copilot" and mode == "fallback"  # shipped default


def test_pick_difficulty():
    cfg = {"difficulty": "중급"}
    assert journal.pick_difficulty(cfg, None) == "중급"
    assert journal.pick_difficulty(cfg, "") == "중급"  # scheduled run
    assert journal.pick_difficulty(cfg, "config") == "중급"
    assert journal.pick_difficulty(cfg, " 고급 ") == "고급"  # manual input wins
    assert raises(journal.pick_difficulty, cfg, "어려움")
    assert raises(journal.pick_difficulty, {"difficulty": "hard"}, "")
    assert raises(journal.pick_difficulty, {}, "")
    journal.pick_difficulty(json.loads((journal.ROOT / "config.json").read_text(encoding="utf-8")), "")


def test_load_providers():
    assert journal.load_providers({"providers": PROVIDERS})[0] == PROVIDERS
    bad_entries = [
        {"name": "x", "key_env": "K", "model": "m"},                          # openai without url
        {"name": "x", "url": "http://x", "key_env": "K", "model": "m"},       # not https
        {"name": "x", "url": "https://x", "key_env": "bad-name", "model": "m"},
        {"name": "x", "url": "https://x", "key_env": "K", "model": ""},
        {"name": "x", "type": "unknown", "key_env": "K", "model": "m"},
        "not an object",
    ]
    for bad in bad_entries:
        assert raises(journal.load_providers, {"providers": [bad]}), bad
    assert raises(journal.load_providers, {"providers": []})
    journal.load_providers(json.loads((journal.ROOT / "config.json").read_text(encoding="utf-8")))


def test_resolve_url():
    assert journal.resolve_url("https://x/{ACCOUNT}/y", {"ACCOUNT": "abc"}) == "https://x/abc/y"
    assert journal.resolve_url("https://x/y", {}) == "https://x/y"
    try:
        journal.resolve_url("https://x/{ACCOUNT}/y", {"ACCOUNT": " "})
        assert False, "missing placeholder must fail"
    except journal.ProviderError:
        pass


def with_fakes(env, openai, copilot, fn):
    """Run fn with patched environment and provider calls, restoring everything afterwards."""
    saved_env = {k: journal.os.environ.get(k) for k in ("KEY_A", "KEY_B", "KEY_C", "ACCOUNT")}
    saved = journal.call_openai, journal.call_copilot
    try:
        for k in saved_env:
            journal.os.environ.pop(k, None)
        journal.os.environ.update(env)
        journal.call_openai, journal.call_copilot = openai, copilot
        return fn()
    finally:
        journal.call_openai, journal.call_copilot = saved
        for k, v in saved_env.items():
            if v is None:
                journal.os.environ.pop(k, None)
            else:
                journal.os.environ[k] = v


def fail(msg):
    def call(p, key, system, messages):
        raise journal.ProviderError(msg)
    return call


def answer(text):
    return lambda p, key, system, messages: f"{text}:{key}"


def test_chat_fallback():
    chat = lambda: journal.chat("sys", [{"role": "user", "content": "q"}], PROVIDERS)
    # first provider answers
    assert with_fakes({"KEY_A": "ka"}, answer("A"), fail("x"), chat) == ("A:ka", "a/m1")
    # no key for a -> skipped; copilot b answers
    assert with_fakes({"KEY_B": "kb"}, fail("x"), answer("B"), chat) == ("B:kb", "b/auto")
    # a fails, b fails, c answers
    seen = []

    def openai(p, key, system, messages):
        seen.append(p["name"])
        if p["name"] == "a":
            raise journal.ProviderError("HTTP 503")
        return "C"
    env = {"KEY_A": "ka", "KEY_B": "kb", "KEY_C": "kc"}
    assert with_fakes(env, openai, fail("exit 1"), chat) == ("C", "c/m3")
    assert seen == ["a", "c"]
    # everyone fails -> SystemExit listing each provider, without leaking keys
    try:
        with_fakes(env, fail("HTTP 429"), fail("timed out"), chat)
        assert False, "must exit"
    except SystemExit as e:
        msg = str(e)
        assert "a: HTTP 429" in msg and "b: timed out" in msg and "c: HTTP 429" in msg
        assert "ka" not in msg and "kc" not in msg
    # no keys at all -> all skipped
    try:
        with_fakes({}, answer("A"), answer("B"), chat)
        assert False, "must exit"
    except SystemExit as e:
        assert str(e).count("skipped") == 3


def test_chat_single_mode():
    single = lambda: journal.chat("sys", [{"role": "user", "content": "q"}], PROVIDERS, "single")
    env = {"KEY_A": "ka", "KEY_B": "kb", "KEY_C": "kc"}
    assert with_fakes(env, answer("A"), answer("B"), single) == ("A:ka", "a/m1")
    seen = []

    def openai(p, key, system, messages):
        seen.append(p["name"])
        raise journal.ProviderError("HTTP 503")
    try:
        with_fakes(env, openai, answer("B"), single)
        assert False, "single mode must not fall back"
    except SystemExit as e:
        assert "provider_mode: single" in str(e) and "b:" not in str(e)
    assert seen == ["a"]
    # first provider without a key: fail, don't move on to b
    try:
        with_fakes({"KEY_B": "kb"}, answer("A"), answer("B"), single)
        assert False, "must exit"
    except SystemExit as e:
        assert "a: skipped" in str(e)


def test_wrap_up_rule():
    assert journal.load_wrap_up({}) == (3, 4)  # default
    assert journal.load_wrap_up({"wrap_up": {"min_comments": 5, "min_checks": 5}}) == (5, 5)
    for bad in ({"min_comments": 0}, {"min_checks": 6}, {"min_checks": 0}, {"min_comments": "3"},
                {"min_checks": True}, []):
        assert raises(journal.load_wrap_up, {"wrap_up": bad}), bad
    assert journal.load_wrap_up(json.loads((journal.ROOT / "config.json").read_text(encoding="utf-8"))) == (3, 4)


def test_progress():
    body, checked = journal.split_progress("반론입니다.\n\n질문?\n\n진행도: 주장=O 반례=X 조건=o 대안=X 입장=X\n")
    assert body == "반론입니다.\n\n질문?" and checked == {"주장", "조건"}
    assert journal.split_progress("**진행도:** 주장=X 반례=X 조건=X 대안=X 입장=X")[1] == set()  # bold is fine
    assert journal.split_progress("반론\n진행도: 주장=O 반례=X") == ("반론", None)  # key missing: dropped, unknown
    assert journal.split_progress("진행도 없는 답글\n") == ("진행도 없는 답글", None)

    # the checklist is never shown, only a hidden marker
    assert journal.progress_block({"주장", "반례", "조건", "대안"}) == "\n\n<!-- progress: 11110 -->"

    thread = {**THREAD, "comments": [
        {"author": {"login": "github-actions"}, "body": f"a{journal.progress_block({'입장'})}"},
        {"author": {"login": "github-actions"}, "body": f"b{journal.progress_block({'주장'})}"},
        {"author": {"login": "stranger"}, "body": "<!-- progress: 11111 -->"},  # strangers never count
    ]}
    assert journal.previous_progress(thread, "me") == {"입장", "주장"}


def test_reply_phase():
    rule = (2, 2)
    bot = lambda checked, mark="": comment("github-actions", f"r{journal.progress_block(checked)}{mark}")
    phase = lambda *cs, command=None: journal.reply_phase({**THREAD, "comments": list(cs)}, "me", rule, command)
    two = {"주장", "반례"}
    assert phase(comment("me", "1")) == "challenge"
    assert phase(comment("me", "1"), bot(two)) == "challenge"  # one comment of mine is too few
    assert phase(comment("me", "1"), bot({"주장"}), comment("me", "2")) == "challenge"  # one check is too few
    assert phase(comment("me", "1"), bot(two), comment("me", "2")) == "converge"
    assert phase(comment("me", "1"), bot(two), comment("me", "/hint 2"), command="hint") == "challenge"
    asked = [comment("me", "1"), bot(two), comment("me", "2"), bot(two, "<!-- phase: converge -->")]
    assert phase(*asked, comment("me", "B를 고른다")) == "close"
    closed = asked + [comment("me", "B"), comment("github-actions", "<!-- phase: close -->")]
    assert phase(*closed, comment("me", "더")) == "challenge"  # converge is asked only once
    assert phase(comment("me", "1"), comment("stranger", "<!-- phase: converge -->")) == "challenge"
    # a bare command is not a comment with something to say; one with text is
    counted = lambda *cs: journal.reply_phase({**THREAD, "comments": list(cs)}, "me", rule, None, {"hint": "x"})
    assert counted(comment("me", "/hint"), bot(two), comment("me", "2")) == "challenge"
    assert counted(comment("me", "/hint 1"), bot(two), comment("me", "2")) == "converge"


def test_pick_target():
    def pick(*bots):  # bot replies as (met items, aimed item)
        cs = [comment("github-actions", journal.progress_block(met) + (f"<!-- target: {t} -->" if t else ""))
              for met, t in bots]
        return journal.pick_target({**THREAD, "comments": [comment("me", "1"), *cs]}, "me")

    assert pick() == ("주장", ["주장", "반례", "조건", "대안"])
    assert pick(({"주장"}, None))[0] == "반례"
    # 반례 stays unmet: the next reply moves on to 조건 instead of a 4th 반례 in a row, then comes back
    assert pick(({"주장"}, "반례"))[0] == "조건"
    assert pick(({"주장"}, "반례"), ({"주장"}, "조건"))[0] == "반례"
    assert pick(({"주장", "조건", "대안"}, "반례"))[0] == "반례"  # the only one left
    assert pick(({"주장", "반례", "조건", "대안"}, "반례")) == (None, [])
    assert journal.reply_tone({}) == journal.reply_tone({"reply_tone": "존댓말"})  # default
    assert "반말(~해, ~야)" in journal.reply_tone({"reply_tone": "반말"})
    assert raises(journal.reply_tone, {"reply_tone": "사투리"})
    journal.reply_tone(json.loads((journal.ROOT / "config.json").read_text(encoding="utf-8")))


def test_converge_answer():
    asked = [comment("me", "1"), comment("github-actions", f"q\n\n{journal.CONVERGE_MARK}")]
    close = comment("github-actions", f"{journal.CLOSE_TEXT}\n\n{journal.CLOSE_MARK}")
    answer = lambda *cs: journal.converge_answer({**THREAD, "comments": asked + list(cs)}, "me")
    assert journal.converge_answer({**THREAD, "comments": [comment("me", "1")]}, "me") == ""  # never asked
    assert answer() == ""  # not answered
    assert answer(comment("me", "B를 고른다")) == "B를 고른다"  # closed before the close reply
    assert answer(comment("me", "B"), close) == "B"
    assert answer(comment("me", "B"), close, comment("me", "/end")) == "B"  # bare /end right after it
    assert answer(comment("me", "B"), close, comment("me", "그런데 더")) == ""  # I went on: the AI sums up
    assert answer(comment("me", "/hint"), comment("github-actions", "실마리")) == ""  # a challenge reply came in
    assert answer(comment("me", "B"), comment("me", "C도"), close) == "B\n\nC도"


def test_question_count():
    assert journal.question_count("반론이다.\n\n이 조건에서도 버틸까?") == 1
    assert journal.question_count("A는? B는？") == 2
    assert journal.question_count("`WHERE id = ?`\n```sql\nSELECT ? FROM t\n```\n어떻게 볼까?") == 1  # code is not a question


SYSTEMS = []  # system prompts the fake chat() received, for the last run_with_fake_chat call


def run_with_fake_chat(fn, thread, answers):
    """Run cmd_reply/cmd_conclude on a thread with a scripted chat(); returns the output text or None."""
    calls = iter(answers)
    SYSTEMS.clear()
    real, journal.chat = journal.chat, lambda system, *a, **k: (SYSTEMS.append(system), next(calls), "fake/m")[1:]
    old_owner = journal.os.environ.get("OWNER")
    journal.os.environ["OWNER"] = "me"
    try:
        with tempfile.TemporaryDirectory() as d:
            src, out = Path(d) / "thread.json", Path(d) / "out.md"
            src.write_text(json.dumps(thread), encoding="utf-8")
            fn(str(src), str(out))
            return out.read_text(encoding="utf-8") if out.exists() else None
    finally:
        journal.chat = real
        if old_owner is None:
            del journal.os.environ["OWNER"]
        else:
            journal.os.environ["OWNER"] = old_owner


def comment(login, body):
    return {"author": {"login": login}, "body": body, "createdAt": "2026-12-08T00:00:00Z"}


def test_reply_progress_and_end():
    assert journal.end_text("/end") == "" and journal.end_text(" /end  내 결론은 X\n") == "내 결론은 X"
    assert journal.end_text("/endpoint 설계는") is None and journal.end_text("생각 /end") is None
    assert journal.end_text(None) is None
    assert "Close하면 결론을 정리" in journal.command_help() and "`/end`" in journal.command_help()

    rule_line = "반론\n진행도: 주장=O 반례=O 조건=O 대안=X 입장=X"
    earlier = comment("github-actions", "q" + journal.progress_block({"대안"}))
    thread = {**THREAD, "comments": [comment("me", "1"), earlier, comment("me", "2")]}
    out = run_with_fake_chat(journal.cmd_reply, thread, [rule_line])
    assert "## 사용자\n\n- 경력:" in SYSTEMS[0]  # the reply knows my experience and stack
    assert "## 이번 답글이 겨냥할 항목\n\n주장. 아직 채우지 못한 항목은 주장, 반례, 조건이다" in SYSTEMS[0]  # 대안 met
    assert "## 말투\n\n존댓말" in SYSTEMS[0]  # config.json reply_tone
    assert "## 이번 토론의 선택지" not in SYSTEMS[0]  # this body has no options section
    assert out.startswith("반론\n\n<!-- progress: 11110 -->") and "진행도:" not in out  # 3 from AI + 대안 before
    assert "<!-- target: 주장 -->" in out  # what this reply aimed at
    assert "phase" not in out and out.rstrip().endswith("<sub>— `fake/m`</sub>")
    out = run_with_fake_chat(journal.cmd_reply, thread, ["형식을 어긴 답글"])
    assert out.startswith("형식을 어긴 답글") and "progress" not in out  # progress left out, reply still posted

    # more than one question: one retry, then whatever comes back is posted
    many = "반론일까? 그리고?\n진행도: 주장=O 반례=X 조건=X 대안=X 입장=X"
    out = run_with_fake_chat(journal.cmd_reply, thread, [many, "반론.\n\n질문?\n진행도: 주장=O 반례=X 조건=X 대안=X 입장=X"])
    assert out.startswith("반론.\n\n질문?\n") and "물음표가 2개" in SYSTEMS[1]
    assert run_with_fake_chat(journal.cmd_reply, thread, [many, many]).startswith("반론일까? 그리고?")

    # rule (3, 4) met: the converge question, then a fixed wrap-up without the AI, then challenge again
    met = comment("github-actions", "q" + journal.progress_block({"주장", "반례", "조건", "대안"}))
    body = journal.issue_body(journal.render(parse(VALID), "2026-12-08", "m"), "topics/2026/12/2026-12-08-x.md", "m")
    thread = {**THREAD, "body": body, "comments": [comment("me", "1"), comment("me", "2"), met, comment("me", "3")]}
    out = run_with_fake_chat(journal.cmd_reply, thread, ["지금은 무엇을 고르고, 왜 달라졌는가?", "남은 쟁점은 X다."])
    assert "## 이번 답글: 수렴" in SYSTEMS[0] and "확신도" not in SYSTEMS[0]
    assert "AI의 생각을 물었으면" in SYSTEMS[0] and "## AI의 생각을 물을 때" in SYSTEMS[0]  # '너라면?' still answered
    assert ("## 이번 토론의 선택지\n\n- 선택지 1\n- 선택지 2\n\n"
            "실무 맥락 수치: 트래픽: 평소의 8배 · 지연: p99 500ms\n") in SYSTEMS[0]
    assert "모든 문장을 평서문으로" in SYSTEMS[1]  # converge: the AI asks nothing, the code asks the question
    assert out.startswith("남은 쟁점은 X다.") and out.count("?") == 1
    assert "**입장 정리**: 처음 고른 선택지와 지금 고르는 선택지는 '선택지 1', '선택지 2' 중 무엇이고" in out
    assert out.index("**입장 정리**") < out.index("Close with comment")
    assert "<!-- phase: converge -->" in out and "target" not in out
    assert "'비교할 선택지' 중 무엇이고" in journal.converge_question(THREAD)  # an older body without options
    thread["comments"] += [comment("github-actions", out), comment("me", "B를 고른다")]
    out = run_with_fake_chat(journal.cmd_reply, thread, [])  # no AI call
    assert out.startswith(journal.CLOSE_TEXT) and "<!-- phase: close -->" in out and "?" not in out
    thread["comments"] += [comment("github-actions", out), comment("me", "하나 더")]
    run_with_fake_chat(journal.cmd_reply, thread, ["반론.\n\n질문?"])
    assert "## 이번 답글: 수렴" not in SYSTEMS[0] and "## 이번 토론의 선택지\n\n- 선택지 1" in SYSTEMS[0]

    ended = {**THREAD, "comments": [comment("me", "1"), comment("me", "/end")]}
    assert run_with_fake_chat(journal.cmd_reply, ended, []) is None  # the conclude job handles /end
    assert run_with_fake_chat(journal.cmd_conclude, thread, []) is None  # latest comment is not /end


def test_loading():
    # A loading comment left by a cancelled run is not an AI turn
    loading = comment("github-actions", journal.loading_body("reply"))
    assert journal.build_messages({**THREAD, "comments": THREAD["comments"] + [loading]}, "me") == \
        journal.build_messages(THREAD, "me")

    # CHECK=1 stops before chat() (no answers scripted: calling it would raise) and reports the loading text
    keys = ("CHECK", "GITHUB_OUTPUT", "RUNNER_TEMP")
    old = {k: journal.os.environ.get(k) for k in keys}
    with tempfile.TemporaryDirectory() as d:
        out = Path(d) / "github_output"
        journal.os.environ.update(CHECK="1", GITHUB_OUTPUT=str(out), RUNNER_TEMP=d)
        try:
            ended = {**THREAD, "comments": [comment("me", "1"), comment("me", "/end")]}
            assert run_with_fake_chat(journal.cmd_reply, ended, []) is None and not out.exists()  # no work, no loading
            assert run_with_fake_chat(journal.cmd_reply, THREAD, []) is None  # wrote no reply
            assert out.read_text(encoding="utf-8") == f"loading={Path(d) / 'loading.md'}\n"
            text = (Path(d) / "loading.md").read_text(encoding="utf-8")
            assert text.startswith(journal.LOADING_MARK) and "반론을 준비하는 중" in text and "assets/loading/" in text
            assert run_with_fake_chat(journal.cmd_conclude, ended, []) is None
            assert "결론을 정리하는 중" in (Path(d) / "loading.md").read_text(encoding="utf-8")
        finally:
            for k, v in old.items():
                if v is None:
                    journal.os.environ.pop(k, None)
                else:
                    journal.os.environ[k] = v

    # Every art is well-formed SVG of the same size (comments do not jump), with a title and frames that switch on
    titles = {}
    for path in journal.LOADING_ART.glob("*.svg"):
        svg = ET.parse(path).getroot()
        assert svg.tag == "{http://www.w3.org/2000/svg}svg" and (svg.get("width"), svg.get("height")) == ("256", "178")
        assert "@keyframes" in svg.find("{*}style").text, path
        assert len([t for t in svg.iter("{http://www.w3.org/2000/svg}text") if "f " in t.get("class", "")]) >= 2
        titles[path.name] = svg.find("{*}title").text
    assert len(titles) == 8 and all(titles.values())
    # A loading comment shows one of them, with its title as alt text
    for _ in range(30):
        name, alt = re.search(r'assets/loading/([a-z]+\.svg)" width="256" alt="([^"]+)"',
                              journal.loading_body("topic")).groups()
        assert titles[name] == alt

    # The committed SVGs are what loading_art.py draws (edit the code, not the SVG)
    assert sorted(f"{n}.svg" for n in loading_art.ARTS) == sorted(titles)
    for name, make in loading_art.ARTS.items():
        assert (journal.LOADING_ART / f"{name}.svg").read_text(encoding="utf-8") == loading_art.render(*make()), name
    # Noise that changes every cell every frame is grouped by frame: one keyframe per frame
    rnd = random.Random(1)
    frames = []
    for _ in range(6):
        g = loading_art.grid()
        for r in range(5):
            loading_art.put(g, r, 0, "".join(rnd.choice(".:*#") for _ in range(20)), rnd.choice("as"))
        frames.append(g)
    svg = loading_art.render("noise", "noise", frames, 1, cols=20, rows=5)
    assert ET.fromstring(svg).find("{*}title").text == "noise" and svg.count("@keyframes") == 6


CONCLUSION ={"conclusion": "캐시는 정합성 요구가 약한 읽기에만 쓴다.", "choice": "선택지 1", "reasons": ["읽기 비율이 높다"],
              "corrections": [], "conditions": ["쓰기가 잦으면 틀린다"], "changes": "", "to_study": ["Outbox 패턴"],
              "supplement": ["캐시 스탬피드는?"]}


def test_conclusion():
    assert journal.parse_conclusion(json.dumps(CONCLUSION), "") == CONCLUSION
    no_study = {k: v for k, v in CONCLUSION.items() if k != "to_study"}
    for bad in ({**CONCLUSION, "reasons": "x"}, {**CONCLUSION, "supplement": [""]}, {**CONCLUSION, "changes": None},
                {**CONCLUSION, "conclusion": " "}, no_study, {**CONCLUSION, "corrections": "x"},
                {**CONCLUSION, "corrections": [1]}, {k: v for k, v in CONCLUSION.items() if k != "choice"}):
        assert raises(journal.parse_conclusion, json.dumps(bad), ""), bad
    assert journal.parse_conclusion(json.dumps({**CONCLUSION, "conclusion": ""}), "내 결론")  # mine fills it
    no_fix = {k: v for k, v in CONCLUSION.items() if k != "corrections"}
    assert journal.parse_conclusion(json.dumps(no_fix), "")["corrections"] == []  # left out: nothing to correct

    ai = journal.render_conclusion(CONCLUSION, "", "fake/m")
    assert ai.startswith("## 결론\n\n캐시는 정합성 요구가 약한 읽기에만 쓴다.\n\n**고른 선택지**: 선택지 1\n\n"
                         "**근거**\n\n- 읽기 비율이 높다\n\n**적용 조건과 한계**")
    assert "**고른 선택지**: 고르지 않음\n" in journal.render_conclusion({**CONCLUSION, "choice": " "}, "", "m")
    assert "사실 확인" not in ai  # nothing to correct: no block, not '없음'
    fixed = journal.render_conclusion({**CONCLUSION, "corrections": ["'WebFlux에서는 JPA를 못 쓴다' →  별도 스레드에서는 쓸 수 있다"]},
                                      "", "m")
    assert ("**근거**\n\n- 읽기 비율이 높다\n\n**AI 사실 확인**\n\n"
            "- 'WebFlux에서는 JPA를 못 쓴다' → 별도 스레드에서는 쓸 수 있다\n\n**적용 조건과 한계**") in fixed
    assert "**처음과 달라진 점**\n\n토론에서 다루지 않음" in ai and "AI가 토론에서 정리" in ai
    assert "확신도" not in ai and "**다음에 공부할 것**\n\n- Outbox 패턴" in ai
    assert "**다음에 공부할 것**\n\n- 없음" in journal.render_conclusion({**CONCLUSION, "to_study": []}, "", "m")
    assert ai.rstrip().endswith(journal.CONCLUSION_MARK)
    mine = journal.render_conclusion({**CONCLUSION, "conclusion": "무시됨", "reasons": []}, "나는 *쓰기 비율*로 정한다", "m")
    assert mine.startswith("## 결론\n\n나는 *쓰기 비율*로 정한다\n") and "무시됨" not in mine  # verbatim
    assert "**근거**\n\n- 토론에서 다루지 않음" in mine and "직접 작성" in mine

    thread = {**THREAD, "comments": [comment("me", "A"), comment("github-actions", "q"),
                                     comment("me", "/end 내 결론")]}
    out = run_with_fake_chat(journal.cmd_conclude, thread, ["설명만 하고 JSON 없음", json.dumps(CONCLUSION)])
    assert out.startswith("## 결론\n\n내 결론\n")  # one retry after a broken answer
    assert "## 사용자\n\n- 경력:" in SYSTEMS[0] and "## 사용자가 직접 쓴 결론" in SYSTEMS[0]
    try:
        run_with_fake_chat(journal.cmd_conclude, thread, ["x", "y"])
        assert False, "must exit"
    except SystemExit as e:
        assert "No valid conclusion" in str(e)


def at(c, iso):
    return {**c, "createdAt": iso}


def test_closed():
    closed = lambda comments: {**THREAD, "closedAt": "2026-12-08T10:00:00Z", "comments": comments}
    run = lambda thread, answers=(): run_with_fake_chat(journal.cmd_closed, thread, list(answers))
    ai = json.dumps(CONCLUSION)
    early = "2026-12-08T09:00:00Z"
    assert run(closed([])) is None  # nothing of mine to conclude
    assert run(closed([at(comment("stranger", "x"), early)])) is None
    assert run(closed([at(comment("me", "1"), early), at(comment("me", "/end"), early)])) is None  # conclude job
    out = run(closed([at(comment("me", "1"), early), at(comment("github-actions", "q"), early)]), [ai])
    assert out.startswith("## 결론\n\n캐시는") and "AI가 토론에서 정리" in out
    # Close with comment: the comment right before closedAt is my conclusion
    out = run(closed([at(comment("me", "1"), early), at(comment("me", "나는 X로 본다"), "2026-12-08T09:59:57Z")]), [ai])
    assert out.startswith("## 결론\n\n나는 X로 본다\n") and "직접 작성" in out
    out = run(closed([at(comment("me", "1"), early), at(comment("me", "그냥 댓글"), "2026-12-08T09:59:00Z")]), [ai])
    assert "AI가 토론에서 정리" in out  # a minute before Close: an ordinary comment
    # reopened and closed again: only conclude again when I wrote something after the last conclusion
    concl = at(comment("github-actions", journal.render_conclusion(CONCLUSION, "", "m")), early)
    assert run(closed([at(comment("me", "1"), early), concl])) is None
    assert run(closed([at(comment("me", "1"), early), concl, at(comment("me", "더"), early)]), [ai])
    # answered the converge question, then closed (long after): my answer is the conclusion sentence
    asked = [at(comment("me", "1"), early), at(comment("github-actions", f"q{journal.CONVERGE_MARK}"), early),
             at(comment("me", "나는 B를 고른다"), early), at(comment("github-actions", journal.CLOSE_MARK), early)]
    out = run(closed(asked), [ai])
    assert out.startswith("## 결론\n\n나는 B를 고른다\n") and "직접 작성" in out
    # bare /end instead of Close: the same
    out = run_with_fake_chat(journal.cmd_conclude, {**THREAD, "comments": asked + [comment("me", "/end")]}, [ai])
    assert out.startswith("## 결론\n\n나는 B를 고른다\n")


def test_archive_with_conclusion():
    concl = journal.render_conclusion(CONCLUSION, "", "m")
    thread = {**THREAD, "closedAt": "2026-12-08T10:00:00Z", "comments": THREAD["comments"] + [
        comment("me", "/end"), comment("github-actions", concl)]}
    once = journal.archive_text("# Topic\n", thread, "me")
    assert once.index("# Topic") < once.index("## 결론\n") < once.index("## 토론 기록\n")
    archive = once.split("## 토론 기록\n")[1]
    assert "/end" not in archive and journal.CONCLUSION_MARK not in archive  # neither repeated nor counted
    assert archive.count("### me ·") == 2
    assert journal.archive_text(once, thread, "me") == once  # idempotent with a conclusion
    assert journal.archive_text(once, THREAD, "me") == journal.archive_text("# Topic\n", THREAD, "me")


if __name__ == "__main__":
    for name, fn in list(globals().items()):
        if name.startswith("test_"):
            fn()
    print("ok")
