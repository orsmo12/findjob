"""9.12: סריקה במקביל. כל משתמש בדיוק בחלק אחד; ריצת הסיכום בלי משתמשים; שמירת מצב המכסה לא מוחקת ספירות של ריצה אחרת."""
import os
from agent_core import cloud_store as db
from agent_core.budget_sync import merge

U = [{"user_id": f"{c}-id"} for c in "dacbfe"]


def _env(**kv):
    old = {k: os.environ.get(k) for k in ("SHARD", "WRAP")}
    for k in ("SHARD", "WRAP"):
        os.environ.pop(k, None)
    os.environ.update({k: v for k, v in kv.items() if v is not None})
    return old


def _back(old):
    for k, v in old.items():
        os.environ.pop(k, None)
        if v is not None:
            os.environ[k] = v


def test_every_user_in_exactly_one_shard():
    old = _env()
    try:
        assert db.shard(U) == U                                  # בלי חלוקה: כמו קודם
        seen = []
        for k in range(4):
            os.environ["SHARD"] = f"{k}/4"
            seen += [u["user_id"] for u in db.shard(U)]
        assert sorted(seen) == sorted(u["user_id"] for u in U) and len(seen) == len(set(seen))
        os.environ.pop("SHARD"); os.environ["WRAP"] = "1"
        assert db.shard(U) == []
    finally:
        _back(old)


def test_budget_merge_keeps_counts_from_parallel_runs():
    a = {"llm_budget.json": {"date": "2026-12-09", "models": {"m": {"tok_left": 9}}, "usage": {"hunter": {"tokens": 500}}, "users": {"aaaa": 300, "bbbb": 10}}}
    b = {"llm_budget.json": {"date": "2026-12-09", "models": {"m": {"tok_left": 1}}, "usage": {"hunter": {"tokens": 200}}, "users": {"bbbb": 400}}}
    out = merge(a, b)["llm_budget.json"]
    assert out["users"] == {"aaaa": 300, "bbbb": 400} and out["usage"]["hunter"]["tokens"] == 500 and out["models"]["m"]["tok_left"] == 1
    new_day = {"llm_budget.json": {"date": "2026-12-10", "usage": {}, "users": {}}}
    assert merge(a, new_day)["llm_budget.json"]["date"] == "2026-12-10"
    assert merge({}, b) == b
