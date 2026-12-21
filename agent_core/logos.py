"""21.12: לוגו לכל חברה, בחינם ובלי AI.
לרוב המשרות לא היה לוגו ולא אתר (486 מתוך 500 אצל משתמש אחד): לוגו הגיע רק מ-LinkedIn.
1. אתר החברה מכל מקור שיש: קישור המשרה (כשהוא לא של לוח משרות), דף החברה ב-Comeet, כתובת או מייל בטקסט המודעה שדומים לשם החברה.
2. טבלה משותפת לכל המשתמשים (system_memory "logos"): חברה → אתר ולוגו. מה שנמצא פעם אחת עובר לכולם.
האפליקציה מציגה לוגו, ואם אין או שלא נטען — את סמל האתר, ורק אחר כך ראשי תיבות."""
import re

LOGO_FILL = True   # מתג חזרה

# לוחות משרות ואתרים שאינם אתר החברה
_NOT_CO = ("linkedin.", "indeed.", "glassdoor.", "google.", "comeet.", "greenhouse.io", "lever.co", "ashbyhq.", "workday",
           "smartrecruiters.", "jobs.", "drushim.", "alljobs.", "facebook.", "telegram.", "github.", "youtube.",
           "twitter.", "bit.ly", "goo.gl", "gmail.", "outlook.", "hotmail.", "yahoo.", "breezy.", "bamboohr.",
           "recruitee.", "teamtailor.", "jobvite.", "icims.", "myworkday", "gotfriends.", "secrettelaviv.", "jobmaster.")
_DOM = re.compile(r"(?:https?://|www\.|@)?((?:[a-z0-9-]+\.)+(?:com|io|ai|co\.il|org\.il|co|net|org|tech|dev|app|il|us|so|xyz|cloud|security))\b", re.I)


def norm(name: str) -> str:
    """שם חברה להשוואה: אותיות וספרות בלבד, בלי סיומות (Ltd, Inc, Technologies)."""
    n = re.sub(r"\b(ltd|inc|llc|gmbh|technologies|technology|tech|group|labs|software|systems|israel|il|bv|corp|co)\b\.?", "", str(name or "").lower())
    return re.sub(r"[^a-z0-9\u05d0-\u05ea]", "", n)


def registrable(host: str) -> str:
    """careers.kela.io → kela.io, www.x.co.il → x.co.il"""
    parts = host.lower().strip(".").split(".")
    if len(parts) >= 3 and parts[-2] in ("co", "org", "ac", "gov", "net") and len(parts[-1]) == 2:
        return ".".join(parts[-3:])
    return ".".join(parts[-2:])


_NOT_EXACT = {"x.com", "t.me", "wa.me", "me.com"}   # השוואה מדויקת: "x.com" הוא גם סוף של nayax.com


def _ok_dom(d: str) -> bool:
    return bool(d) and "." in d and d not in _NOT_EXACT and not any(x in d for x in _NOT_CO)


def _like(dom: str, company: str) -> bool:
    """הדומיין דומה לשם החברה: kela.io ↔ Kela Technologies, huskeys.com ↔ Huskeys."""
    label, n = registrable(dom).split(".")[0].replace("-", ""), norm(company)
    if len(label) < 3 or not n:
        return False
    return label in n or n in label or (len(label) >= 4 and n[:4] == label[:4])


def site_of(j: dict) -> str:
    """אתר החברה למשרה, או ריק. רק כשבטוחים: דומה לשם החברה."""
    if j.get("site"):
        return j["site"]
    co = j.get("company") or j.get("co") or ""
    cands = []
    m = re.match(r"https?://([^/]+)", str(j.get("url") or "").lower())
    if m:
        cands.append(m.group(1))
    cands += [x.lower() for x in _DOM.findall(str(j.get("description") or j.get("desc") or "")[:6000])]
    for d in cands:
        d = registrable(d.lstrip("@"))
        if _ok_dom(d) and _like(d, co):
            return d
    return ""


def remember(table: dict, cards: list) -> bool:
    """מוסיף לטבלה המשותפת אתר ולוגו שנמצאו. מחזיר אם השתנה משהו."""
    changed = False
    for c in cards:
        k = norm(c.get("co") or c.get("company"))
        if not k:
            continue
        e = table.setdefault(k, {})
        for f in ("site", "logo"):
            if c.get(f) and e.get(f) != c[f]:
                e[f] = c[f]
                changed = True
    return changed


def fill(card: dict, table: dict) -> dict:
    """כרטיס בלי אתר או לוגו: משלים מהטבלה המשותפת ומהמודעה. מחזיר רק את השדות שנוספו."""
    add = {}
    e = table.get(norm(card.get("co") or card.get("company"))) or {}
    if not card.get("logo") and e.get("logo"):
        add["logo"] = e["logo"]
    if not card.get("site"):
        s = e.get("site") or site_of(card)
        if s:
            add["site"] = s
    return add
