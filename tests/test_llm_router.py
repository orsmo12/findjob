"""בדיקות לנתב ולשומר התקציב, בלי רשת ובלי מפתח: לקוח Groq מדומה."""
import sys, time, tempfile
from pathlib import Path
from types import SimpleNamespace
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from agent_core import budget_guard as bg, llm_router as lr

bg.STATE_FILE = Path(tempfile.mkdtemp()) / "llm_budget.json"


class RateLimit(Exception):
    status_code = 429
    def __init__(self):
        super().__init__("429 rate limit")
        self.response = SimpleNamespace(headers={"retry-after": "30"})


class FakeRaw:
    def __init__(self, model, headers):
        self.headers = headers
        self._model = model
    def parse(self):
        return SimpleNamespace(usage=SimpleNamespace(total_tokens=120),
                               choices=[SimpleNamespace(message=SimpleNamespace(content=f"<think>x</think>ok from {self._model}"))])


class FakeGroq:
    def __init__(self, fail=(), headers=None):
        self.calls, self.fail, self.headers = [], set(fail), headers or {}
        outer = self
        class _WR:
            def create(self, **kw):
                outer.calls.append(kw["model"])
                if kw["model"] in outer.fail:
                    raise RateLimit()
                return FakeRaw(kw["model"], outer.headers.get(kw["model"], {}))
        self.chat = SimpleNamespace(completions=SimpleNamespace(with_raw_response=_WR()))


def reset(fake):
    if bg.STATE_FILE.exists():
        bg.STATE_FILE.unlink()
    lr.set_client(fake)


def test_parse_reset():
    assert abs(bg.parse_reset("2m59.56s") - 179.56) < 1e-6
    assert bg.parse_reset("450ms") == 0.45
    assert bg.parse_reset("1h2m3s") == 3723
    assert bg.parse_reset("7.66") == 7.66


def test_first_model_answers_and_think_is_stripped():
    reset(FakeGroq())
    out = lr.chat("hunter", "score", [{"role": "user", "content": "hi"}], tier="judge")
    assert out == "ok from openai/gpt-oss-120b"
    assert bg.get_report()["by_agent"]["hunter"] == 120


def test_429_rotates_to_next_model_and_blocks_first():
    fake = FakeGroq(fail={"openai/gpt-oss-120b"})
    reset(fake)
    out = lr.chat("coach", "prep", [{"role": "user", "content": "q"}], tier="judge")
    assert out.endswith("llama-3.3-70b-versatile")
    assert not bg.is_available("openai/gpt-oss-120b")
    lr.chat("coach", "prep", [{"role": "user", "content": "q"}], tier="judge")
    assert fake.calls.count("openai/gpt-oss-120b") == 1   # לא ניסינו שוב מודל חסום


def test_low_remaining_requests_skips_model_before_hitting_limit():
    heads = {"openai/gpt-oss-120b": {"x-ratelimit-remaining-requests": "2", "x-ratelimit-reset-requests": "3h"}}
    fake = FakeGroq(headers=heads)
    reset(fake)
    lr.chat("assistant", "brief", [{"role": "user", "content": "q"}], tier="write")
    out = lr.chat("assistant", "brief", [{"role": "user", "content": "q"}], tier="write")
    assert out.endswith("llama-3.3-70b-versatile")


def test_all_exhausted_defers_instead_of_paying():
    reset(FakeGroq(fail=set(lr.TIERS["light"])))
    try:
        lr.chat("strategist", "queries", [{"role": "user", "content": "q"}], tier="light")
        assert False, "expected BudgetDeferred"
    except bg.BudgetDeferred:
        pass


def test_legacy_client_is_drop_in():
    reset(FakeGroq())
    c = lr.router_client("researcher", "judge")
    r = c.chat.completions.create(model="qwen/qwen3.8-27b", messages=[{"role": "user", "content": "x"}], max_tokens=50)
    assert r.choices[0].message.content == "ok from openai/gpt-oss-120b"


def test_router_uses_models_groq_actually_offers():
    import agent_core.llm_router as r
    r._live = ["openai/gpt-oss-120b", "qwen/qwen3.8-27b", "whisper-large-v3", "llama-3.1-8b-instant", "openai/gpt-oss-20b"]
    try:
        judge = r._models_for("judge")
        assert judge[0] == "openai/gpt-oss-120b" and "qwen/qwen3.8-27b" in judge
        assert "llama-3.3-70b-versatile" not in judge and not any("whisper" in m for m in judge)
        assert judge.index("qwen/qwen3.8-27b") < judge.index("openai/gpt-oss-20b")
    finally:
        r._live = None


def test_clean_key_handles_paste_mistakes():
    from agent_core.llm_router import clean_key
    assert clean_key(' "gsk_abc"\n', "GROQ_API_KEY") == "gsk_abc"
    assert clean_key("GROQ_API_KEY=gsk_abc", "GROQ_API_KEY") == "gsk_abc"


class AuthErr(Exception):
    status_code = 401
    def __init__(self):
        super().__init__("Error code: 401 - {'error': {'message': 'Invalid API Key', 'code': 'expired_api_key'}}")


