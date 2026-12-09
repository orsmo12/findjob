"""
budget_sync.py — מצב מכסת ה-AI עובר בין ריצות דרך Supabase.

pull() בתחילת ריצה, push() בסוף. כישלון כאן לא מפיל ריצה: במקרה הגרוע הנתב לומד את המכסה מחדש מ-Groq.
"""
from agent_core import budget_guard as bg


def pull() -> None:
    try:
        from agent_core import cloud_store as db
        bg.restore(db.system_memory("budget").get("files") or {})
    except Exception as e:  # noqa: BLE001
        print(f"מצב המכסה לא נטען: {type(e).__name__}")


def push() -> None:
    try:
        from agent_core import cloud_store as db
        files = merge(db.system_memory("budget").get("files") or {}, bg.snapshot())
        if files:
            db.save_system_memory("budget", {"files": files})
            hist = db.system_memory("budget_hist").get("days") or {}   # היסטוריה יומית לפי סוכן (המכסה עצמה מתאפסת כל יום)
            for i, f in enumerate(files.values()):   # קובץ לכל מפתח: נשמר לפי מספר הקובץ, כדי שמפתחות שונים לא ידרסו זה את זה
                if isinstance(f, dict) and f.get("date"):
                    day = hist.setdefault(f["date"], {})
                    for k, v in (f.get("usage") or {}).items():
                        day.setdefault(k, {})[str(i)] = int((v or {}).get("tokens") or 0)
            db.save_system_memory("budget_hist", {"days": {d: hist[d] for d in sorted(hist)[-30:]}})
    except Exception as e:  # noqa: BLE001
        print(f"מצב המכסה לא נשמר: {type(e).__name__}")


def merge(saved: dict, mine: dict) -> dict:
    """9.12: כמה ריצות במקביל שומרות את אותו מצב. לכל קובץ (מפתח) ובאותו יום: השימוש והתקרה למשתמש — המקסימום מבין
    השמור ושלי (אף ריצה לא מוחקת ספירה של אחרת); מצב המודלים — שלי (הכי עדכני). יום אחר — שלי."""
    out = dict(saved or {})
    for name, f in (mine or {}).items():
        old = out.get(name)
        if not (isinstance(old, dict) and isinstance(f, dict) and old.get("date") == f.get("date")):
            out[name] = f
            continue
        use = dict(old.get("usage") or {})
        for k, v in (f.get("usage") or {}).items():
            o = use.get(k) or {}
            use[k] = v if int((v or {}).get("tokens") or 0) >= int(o.get("tokens") or 0) else o
        users = dict(old.get("users") or {})
        for k, v in (f.get("users") or {}).items():
            users[k] = max(int(v or 0), int(users.get(k) or 0))
        out[name] = {**f, "usage": use, "users": users}
    return out
