"""כלי מפתח: בדיקת "למה מתאים" ו"מה חסר" במשרות שהוצגו לכל המשתמשים (9.12). בלי טקסט מקורות החיים:
"חסר" הוא דרישה מהמודעה (ציבורית) ומודפס; "למה" מודפס רק כמונים.
בודק: חסר באנגלית, חסר שהוא כישור רך, חסר שכן מופיע בקורות החיים, חסר כפול, סיבה בלי ציטוט, כרטיס בלי סיבות.

  python scripts/gaps_audit.py [days]
"""
from __future__ import annotations
import re
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from agent_core import cloud_store as db  # noqa: E402
from agent_core.agents import hunter as h  # noqa: E402
from scripts.insights import get  # noqa: E402

HEB = re.compile(r"[֐-׿]")


def main(days: int = 14):
    users = sorted(db.auth_users(), key=lambda x: x.get("created_at") or "")
    tot = Counter()
    ex = {k: Counter() for k in ("english", "soft", "in_cv", "dup")}
    for idx, u in enumerate(users):
        p = (get("profiles", select="cv_text", user_id=f"eq.{u['id']}") or [{}])[0]
        cv = (p.get("cv_text") or "").lower()
        rows = [r for r in db.all_jobs(u["id"], days=days) if (r.get("card") or {}).get("fit") and r.get("decision") != "filtered"
                and "reasons" in (r.get("card") or {})]   # רק משרות שהוצגו (לא נפסלות שנשמרו בקיצור)
        n = Counter()
        for r in rows:
            c = r["card"]
            gaps, reasons = c.get("gaps") or [], c.get("reasons") or []
            n["jobs"] += 1
            n["no_reason"] += not reasons
            n["no_reason_hi"] += (not reasons) and float(c.get("fit") or 0) >= 3.5   # מוצגת כמתאימה בלי אף סיבה
            n["no_gap_low"] += (not gaps) and float(c.get("fit") or 0) < 3.5 and not c.get("partial")   # ציון נמוך בלי להסביר מה חסר
            n["reason_no_cite"] += sum(1 for x in reasons if not h.cites_cv(x, cv))
            n["gaps"] += len(gaps)
            seen = set()
            for g in gaps:
                if not HEB.search(g):
                    n["english"] += 1; ex["english"][g[:60]] += 1
                if h.SOFT_GAP.search(g) if hasattr(h, "SOFT_GAP") else re.search(r"interpersonal|communication|team ?player|self.?motivat|"
                                                                                 r"proactive|fast learner|detail.?oriented|passion|תקשורת בין|יחסי אנוש|עבודת צוות|מוטיבציה|יוזמה|"
                                                                                 r"תודעת שירות|ראש גדול|יכולת למידה", g, re.I):
                    n["soft"] += 1; ex["soft"][g[:60]] += 1
                terms = [w.lower() for w in h.LATIN.findall(g) if len(w) > 2 and w.lower() not in ("experience", "years", "knowledge", "with")]
                if terms and all(t in cv for t in terms):
                    n["in_cv"] += 1; ex["in_cv"][g[:60]] += 1
                k = g.lower().strip()
                if k in seen:
                    n["dup"] += 1
                seen.add(k)
        tot.update(n)
        print(f"משתמש #{idx}: {dict(n)}")
    print(f"\nסה\"כ: {dict(tot)}")
    for k, c in ex.items():
        if c:
            print(f"\n{k} (דוגמאות): " + " | ".join(f"{g} ×{v}" for g, v in c.most_common(12)))


if __name__ == "__main__":
    main(int(sys.argv[1]) if len(sys.argv) > 1 else 14)