def test_expired_personal_groq_key_falls_back_to_shared_once():
    """23.11: מפתח Groq אישי שפג נראה כמו "מכסה" בכל ריצה. עכשיו: נופלים למשותף, ומסמנים שהמפתח לא עובד."""
    import os
    personal, shared = FakeGroq(), FakeGroq()
    def boom(**kw):
        personal.calls.append(kw["model"]); raise AuthErr()
    personal.chat.completions.with_raw_response.create = boom
    old_client, old_env = lr._groq_client, os.environ.get("GROQ_API_KEY")
    os.environ["GROQ_API_KEY"] = "gsk_shared_test"
    lr._groq_client = lambda: personal if lr._key else shared
    try:
        if bg.STATE_FILE.exists():
            bg.STATE_FILE.unlink()
        lr.KEY_FAILED.clear()
        lr.use_key("gsk_" + "p" * 40)
        lr._live = []
        assert lr.chat("assistant", "letter", [{"role": "user", "content": "q"}], tier="write").startswith("ok from")
        assert lr.key_failed() and len(personal.calls) == 1          # ניסיון אחד עם המפתח האישי, לא אחד לכל מודל
        lr.chat("assistant", "letter", [{"role": "user", "content": "q"}], tier="write")
        assert len(personal.calls) == 1 and len(shared.calls) == 2   # הקריאה הבאה ישר למשותף
    finally:
        lr._groq_client = old_client
        lr.use_key(None)
        lr.KEY_FAILED.clear()
        if old_env is None:
            os.environ.pop("GROQ_API_KEY", None)
        else:
            os.environ["GROQ_API_KEY"] = old_env


def test_shared_key_daily_cap_per_user():
    """9.12: על המפתח המשותף לכל משתמש תקרה יומית. מעבר לה — נדחה למחר. משתמש אחר עדיין עובד; מפתח אישי בלי תקרה."""
    old = (bg._BASE, bg.SHARED_USER_TPD, bg._user[0])
    bg._BASE, bg.SHARED_USER_TPD = bg.STATE_FILE, 200
    try:
        reset(FakeGroq())
        bg.set_user("aaaaaaaa-1111")
        lr.chat("hunter", "t", [{"role": "user", "content": "x"}], tier="light")
        lr.chat("hunter", "t", [{"role": "user", "content": "x"}], tier="light")   # 240 טוקנים ≥ 200
        try:
            lr.chat("hunter", "t", [{"role": "user", "content": "x"}], tier="light")
            assert False, "should defer"
        except bg.BudgetDeferred:
            pass
        bg.set_user("bbbbbbbb-2222")
        assert lr.chat("hunter", "t", [{"role": "user", "content": "x"}], tier="light").startswith("ok")
        bg.set_user("aaaaaaaa-1111")
        # 21.12: סוכן אחר (מכתבים) נעצר כבר ב-60% מהתקרה, הדירוג ממשיך עד התקרה
        bg.set_user("cccccccc-3333"); bg.SHARED_USER_TPD = 300
        lr.chat("hunter", "t", [{"role": "user", "content": "x"}], tier="light")
        lr.chat("hunter", "t", [{"role": "user", "content": "x"}], tier="light")   # 240 ≥ 180 (60% מ-300)
        try:
            lr.chat("letters", "t", [{"role": "user", "content": "x"}], tier="light")
            assert False, "side agent should defer"
        except bg.BudgetDeferred:
            pass
        assert lr.chat("hunter", "t", [{"role": "user", "content": "x"}], tier="light").startswith("ok")
        bg.set_user("aaaaaaaa-1111")
        bg.SHARED_USER_TPD = 0                                                        # מתג החזרה
        assert lr.chat("hunter", "t", [{"role": "user", "content": "x"}], tier="light").startswith("ok")
    finally:
        bg._BASE, bg.SHARED_USER_TPD, bg._user[0] = old


def test_gemini_fallback_for_light_tasks_only():
    """9.12: המפתח המשותף של Groq נגמר → משימות קלות עוברות ל-Gemini (אם יש GEMINI_API_KEY). דירוג (judge) — לא."""
    import os
    fake = FakeGroq(fail=set(lr.TIERS["light"] + lr.TIERS["judge"]))
    reset(fake)
    got = []
    old = (lr._compat_models, lr._compat_call, os.environ.get("GEMINI_API_KEY"), lr._key)
    lr._compat_models = lambda tier: ["gemini-2.5-flash-lite"]
    lr._compat_call = lambda model, *a, **k: (got.append(model), ("ok from gemini", 50, {}))[1]
    os.environ["GEMINI_API_KEY"] = "AIza" + "x" * 35
    try:
        lr.use_key(None)
        assert lr.chat("hunter", "t", [{"role": "user", "content": "x"}], tier="light", max_wait=0) == "ok from gemini"
        assert got == ["gemini-2.5-flash-lite"] and lr._key is None              # חזרנו למשותף
        try:
            lr.chat("hunter", "t", [{"role": "user", "content": "x"}], tier="judge", max_wait=0)
            assert False, "judge must not fall back"
        except bg.BudgetDeferred:
            pass
        lr.GEMINI_FALLBACK = False
        try:
            lr.chat("hunter", "t", [{"role": "user", "content": "x"}], tier="light", max_wait=0)
            assert False, "switch off"
        except bg.BudgetDeferred:
            pass
    finally:
        lr.GEMINI_FALLBACK = True
        lr._compat_models, lr._compat_call = old[0], old[1]
        if old[2] is None:
            os.environ.pop("GEMINI_API_KEY", None)
        else:
            os.environ["GEMINI_API_KEY"] = old[2]
        lr.use_key(old[3])
