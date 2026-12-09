"""כלי מפתח: השוואת איכות לניתוח מודעה משותף (9.12). לכל משרה: דירוג מלא (כמו היום) ודירוג התאמה מול הדרישות
שנשלפו בדירוג המלא (כמו שמשתמש שני יקבל). בלי לשמור כלום. מדפיס מדדים בלבד: הפרש ציון, החלטות שהתהפכו,
הסכמה על met ואורך הפרומפט. להפעיל את SHARED_AD רק אם ההפרש קטן ואין היפוכים.

  python scripts/shared_ad_check.py <idx,idx> [n]
"""
from __future__ import annotations
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from agent_core import cloud_store as db  # noqa: E402
from agent_core.agents import hunter as h  # noqa: E402
from agent_core.profile import build_search_plan  # noqa: E402
from agent_core.budget_guard import BudgetDeferred  # noqa: E402
from scripts.insights import get  # noqa: E402

SHOW = 3.5   # מעל זה משרה מוצגת


def _try(fn):
    for _ in range(4):   # מכסה לדקה: מחכים ומנסים שוב
        try:
            return fn()
        except BudgetDeferred:
            time.sleep(75)
    return None


def main(idxs: str, n: int = 6):
    users = sorted(db.auth_users(), key=lambda x: x.get("created_at") or "")
    diffs, flips, agree, total, lens = [], 0, 0, 0, {"full": [], "match": []}
    real_chat = h.chat
    def spy(agent, task, msgs, **k):   # אורך הפרומפט בתווים, לכל סוג
        lens["match" if task == "rate_job_shared" else "full"].append(len(msgs[0]["content"]))
        return real_chat(agent, task, msgs, **k)
    h.chat = spy
    for idx in [int(x) for x in idxs.split(",") if x.strip()]:
        u = users[idx]
        p = (get("profiles", select="cv_text,answers", user_id=f"eq.{u['id']}") or [{}])[0]
        cv, plan = p.get("cv_text") or "", build_search_plan({"cv_text": p.get("cv_text") or "", "answers": p.get("answers") or {}}).to_dict()
        rows = [r for r in get("jobs", select="id,card", user_id=f"eq.{u['id']}", order="created_at.desc", limit="60") or []
                if len((r.get("card") or {}).get("ad") or "") >= 300][:n]
        print(f"משתמש #{idx}: {len(rows)} משרות עם מודעה מלאה")
        for row in rows:
            c = row["card"]
            job = {"id": c["id"], "title": c.get("title", ""), "company": c.get("co", ""), "location": c.get("loc", ""), "description": c["ad"]}
            h.SHARED_AD, h.AD_LOOKUP = False, None
            full = _try(lambda: h.rate(dict(job), cv, h.prefs_text(plan)))
            if not full or not full.get("adx"):
                continue
            h.SHARED_AD, h.AD_LOOKUP = True, (lambda jid, a=full["adx"]: a)
            m = _try(lambda: h.rate(dict(job), cv, h.prefs_text(plan)))
            if not m or not m.get("shared"):
                print(f"  {job['title'][:40]}: דירוג התאמה נכשל → היה נופל לדירוג מלא")
                continue
            d = round(m["fit"] - full["fit"], 1)
            diffs.append(abs(d))
            flip = (m["fit"] >= SHOW) != (full["fit"] >= SHOW)
            flips += flip
            for a, b in zip(full["core"], m["core"]):
                total += 1
                agree += h._met(a) == h._met(b)
            print(f"  {full['fit']:.1f} → {m['fit']:.1f} ({d:+.1f}){' היפוך!' if flip else ''} | {job['title'][:50]} @ {job['company'][:20]}")
    h.SHARED_AD, h.AD_LOOKUP, h.chat = False, None, real_chat
    if diffs:
        avg = lambda xs: round(sum(xs) / len(xs)) if xs else 0
        print(f"\nסיכום: {len(diffs)} משרות | הפרש ממוצע {sum(diffs) / len(diffs):.2f}, מרבי {max(diffs):.1f} | היפוכי החלטה {flips} | "
              f"הסכמה על met {agree}/{total} | אורך פרומפט: מלא {avg(lens['full'])} תווים, התאמה {avg(lens['match'])} תווים")
        print("המלצה: " + ("אפשר להפעיל SHARED_AD" if sum(diffs) / len(diffs) <= 0.3 and flips == 0 else "לא להפעיל עדיין"))


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "0", int(sys.argv[2]) if len(sys.argv) > 2 else 6)
