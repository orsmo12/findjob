"""מצב דמו (prototype/src/demo.js): בלי שרת, בלי שמירה, ורק חברות מומצאות. ההתנהגות עצמה נבדקת בדפדפן ב-scripts/smoke_ui.py."""
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "prototype" / "src"
DEMO = (SRC / "demo.js").read_text(encoding="utf-8")
JS = {p.name: p.read_text(encoding="utf-8") for p in SRC.glob("*.js")}


def test_every_locked_action_exists():
    """שם שהשתנה בקוד היה משאיר פעולה פתוחה בדמו."""
    names = re.findall(r"(\w+)=(?=[\w=\s]*demoLock;)", DEMO)
    assert len(names) > 25
    rest = "\n".join(v for k, v in JS.items() if k != "demo.js")
    missing = [n for n in names if not re.search(rf"function {n}\(", rest)]
    assert not missing, missing


def test_functions_that_call_the_server_are_covered():
    """פונקציה חדשה שקוראת לשרת: להוסיף לנעילה ב-demoBoot (הרשת חסומה בכל מקרה, אבל המשתמש צריך הסבר ולא שגיאה)."""
    ok = {"cloudChat", "cvFix", "cvRead", "closeInCloud", "bootApp", "cloudBoot"}   # מוחלפות, נעולות דרך הקובץ/השאלון, או לא רצות בדמו
    locked = set(re.findall(r"(\w+)=(?=[\w=\s]*demoLock;)", DEMO))
    for name, src in JS.items():
        fn = ""
        for line in src.splitlines():
            m = re.match(r"(?:async )?function (\w+)|const (\w+)=async", line)
            fn = (m.group(1) or m.group(2)) if m else fn
            if "fetch('/api/" in line:
                assert fn in ok | locked, f"{name}: {fn}"


def test_no_storage_no_client_no_real_companies():
    assert "localStorage" not in DEMO and "createClient" not in DEMO and "SB." not in DEMO
    assert "connect-src 'none'" in DEMO and "targetCompanies=" in DEMO   # הקטלוג באפליקציה הוא של חברות אמיתיות
    cat = json.loads((ROOT / "data" / "companies.json").read_text(encoding="utf-8"))
    cos = [c["name"].lower() for c in next(v for v in cat.values() if isinstance(v, list))]
    hit = [c for c in cos if re.search(rf"\b{re.escape(c)}\b", DEMO.lower()) and c not in ("via", "island")]
    assert not hit, hit
    urls = set(re.findall(r"https?://([\w.-]+)", DEMO)) - {"example.com", "www.w3.org"}
    assert not urls, urls
