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
    order = ["## 고민 배경", "## 실무 맥락", "## 비교할 선택지", "## 핵심 용어", "## 생각해 볼 관점"]
    assert [md.index(h) for h in order] == sorted(md.index(h) for h in order)
    assert md.endswith("## 생각해 볼 관점\n\n- 관점 1\n- 관점 2\n- 관점 3\n")  # nothing after: no Issue, no '첫 댓글'
    assert "## 실무 맥락\n\n상황\n\n- 트래픽: 평소의 8배\n- 지연: p99 500ms\n" in md
    assert "- **멱등성(idempotency)**: 여러 번 해도 결과가 같음\n- 콜론 없는 용어\n" in md
    with tempfile.TemporaryDirectory() as d:
        p = Path(d) / "2026" / "12" / "2026-12-08-x.md"
        p.parent.mkdir(parents=True)
        p.write_text(md, encoding="utf-8")
        assert journal.recent_titles(Path(d)) == [t["title"]]


def test_schedule():
    assert journal.load_schedule({}) == list(journal.WEEKDAYS)  # default: every day
    assert journal.load_schedule({"topic_days": ["mon", "fri"]}) == ["mon", "fri"]
    for bad in ([], ["mon", "mon"], ["monday"], "mon", [1]):
        assert raises(journal.load_schedule, {"topic_days": bad}), bad
    journal.load_schedule(json.loads((journal.ROOT / "config.json").read_text(encoding="utf-8")))

    wed = journal.datetime(2026, 12, 9, 8, tzinfo=journal.KST)
    weekdays = ["mon", "tue", "wed", "thu", "fri"]
    assert journal.skip_reason(weekdays, wed, False) is None
    assert "already exists" in journal.skip_reason(weekdays, wed, True)
    assert "sat is not in topic_days" in journal.skip_reason(weekdays, wed.replace(day=12), False)


def test_copilot_prompt():
    m = [{"role": "user", "content": "first"}, {"role": "assistant", "content": "counter"},
         {"role": "user", "content": "second"}]
    prompt = journal.copilot_prompt("SYSTEM RULES", m)
    assert prompt.startswith("SYSTEM RULES")
    assert prompt.rstrip().endswith("[사용자]\nsecond")
    assert "[AI]\ncounter" in prompt


A = ("topics/2026/12/2026-12-07-a.md", "2026-12-07", "A 질문")
B = ("topics/2026/12/2026-12-08-b.md", "2026-12-08", "B [초안] 질문")


def test_sync_checklist():
    sync = journal.sync_checklist
    first = sync("", [A], "2026-12-07")  # no file yet: the header, a blank line, then the list
    assert first == journal.CHECKLIST_HEAD + "\n- [ ] 2026-12-07 · [A 질문](topics/2026/12/2026-12-07-a.md)\n"
    assert sync(first, [A], "2026-12-20") == first  # nothing new: unchanged
    two = sync(first, [A, B], "2026-12-08")  # a new topic goes at the end, its brackets escaped
    assert two == first + "- [ ] 2026-12-08 · [B \\[초안\\] 질문](topics/2026/12/2026-12-08-b.md)\n"
    assert journal.checklist_done(two) == {}

    checked = two.replace("- [ ] 2026-12-07", "- [x] 2026-12-07")
    stamped = sync(checked, [A, B], "2026-12-10")
    assert "- [x] 2026-12-07 · [A 질문](topics/2026/12/2026-12-07-a.md) · 완료 2026-12-10\n" in stamped
    assert sync(stamped, [A, B], "2026-12-11") == stamped  # an existing date is kept
    assert journal.checklist_done(stamped) == {A[0]: journal.date(2026, 12, 10)}
    assert journal.checklist_done(checked) == {}  # checked but not dated yet: not counted until card.py runs
    unchecked = stamped.replace("- [x] 2026-12-07", "- [ ] 2026-12-07")
    assert sync(unchecked, [A, B], "2026-12-12") == two  # unchecking takes the date away again

    # my notes, '*' bullets, '[X]' and lines for files that are gone all stay; nothing is reordered or removed
    mine = ("# 내 목록\n\n메모\n\n* [X] 2026-12-08 · [B](topics/2026/12/2026-12-08-b.md)\n  - 다음에 볼 것\n"
            "- [x] 2026-11-01 · [없어진 주제](topics/2026/11/2026-11-01-gone.md) · 완료 2026-11-02\n")
    out = sync(mine, [A, B], "2026-12-09")
    assert out == mine.replace("(topics/2026/12/2026-12-08-b.md)\n", "(topics/2026/12/2026-12-08-b.md) · 완료 2026-12-09\n") \
        + "- [ ] 2026-12-07 · [A 질문](topics/2026/12/2026-12-07-a.md)\n"
    assert set(journal.checklist_done(out)) == {B[0], "topics/2026/11/2026-11-01-gone.md"}
    # a line without a topics/ link or a mistyped date is not a topic
    assert journal.checklist_done("- [x] 2026-12-01 · [x](https://example.com/a.md) · 완료 2026-12-02\n") == {}
    assert journal.checklist_done(f"- [x] 2026-12-07 · [A]({A[0]}) · 완료 2026-13-40\n") == {}

    shipped = journal.CHECKLIST.read_text(encoding="utf-8")  # every line of the real list parses
    assert sum(1 for x in shipped.splitlines() if x.startswith("- [")) == \
        sum(1 for x in shipped.splitlines() if journal.CHECK_LINE.match(x))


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


if __name__ == "__main__":
    for name, fn in list(globals().items()):
        if name.startswith("test_"):
            fn()
    print("ok")
