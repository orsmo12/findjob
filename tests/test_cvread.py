"""9.12: /api/cvread מחזיר רק תשובות מתוך רשימות השאלון. מה שהמודל המציא או ניסח אחרת — נזרק (= "לא מצאנו")."""
import json, shutil, subprocess
from pathlib import Path
API = Path(__file__).resolve().parents[1] / "web" / "api" / "cvread.js"
OPTS = {"exp": ["אין עדיין", "יותר מ-10 שנים"], "study": ["סיימתי תואר"], "work": ["עובד/ת בתחום"], "english": ["שוטפת"],
        "mgmt": ["ניהול צוות"], "domains": ["ניהול מוצר", "פיתוח תוכנה", "הנדסת מכונות"], "army": ["קרבי"], "locs": ["השרון"]}


def run(d):
    if not shutil.which("node"):
        return None
    prog = f"const m=require({json.dumps(str(API))});process.stdout.write(JSON.stringify(m.pick({json.dumps(d)},{json.dumps(OPTS)})))"
    r = subprocess.run(["node", "-e", prog], capture_output=True, text=True, timeout=20)
    assert r.returncode == 0, r.stderr
    return json.loads(r.stdout)


def test_only_allowed_values():
    out = run({"domains": ["ניהול מוצר", "שיווק", "פיתוח תוכנה", "הנדסת מכונות"], "title": "  Senior   Product Manager ", "exp": "יותר מ-10 שנים",
               "study": "תואר שני במנהל עסקים", "work": "עובד/ת בתחום", "mgmt": "ניהול צוות", "army": ["קרבי", "קרבי", "טייס"],
               "english": "Fluent", "locs": ["רמת השרון"], "domain_other": "x"})
    if out is None:
        return
    assert out == {"domains": ["ניהול מוצר", "פיתוח תוכנה"], "title": "Senior Product Manager", "exp": "יותר מ-10 שנים",
                   "work": "עובד/ת בתחום", "mgmt": "ניהול צוות", "army": ["קרבי"]}


def test_empty_and_other_domain():
    out = run({"domain_other": "הנדסה כימית", "title": "x" * 120})
    if out is None:
        return
    assert out == {"domain_other": "הנדסה כימית"}
    assert run({}) == {}
