"""זמני (28.12): התאמה בין שם המקור לכתובת הקישור. יומן ציבורי: בלי שמות משרות, חברות או משתמשים."""
import sys
from collections import Counter
from pathlib import Path
from urllib.parse import urlparse
import httpx
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from agent_core import cloud_store as db
users = sorted(db.auth_users(), key=lambda u: u.get("created_at") or "")
tot = Counter()
for i, u in enumerate(users):
    off, rows = 0, []
    while True:
        b = httpx.get(db._url("jobs"), headers=db._h(), timeout=60, params={"select": "id,card,decision,created_at", "user_id": f"eq.{u['id']}", "order": "created_at.desc", "limit": "500", "offset": str(off)}).json()
        rows += b; off += 500
        if len(b) < 500: break
    c = Counter()
    for r in rows:
        k = r["card"] or {}
        h = (urlparse(k.get("url") or "").hostname or "-").replace("www.", "")
        h = "linkedin" if "linkedin." in h else "indeed" if "indeed." in h else ("other" if h != "-" else "-")
        c[(k.get("src") or "-", h)] += 1
        if i == 0 and k.get("closed_at") and r.get("decision") == "save":
            p = urlparse(k.get("url") or "")
            print("CLOSED", r["id"], r["created_at"][:10], "fit", k.get("fit"), "src", k.get("src"), "host", p.hostname, "path", p.path[:14], "check", k.get("check"), "closed", k["closed_at"][:16], "q", bool(k.get("q")), "added", k.get("by") or k.get("added"))
    print("user", i, len(rows), dict(c)); tot += c
print("TOTAL", dict(tot))
