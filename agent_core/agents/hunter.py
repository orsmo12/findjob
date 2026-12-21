"""
hunter.py — דורון, צייד משרות.

  plan (יואב) → איסוף (JobSpy) → ניקוי ואיחוד כפילויות → סינון בכירות בקוד →
  דירוג 1–5 ב-AI רק ל-N המובילות → memory/feed/jobs.json (מה שהאפליקציה מציגה)

כללים:
  - רק מודעות ציבוריות. אין התחברות לשום חשבון.
  - שכר מוצג רק אם פורסם במודעה. אחרת ריק.
  - אם חסר תיאור מלא, הדירוג מסומן partial=True.
  - הסיבות ומה שחסר נשענים רק על קורות החיים, השאלון והמודעה.
"""

from __future__ import annotations
import hashlib
import json
import math
from agent_core.logos import site_of
import re
from datetime import datetime, date, timezone
from pathlib import Path

from agent_core.llm_router import chat
from agent_core.budget_guard import BudgetDeferred
from agent_core import activity as act

ROOT = Path(__file__).resolve().parents[2]
FEED = ROOT / "memory" / "feed" / "jobs.json"
SEEN = ROOT / "memory" / "seen_jobs.json"

SENIOR_WORDS = re.compile(r"\b(senior|sr\.?|staff|principal|lead|leader|head|manager|architect|director|vp)\b", re.I)
# רק "N שנות ניסיון" — לא "2 שנות לימוד שנותרו" או "שנה ג׳ לתואר"
YEARS_RE = re.compile(r"(\d{1,2})\s*\+?\s*(?:(?:-|–|to)\s*\d{1,2}\s*\+?\s*)?(?:years?|yrs)\b(?![^\n.]{0,40}?(?:left|remain|degree|stud|academ|graduat|old|of age))"
                      r"|(\d{1,2})\s*\+?\s*שנות\s+ניסיון", re.I)
JUNIOR_TITLE = re.compile(r"\b(junior|jr\.?|student|intern|internship|graduate|entry|new grad)\b|סטודנט|ג'וניור|ג׳וניור", re.I)


# ── איסוף ──────────────────────────────────────────────────────────────────────
def _clean(v) -> str:
    if v is None:
        return ""
    if isinstance(v, float) and math.isnan(v):
        return ""
    s = str(v).strip()
    return "" if s.lower() in ("nan", "none", "nat") else s


def salary_text(row: dict) -> str:
    """רק שכר שבאמת פורסם. אחרת מחרוזת ריקה."""
    lo, hi = _clean(row.get("min_amount")), _clean(row.get("max_amount"))
    if not lo and not hi:
        return ""
    cur = {"ILS": "₪", "USD": "$", "EUR": "€"}.get(_clean(row.get("currency")).upper(), "")
    per = {"yearly": " לשנה", "monthly": " לחודש", "hourly": " לשעה"}.get(_clean(row.get("interval")).lower(), "")
    fmt = lambda x: f"{int(float(x)):,}"
    return f"{cur}{fmt(lo)}–{fmt(hi)}{per}" if lo and hi else f"{cur}{fmt(lo or hi)}{per}"


ROTATE_QUERIES = True     # מתג חזרה (סבב 3): סבב שאילתות בין סריקות כשלא כולן נכנסות
CAP_BY_RANGE = True       # מתג חזרה (סבב 3): תקרת ניסיון לפי הקצה העליון של הטווח שסומן (3–5 → 5)
HANDS_ON_FILTER = True    # מתג חזרה (סבב 3): משרת מפעיל/טכנאי רק למי שבחר תפקיד כזה בשאלון
SAME_JOB_DEDUPE = True    # מתג חזרה (סבב 3): אותה חברה + אותה כותרת (בלי מספרים וסימנים) = משרה אחת
WEAK_LAST = True          # מתג חזרה (סבב 3): משרות משאילתות שלא הביאו אף התאמה עוברות לסוף התור (לא נמחקות)

def weak_queries(runs: list[dict], min_scans: int = 3, min_new: int = 20) -> list[str]:
    """שאילתה או מקור שהופיעו ב-3 סריקות לפחות, הביאו 20+ משרות חדשות ואף אחת לא התאימה."""
    agg: dict = {}
    for r in runs:
        for q, v in ((r.get("stats") or {}).get("queries") or {}).items():
            a = agg.setdefault(q, [0, 0, 0]); a[0] += 1; a[1] += int(v.get("new", 0) or 0); a[2] += int(v.get("fit", 0) or 0)
    return sorted(q for q, (n, new, fit) in agg.items() if n >= min_scans and new >= min_new and fit == 0)


def pick_queries(queries: list[str], n_locs: int, budget: int = 12, rot: int = 0) -> list[str]:
    """כמה שאילתות נכנסות לסריקה אחת (שאילתה × אזור ≤ budget). כשלא כולן נכנסות (הרבה אזורים/תפקידים),
    מסובבים בין סריקות כך שכל התפקידים מחופשים בתוך יום-יומיים. rot=0: הסדר הרגיל (בלי שינוי)."""
    per = max(1, budget // max(1, n_locs))
    if not ROTATE_QUERIES or len(queries) <= per or not rot:
        return queries[:per]
    start = (rot * per) % len(queries)
    return (queries[start:] + queries[:start])[:per]


def collect(plan: dict, per_search: int = 20, budget: int = 12) -> list[dict]:
    """JobSpy לפי התוכנית: עד 12 חיפושים (שאילתה × אזור). LinkedIn כמודעות ציבוריות בלבד."""
    from jobspy import scrape_jobs
    out = []
    locs = plan.get("locations") or ["Israel"]
    pairs = [(q, l) for q in pick_queries(plan.get("queries", []), len(locs), budget, plan.get("rot") or 0) for l in locs][:budget]
    for q, loc in pairs:
        if True:
            try:
                df = scrape_jobs(
                    site_name=["indeed", "linkedin"],  # Google Jobs לא מחזיר תוצאות משרתי ענן
                    search_term=q, location=loc, results_wanted=per_search, hours_old=24 * 7,
                    country_indeed="Israel", is_remote=bool(plan.get("remote_only")), distance=25,
                    google_search_term=f"{q} jobs in {loc}, Israel since last week",
                    description_format="markdown", linkedin_fetch_description=False,
                )
            except Exception as e:  # מקור אחד שנכשל לא מפיל את כל החיפוש
                act.log("hunter", f"החיפוש '{q}' ב{loc} נכשל ({type(e).__name__}). ממשיך הלאה.")
                continue
            act.log("hunter", f"LinkedIn + Indeed: '{q}' ב{loc} → {len(df)} משרות")
            for _, row in df.iterrows():
                r = row.to_dict()
                out.append({
                    "title": _clean(r.get("title")), "company": _clean(r.get("company")),
                    "location": _clean(r.get("location")) or loc, "url": _clean(r.get("job_url")),
                    "description": _clean(r.get("description"))[:6000], "source": _clean(r.get("site")),
                    "posted": _clean(r.get("date_posted")), "salary": salary_text(r),
                    "remote": bool(r.get("is_remote")) if _clean(r.get("is_remote")) else False,
                    "query": q, "logo": logo_url(r.get("company_logo")), "site": site_domain(r.get("company_url_direct")),
                })
    return out


# ── ניקוי, כפילויות, סינון ─────────────────────────────────────────────────────
def norm(s: str) -> str:
    return re.sub(r"[^a-z0-9א-ת]+", " ", (s or "").lower()).strip()


def job_id(j: dict) -> str:
    return "j-" + hashlib.sha1(f"{norm(j['company'])}|{norm(j['title'])}".encode()).hexdigest()[:10]


def dedupe(jobs: list[dict]) -> list[dict]:
    seen, out = set(), []
    for j in jobs:
        if not j.get("title") or not j.get("company"):
            continue
        k = job_id(j)
        if k in seen:
            continue
        seen.add(k); j["id"] = k; out.append(j)
    return out


def _year_hits(desc: str):
    """דרישות שנים אמיתיות בלבד: מדלגים על "For over 50 years, organizations..." (גיל החברה) ועל מספרים גדולים."""
    for m in YEARS_RE.finditer(desc or ""):
        n = int(m.group(1) or m.group(2))
        before = desc[max(0, m.start() - 22): m.start()]
        if n >= 15 or (re.search(r"(?:for|over|since|across)\s+(?:more\s+than\s+|over\s+)?$", before, re.I)
                       and not re.search(r"(?:minimum|least|require|need|have|with)\b", before, re.I)):
            continue
        yield n, m


def years_required(desc: str) -> list[int]:
    return [n for n, _ in _year_hits(desc)]


def years_phrase(desc: str) -> str:
    for _, m in _year_hits(desc):
        a, b = max(0, m.start() - 25), min(len(desc), m.end() + 35)
        while a > 0 and desc[a - 1].isalnum():          # לא לחתוך באמצע מילה
            a -= 1
        while b < len(desc) and desc[b].isalnum():
            b += 1
        return " ".join(desc[a:b].split())
    return ""


def too_senior(job: dict, plan: dict) -> bool:
    levels = set(plan.get("levels", []))
    if levels & {"student", "intern", "junior", "entry"} and "mid" not in levels and SENIOR_WORDS.search(job.get("title", "")):
        return True
    mx = plan.get("max_years")
    if mx:
        ys = years_required(job.get("description", ""))
        if ys and min(ys) > mx + 1:  # שנה אחת "מתיחה" מותרת: מודעות לג׳וניור כותבות לא פעם 2+ שנים
            return True
    return False


def ai_too_senior(r: dict, plan: dict, title: str = "") -> bool:
    """שנות הניסיון שה-AI קרא מהמודעה הן הקובעות (עם שנה מתיחה).
    seniority_ok=false נאכף רק כשאין מספר שנים — למשל ראש צוות או מנהל."""
    req = r.get("required_years", 0) or 0
    if req:
        return years_too_many(req, plan)
    if JUNIOR_TITLE.search(title):  # משרה שמוגדרת לג׳וניור/סטודנט ואין דרישת שנים — לא בכירה
        return False
    return not r.get("seniority_ok", True)


def years_have(plan: dict):
    """כמה שנות ניסיון נחשבות מול דרישת המודעה. מי שסימן טווח (1–2, 3–5): הקצה העליון של הטווח,
    כי "3–5" יכול להיות 5. בלי ניסיון (have_years=0): כמו קודם."""
    have = plan.get("have_years")
    if have is None:
        return plan.get("max_years")
    if CAP_BY_RANGE and have and plan.get("max_years") and plan["max_years"] > have:
        return plan["max_years"]
    return have


def note_stretch(r: dict, plan: dict) -> None:
    """מתיחה: שנה מעל מה שיש לך. כותבים את זה בגלוי בחוסרים."""
    req, have = r.get("required_years") or 0, years_have(plan)
    if have is not None and req > have:
        more = "קצת יותר ממה שיש לך, אבל שווה לנסות" if req - have == 1 else "יותר ממה שיש לך"
        r["gaps"] = [f"במודעה נדרשות {req} שנות ניסיון. {more}"] + r["gaps"][:1]


def years_too_many(req: int, plan: dict) -> bool:
    """שנות הניסיון שה-AI קרא מהמודעה, נאכפות בקוד: מעל המקסימום שלך + שנה אחת = לא מוצג."""
    mx = plan.get("max_years")
    return bool(mx) and req > mx + 1


def excluded(job: dict, plan: dict) -> bool:
    """כלל סינון שהמשתמש אישר: המילה מופיעה בכותרת (כמילה שלמה, בלי תלות ברישיות)."""
    t = " " + re.sub(r"[^\w.#+]+", " ", job.get("title", "").lower()) + " "
    return any(f" {w.lower()} " in t for w in plan.get("exclude_words") or [])


# מילים שמזהות תחום בכותרת. משרה שהכותרת שלה בבירור מתחום אחר (ובלי אף מילה מהתחום של המשתמש)
# לא נשלחת לדירוג AI: נמצא אצל גלעד — 40 דורגו, רובן 1.0–2.0, כלומר "לא התחום" ושרפו את תקציב הדירוג.
FIELD_WORDS = {
    "software": r"\b(software|developer|frontend|front[- ]end|backend|back[- ]end|full[- ]?stack|devops|sre|data scientist|data engineer|"
                r"machine learning|ml engineer|ai engineer|applied scientist|research scientist|qa|automation engineer|android|ios|react|java|python|\.net|node|web|cloud|cyber|security engineer|"
                r"מפתח|מפתחת|פיתוח תוכנה|בודק תוכנה|אוטומציה)\b",
    "mechanical": r"\b(mechanical|mechanic|cad|solidworks|hvac|mechatronics|manufacturing|production engineer|tooling|thermal|structural|"
                  r"מכונות|מכני|מכנית|ייצור|תיכון|שרטט|הנדסאי)\b",
    "electrical": r"\b(electrical|electronics|hardware|asic|fpga|rf|pcb|vlsi|analog|chip|board design|חשמל|אלקטרוניקה|חומרה)\b",
    "design": r"\b(designer|graphic|art director|creative director)\b|מעצב|מעצבת|גרפיקאי|גרפיקאית|אינפוגרפיקאי",
    "business": r"\b(sales|account executive|account manager|business development|marketing|recruiter|talent|hr|human resources|finance|"
                r"accountant|controller|bookkeeper|customer success|customer support|legal|lawyer|paralegal|procurement|buyer|office manager|"
                r"secretary|receptionist|מכירות|שיווק|גיוס|משאבי אנוש|הנהלת חשבונות|רואה חשבון|מזכיר|מזכירה|שירות לקוחות|נציג)\b",
}
DOMAIN_FIELD = {"פיתוח תוכנה": "software", "הנדסת מכונות": "mechanical", "עיצוב UI/UX וגרפי": "design", "ניהול מוצר": "product"}
# 9.12: מילות "התחום שלי" בלבד. לא נכנס ל-FIELD_WORDS כדי לא לשנות את הסינון של משתמשים אחרים (שם MGMT_WORDS מטפל)
MINE_ONLY = {"product": r"\b(product manager|product owner|product lead|head of product|director of product|vp,? product|"
                        r"product analyst|product operations|group product manager|chief product officer|cpo)\b|מנהל(?:\.?ת)? מוצר|ניהול מוצר"}
# "Designer" לבד לא מספיק לעיצוב: Mechanical Designer, Board Design, UI Developer, Game/Fashion/Interior Designer הם מקצוע אחר
DESIGN_MINE = FIELD_WORDS["design"] + r"|\b(ux|ui|visual|motion|researcher)\b|עיצוב"   # למעצב: גם UX Researcher, UX Writer
DESIGN_NOT = r"\b(engineer|developer|mechanical|industrial|hardware|board|chip|asic|fpga|rf|electrical|interior design\w*|fashion designer|games? designer|level designer|instructional)\b|כימ"
# סבב ב (16.11): ניהול, לקוחות ולוגיסטיקה הגיעו לסטודנט מכונות (Head of Account Management, Logistic SME, Technical PM).
# לא מסונן כשבכותרת יש מילה מהתחום של המשתמש או מהתפקידים שבחר
OFF_FIELD_MGMT = True   # מתג חזרה
MGMT_WORDS = (r"\b(project manager|program manager|product manager|account management|customer operations|"
              r"logistics? (?:subject matter expert|manager|coordinator|specialist|officer)|supply chain)\b|מנהל(?:\.?ת)? מוצר|מנהל(?:\.?ת)? פרויקט|לוגיסטיק")


def off_field(job: dict, plan: dict) -> bool:
    """כותרת שבבירור מתחום אחר. פועל רק כשכל התחומים של המשתמש מוכרים (תחום מותאם אישית: לא מסננים, כדי לא לפספס)."""
    doms = plan.get("domains") or [plan.get("domain") or "פיתוח תוכנה"]
    mine = {DOMAIN_FIELD.get(d) for d in doms}
    if None in mine:
        return False
    t = (job.get("title") or "").lower()
    if mine == {"design"} and re.search(DESIGN_NOT, t):
        return True
    if any(re.search(DESIGN_MINE if f == "design" else FIELD_WORDS.get(f) or MINE_ONLY[f], t) for f in mine):
        return False
    if any(w for w in (plan.get("titles") or []) if w.lower() in t):
        return False
    return any(re.search(rx, t) for f, rx in FIELD_WORDS.items() if f not in mine) or (OFF_FIELD_MGMT and bool(re.search(MGMT_WORDS, t))
                                                                                       and not _shares_role_word(t, plan))


GENERIC_ROLE = {"engineer", "developer", "junior", "senior", "student", "graduate", "manager", "lead", "intern", "מהנדס", "מפתח", "סטודנט"}


def _shares_role_word(t: str, plan: dict) -> bool:
    """תפקיד ניהולי שמכיל מילה מהתפקידים שבחר בשאלון (R&D Project Manager למי שבחר R&D) נשאר. הוא יכול לערוך בשאלון."""
    rx = r"[a-z][a-z&+#.]+|[א-ת]{2,}"
    mine = {w for x in (plan.get("titles") or []) + (plan.get("heads") or []) + (plan.get("extra_titles") or [])
            for w in re.findall(rx, x.lower())} - GENERIC_ROLE
    return bool(mine & set(re.findall(rx, t)))


# פוסט ב-LinkedIn שנאסף כמשרה ("Would LOVE to join Cross River!!"): בלי מילת תפקיד, ונשמע כמו פוסט. כלל צר בכוונה:
# נבדק על 104 כותרות אמיתיות, ורק הפוסט נתפס (משרות כמו "Firmware Embedded - MSP" נשארות)
POST_FILTER = True   # מתג חזרה (16.11)
QUEUE_REFILTER = True   # מתג חזרה (16.11): הכללים חלים גם על משרות שמחכות בתור (nightly)
ROLE_WORD = re.compile(r"\b(engineer|engineering|developer|programmer|analyst|scientist|designer|architect|manager|lead|specialist|"
                       r"technician|operator|intern|internship|student|tester|qa|devops|consultant|integrator|planner|assistant|"
                       r"researcher|associate|graduate|junior|senior)\b|מהנדס|מפתח|מתכנת|אנליסט|סטודנט|מנהל|טכנאי|מפעיל|שרטט|דרוש", re.I)
POSTISH = re.compile(r"!{2,}|^\W*(would|i'?m|i am|looking for|join us|we'?re|we are)\b", re.I)


def is_post(job: dict) -> bool:
    t = job.get("title") or ""
    return POST_FILTER and bool(POSTISH.search(t)) and not ROLE_WORD.search(t)


def prefilter(jobs: list[dict], plan: dict, seen_ids: set[str]) -> tuple[list[dict], dict]:
    stats = {"collected": len(jobs), "too_senior": 0, "already_seen": 0, "excluded": 0, "off_field": 0}
    keep, same = [], set()
    for j in jobs:
        if excluded(j, plan):
            stats["excluded"] += 1; continue
        if j["id"] in seen_ids:
            stats["already_seen"] += 1; continue
        if too_senior(j, plan):
            stats["too_senior"] += 1; continue
        if off_field(j, plan):
            stats["off_field"] += 1; continue
        if hands_on(j, plan):
            stats["hands_on"] = stats.get("hands_on", 0) + 1; continue
        if is_post(j):
            stats["post"] = stats.get("post", 0) + 1; continue
        k = same_key(j)
        if SAME_JOB_DEDUPE and k in same:
            stats["same_job"] = stats.get("same_job", 0) + 1; continue
        same.add(k)
        keep.append(j)
    return keep, stats


HANDS_ON = re.compile(r"\b(operator|technician|machinist|cnc)\b|מפעיל|טכנאי|כרסם|חרט|רתך|מרכיב", re.I)
ENGINEER = re.compile(r"\b(engineer|developer|designer|programmer|scientist|analyst)\b|מהנדס|מתכנן|מפתח", re.I)


def hands_on(job: dict, plan: dict) -> bool:
    """משרת מפעיל/טכנאי (בלי מהנדס/מפתח בכותרת) — יורדת אם בשאלון לא נבחר תפקיד כזה (תפקידים או "תפקיד אחר").
    לפי השאלון בלבד: ניסיון קודם כטכנאי בקורות החיים הוא עבר, לא יעד. נבדק בהרצת ניסיון: 0 משרות שנשמרו נפגעו."""
    if not HANDS_ON_FILTER:
        return False
    t = job.get("title") or ""
    mine = " ".join((plan.get("titles") or []) + (plan.get("heads") or []) + (plan.get("extra_titles") or []))
    return bool(HANDS_ON.search(t)) and not ENGINEER.search(t) and not HANDS_ON.search(mine)


def same_key(job: dict) -> tuple:
    """אותה חברה + אותה כותרת אחרי הסרת מספרים, קודי משרה וסימנים (InfinityLabs פרסמו 3 כמעט זהות)."""
    t = re.sub(r"\b[a-z]{0,4}[-_ ]?\d[\w-]*", " ", (job.get("title") or "").lower())   # קודי משרה: 7361, JB-5570, R-243003
    t = re.sub(r"[^a-zא-ת]+", " ", t).split()
    return ((job.get("company") or "").strip().lower(), " ".join(w for w in t if len(w) > 1))


def cheap_rank(j: dict, plan: dict, cv: str) -> int:
    """מיון ראשוני בלי AI כדי לבחור את מי שווה לדרג: חפיפת מילים בין קורות החיים למודעה."""
    words = {w for w in re.findall(r"[a-z][a-z+#.]{1,}", cv.lower()) if len(w) > 2}
    text = (j["title"] + " " + j.get("description", "")).lower()
    s = sum(1 for w in words if w in text)
    if any(t.lower() in j["title"].lower() for t in plan.get("titles", [])):
        s += 5
    from agent_core.taste import boost   # הטעם האישי: מה המשתמש שומר ועל מה מדלג
    if WEAK_LAST and (j.get("query") or j.get("source")) in set(plan.get("weak_queries") or []):
        s -= 1000   # שאילתה/מקור שלא הביאו אף התאמה בסריקות האחרונות: לסוף התור (עדיין מדורגות אם נשאר מקום)
    return s + boost(j, plan.get("taste"))


# ── השלמת תיאור מהעמוד הציבורי של המשרה ──────────────────────────────────────
def _html_text(html: str) -> str:
    import html as H
    html = re.sub(r"<(br|/p|/li|/div|/h\d)[^>]*>", "\n", html, flags=re.I)
    html = re.sub(r"<li[^>]*>", "• ", html, flags=re.I)
    txt = H.unescape(re.sub(r"<[^>]+>", "", html))
    return re.sub(r"\n\s*\n+", "\n", txt).strip()


_LAST_LI = [0.0]


def _li_get(url: str):
    """בקשה ל-LinkedIn בקצב מתון. הוא חוסם (429) כשמגיעות הרבה בקשות מהר משרתי ענן."""
    import httpx, time
    wait = 1.6 - (time.time() - _LAST_LI[0])
    if wait > 0:
        time.sleep(wait)
    _LAST_LI[0] = time.time()
    return httpx.get(url, timeout=15, follow_redirects=True,
                     headers={"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/124 Safari/537.36",
                              "Accept-Language": "en-US,en;q=0.9"})


def _li_desc(html: str) -> str:
    mm = re.search(r'show-more-less-html__markup[^>]*>(.*?)</div>', html, re.S)
    if mm:
        return _html_text(mm.group(1))
    mm = re.search(r'"description"\s*:\s*"((?:[^"\\]|\\.)*)"', html)  # JSON-LD בעמוד הציבורי
    if mm:
        try:
            return _html_text(json.loads('"' + mm.group(1) + '"'))
        except ValueError:
            pass
    return ""


def enrich(job: dict, tries: tuple[float, ...] = (0, 5, 12)) -> dict:
    """מודעות LinkedIn מגיעות בלי תיאור. מביאים אותו מהעמוד הציבורי של המשרה (בלי התחברות).
    אם LinkedIn חוסם — מחכים ומנסים שוב, ואז דרך עמוד המשרה עצמו."""
    if len(job.get("description", "")) >= 300 or "linkedin.com/jobs/view/" not in job.get("url", ""):
        return job
    m = re.search(r"/jobs/view/(?:[^/?]*-)?(\d+)", job["url"])
    if not m:
        return job
    import time
    urls = [f"https://www.linkedin.com/jobs-guest/jobs/api/jobPosting/{m.group(1)}",
            f"https://www.linkedin.com/jobs/view/{m.group(1)}"]
    last = ""
    for i, delay in enumerate(tries):
        if delay:
            time.sleep(delay)
        for u in urls:
            try:
                r = _li_get(u)
                last = str(r.status_code)
                if r.status_code == 200:
                    d = _li_desc(r.text)
                    if len(d) >= 300:
                        job["description"] = d[:6000]
                        return job
                elif r.status_code in (404, 410):
                    return job
            except Exception as e:  # noqa: BLE001
                last = type(e).__name__
    print(f"[דורון] לא הצלחתי להביא תיאור: {job['title']} ({last})")
    return job


def has_full_ad(job: dict) -> bool:
    return len(job.get("description", "")) >= 300


# ── דירוג ב-AI ─────────────────────────────────────────────────────────────────
RANK_PROMPT = """You rate how well a job fits a candidate. Use ONLY facts written in the CV, the preferences and the job ad.
Never invent experience, numbers or requirements.

CANDIDATE CV:
{cv}

CANDIDATE PREFERENCES:
{prefs}

JOB: {title} at {company} ({location})
{desc}

How to judge:
1. Split the ad into CORE requirements (under "Requirements", "Must", "What you bring", "You have") and NICE-TO-HAVE
   (anything marked "advantage", "a plus", "bonus", "nice to have", "also valuable", "preferred").
   Missing nice-to-have items lower the score by at most 0.3 in total. Missing CORE items matter most.
2. "required_years": the minimum years of professional work experience the ad demands as a CORE requirement
   (e.g. "3+ years of experience" -> 3, "2-4 years" -> 2). 0 if the ad asks for none or is for students/juniors.
   Years of a degree or "years of hands-on with X in projects" do not count as work years.
3. For juniors and students, personal, academic and side projects written in the CV DO count as hands-on experience
   with the technologies they use.
4. If the ad needs no prior job and asks for skills the CV shows (in projects too), the score should be high (4+).

5. A tech stack the team "works with" or "our stack" is not a requirement unless the ad says the candidate must know it.
6. Tag every CORE requirement with a "kind":
   - "skill": knowing a technology, tool, method or subject (Python, CAD, SQL, statistics). Projects and courses CAN meet it.
   - "work": professional work experience in a role, industry or setting ("experience as a backend developer",
     "proven industry experience", "experience in a production environment", "X years in ..."). ONLY paid jobs written in the CV
     can meet it. Personal, academic or side projects NEVER meet a "work" requirement.
   - "degree": a degree, diploma or certification.
   A skill the ad repeats or puts first is "key": true.
   Tag every CORE requirement with a "src": "ad" if the ad writes it as a requirement (under Requirements / Must / You have,
   or says required / must, or it is in the job title); "guess" if the ad does not write it and you only assume it is needed.
7. "level": the seniority the job is written for: "student", "junior", "mid" or "senior".

Return JSON only:
{{"core": [every CORE requirement, short Hebrew noun phrase of 2-6 words (e.g. "ניסיון של שנתיים בפיתוח Backend", "תואר במדעי המחשב", "אנגלית ברמה גבוהה"); technology, tool and product names stay in English exactly as in the ad (e.g. "Python", "React", "SolidWorks"), each {{"req": "...", "kind": "skill|work|degree", "key": true/false, "src": "ad|guess", "met": true/false}}
   — a skill is met if the CV shows it in a job OR a project OR a course; a work requirement only by a paid job in the CV],
  "level": "student|junior|mid|senior",
  "nice": [every NICE-TO-HAVE item, 1-4 words in Hebrew, technology names in English as in the ad, each {{"req": "...", "met": true/false}}],
  "nice_missing": integer (how many NICE-TO-HAVE items the CV does not show),
  "wrong_field": true/false (true only if the job is in a different profession than the CV, e.g. sales, cyber research, hardware),
  "fit": number 1.0-5.0 with one decimal,
  "required_years": integer,
  "reasons": [up to 3 short reasons. Each names ONE fact that is written in the CV (a project name, job, course or tool) and the requirement it matches. No praise and no claims the CV does not state],
  "gaps": [up to 2 CORE requirements written in the ad that the CV does not show; only nice-to-have if no core gaps. Write ONLY the requirement as a short noun phrase (e.g. "ניסיון ב-Java", "Design Patterns"), never a sentence about the CV or the candidate],
  "seniority_ok": true/false (false if the ad clearly needs more work experience than the candidate has),
  "about": {{"role": "2-3 short sentences: what this person will actually do day to day and with whom, from the ad (not the company's marketing text)",
            "company": "1-2 short sentences: what the company does, for whom, and what the team works on. Size or stage only if the ad states it",
            "highlights": [up to 4 tags of 2-4 words, ONLY facts written in the ad that a candidate would care about: work model (hybrid, remote), team, product, main technology, published salary, a notable perk]}}}}
Write reasons, gaps and "about" in natural, fluent Hebrew (as a native Israeli recruiter would), max 12 words per reason or gap.
Keep technology, project and company names in English, spelled exactly as they appear in the CV or ad.
Do not use location as a reason. Never add anything to "about" that the ad does not say.
Write "about" in neutral Hebrew noun phrases (e.g. "פיתוח שירותי Backend", "עבודה מול לקוחות"): no "you", no "the candidate", no gendered verbs. Use common Hebrew words; when unsure of a Hebrew term keep the English term as in the ad (e.g. roadmap, validation). Highlights are in Hebrew and never repeat the job title, location or seniority (shown elsewhere).
Scale: 5 = almost every core requirement is shown in the CV and the level fits; 3 = partial match or a level gap; 1 = wrong field."""


def parse_rating(text: str) -> dict | None:
    m = re.search(r"\{.*\}", text or "", re.S)
    if not m:
        return None
    try:
        d = json.loads(m.group(0))
        fit = round(max(1.0, min(5.0, float(d.get("fit", 0)))), 1)
        clip = lambda xs, n: [str(x).strip()[:140] for x in (xs or []) if str(x).strip()][:n]
        return {"fit": fit, "reasons": clip(d.get("reasons"), 3), "gaps": clip(d.get("gaps"), 2),
                "seniority_ok": bool(d.get("seniority_ok", True)), "required_years": d.get("required_years", 0),
                "core": [c for c in (d.get("core") or []) if isinstance(c, dict) and c.get("req")][:15],
                "nice": [c for c in (d.get("nice") or []) if isinstance(c, dict) and c.get("req")][:8],
                "nice_missing": d.get("nice_missing", 0), "wrong_field": bool(d.get("wrong_field", False)),
                "level": str(d.get("level") or "").lower(), "about": about_of(d.get("about"))}
    except (ValueError, TypeError):
        return None


def about_of(a) -> dict | None:
    """תקציר המשרה מתוך תשובת הדירוג: תפקיד (2–3 משפטים), חברה (1–2), עד 4 תגיות. ריק או לא תקין → None."""
    if not isinstance(a, dict):
        return None
    t = lambda x, n: re.sub(r"\s+", " ", str(x or "")).strip()[:n]
    out = {"role": t(a.get("role"), 420), "company": t(a.get("company"), 260),
           "highlights": [t(x, 40) for x in (a.get("highlights") or []) if t(x, 40)][:4]}
    return out if out["role"] or out["company"] else None


ABOUT_PROMPT = """Summarize this job ad for a candidate, in natural, fluent Hebrew. Use ONLY what the ad says.
Keep technology, product and company names in English, spelled exactly as in the ad.

JOB: {title} at {company}
{desc}

Return JSON only:
{{"role": "2-3 short sentences: what this person will actually do day to day and with whom (not the company's marketing text)",
  "company": "1-2 short sentences: what the company does, for whom, and what the team works on. Size or stage only if the ad states it",
  "highlights": [up to 4 tags of 2-4 words, ONLY facts written in the ad that a candidate would care about: work model, team, product, main technology, published salary, a notable perk]}}
Write "about" in neutral Hebrew noun phrases (e.g. "פיתוח שירותי Backend", "עבודה מול לקוחות"): no "you", no "the candidate", no gendered verbs. Use common Hebrew words; when unsure of a Hebrew term keep the English term as in the ad (e.g. roadmap, validation). Highlights are in Hebrew and never repeat the job title, location or seniority (shown elsewhere)."""


def summarize(card: dict) -> dict | None:
    """9.12: תקציר למשרה שדורגה לפני שהיה תקציר (מילוי חד-פעמי למשרות שמחכות בתור). קריאה קצרה אחת."""
    ad = (card.get("ad") or "")[:3500]
    if len(ad) < 300:
        return None
    raw = chat("hunter", "about_job", [{"role": "user", "content": ABOUT_PROMPT.format(title=card.get("title", ""), company=card.get("co", ""), desc=ad)}],
               tier="judge", max_tokens=400, temperature=0)
    m = re.search(r"\{.*\}", raw or "", re.S)
    try:
        return ground_about(about_of(json.loads(m.group(0))), ad) if m else None
    except ValueError:
        return None


_DASH = re.compile(r"[\u2010\u2011\u2012\u00AD]")   # מקפים מיוחדים שהמודל כותב ("ב‑PayFlow") → מקף רגיל
_LOC_TAG = re.compile(r"מיקום|תל.?אביב|ירושלים|חיפה|הרצליה|רמת.?גן|פתח.?תקווה|רעננה|באר.?שבע|נתניה|יקנעם|רחובות|location|"
                      r"סיניור|ג'?וניור|בכיר|senior|junior|תפקיד מוביל", re.I)


def tidy(t: str) -> str:
    """ניקוי טקסט מהמודל לפני תצוגה: מקפים מיוחדים, רווחים כפולים, רווח לפני סימן פיסוק."""
    t = _DASH.sub("-", str(t or ""))
    return re.sub(r"\s+([,.;:)])", r"\1", re.sub(r"\s{2,}", " ", t)).strip()


def ground_about(a: dict | None, ad: str) -> dict | None:
    """9.12: כל שם באנגלית בתקציר חייב להופיע במודעה (כמו grounded). משפט או תגית שלא עוברים — נמחקים."""
    if not a:
        return None
    ok = lambda x: bool(x) and bool(grounded([x], ad))   # TODO: בדיקה לפי משפט, כדי שמשפט אחד שגוי לא ימחק את כל התיאור
    out = {"role": tidy(a["role"]) if ok(a.get("role")) else "", "company": tidy(a["company"]) if ok(a.get("company")) else "",
           "highlights": [tidy(x) for x in a.get("highlights") or [] if ok(x) and _HEB.search(x) and not _LOC_TAG.search(x)][:4]}
    return out if out["role"] or out["company"] else None


def _met(c: dict) -> bool:
    return c.get("met") is True or str(c.get("met")).lower() == "true"


def _counted(c: dict) -> bool:
    """דרישה שהמודעה לא כותבת והמודל רק הניח ("guess") לא נכנסת לציון ולא לתקרת הניסיון (ברוח career-ops):
    ניחוש לא יכול להוריד משרה טובה. דירוגים ישנים בלי src נספרים כמו קודם."""
    return str(c.get("src") or "ad").lower() != "guess"


def computed_fit(r: dict) -> float:
    """ציון הכישורים מחושב בקוד מרשימת הדרישות המרכזיות, כדי שיהיה עקבי בין ריצות ובין מודלים (ברוח Huntr/Jobright:
    דרישות חובה שוקלות הכי הרבה, מילות מפתח מעט). דרישה מרכזית שחוזרת במודעה ("key") שוקלת כפול.
    דרישות ניסיון תעסוקתי לא נכנסות כאן: הן ממד נפרד (level_cap). יתרונות חסרים מורידים עד 0.3. מקצוע אחר — לכל היותר 2.0."""
    core = [c for c in r.get("core") or [] if (c.get("kind") or "skill") != "work" and _counted(c)]
    if r.get("nice"):
        r["nice_missing"] = sum(1 for c in r["nice"] if not _met(c))
    if not core:
        fit = r["fit"]
    else:
        w = lambda c: 2 if c.get("key") is True or str(c.get("key")).lower() == "true" else 1
        try:
            nice = max(0, int(float(r.get("nice_missing") or 0)))
        except (TypeError, ValueError):
            nice = 0
        fit = 1 + 4 * sum(w(c) for c in core if _met(c)) / sum(w(c) for c in core) - min(0.3, 0.1 * nice)
        if len(core) < 3:   # מעט דרישות כישורים = מדגם קטן ורועש (נמצא בכיול): משקללים עם ההערכה הכללית של המודל
            fit = (fit * len(core) + float(r["fit"]) * (3 - len(core))) / 3
    if r.get("wrong_field"):
        fit = min(fit, 2.0)
    return round(max(1.0, min(5.0, fit)), 1)


# ממד הניסיון: תקרות בקוד. כישורים מפרויקטים לא מכסים על דרישה לניסיון בעבודה.
CAP_SHORT_1 = 3.8     # המודעה דורשת שנה אחת יותר ממה שיש לך (לפי Jobright: פער של שנה הוא קל)
CAP_SHORT_2 = 3.3     # שנתיים ומעלה יותר ממה שיש לך: מתחת לסף ההצגה (3.5). משרה ששמרת נשארת, עם הציון האמיתי
CAP_WORK_GAP = 3.6    # דרישה לניסיון תעסוקתי (בלי מספר שנים) שלא מופיעה בקורות החיים
CAP_LEVEL = 3.3       # משרה שנכתבה ל-mid/senior, ואתה סטודנט או ג׳וניור
LEVEL_HE = {"short": "דורשת יותר ניסיון", "work": "דורשת ניסיון בעבודה", "level": "רמה בכירה יותר"}


def level_cap(r: dict, plan: dict, title: str = "") -> None:
    """מחיל את תקרת הניסיון על r["fit"] ושומר r["level_gap"] (לתגית בכרטיס) ו-r["dims"] (פירוק הציון)."""
    junior_title = bool(JUNIOR_TITLE.search(title or ""))
    levels = set(plan.get("levels") or [])
    early = bool(levels & {"student", "intern", "junior", "entry"}) and "mid" not in levels
    req = r.get("required_years") or 0
    have = years_have(plan)
    work = [c for c in r.get("core") or [] if c.get("kind") == "work" and _counted(c)]
    gap, cap = "", 5.0
    if have is not None and req > have:
        gap, cap = "short", CAP_SHORT_1 if req - have == 1 else CAP_SHORT_2
    if gap != "short" and work and not all(_met(c) for c in work) and not junior_title:
        gap, cap = "work", CAP_WORK_GAP
    if early and r.get("level") in ("mid", "senior") and not junior_title and cap > CAP_LEVEL:
        gap, cap = "level", CAP_LEVEL
    skills = [c for c in r.get("core") or [] if (c.get("kind") or "skill") != "work" and _counted(c)]
    r["dims"] = {"skills": f"{sum(1 for c in skills if _met(c))}/{len(skills)}", "level": gap or "ok", **req_view(r)}
    if gap:
        r["level_gap"] = gap
        if r["fit"] > cap:
            r["fit"] = cap


_ADV = re.compile(r"\s*[-,]?\s*(is\s+)?(an?\s+)?(advantage|plus|יתרון)\.?$", re.I)


def req_view(r: dict) -> dict:
    """לפירוט המשרה: דרישות החובה מהמודעה והיתרונות, שם קצר וסימון אם יש. gn = כל דרישות החובה מתקיימות,
    אז מה ש"חסר" בכרטיס הוא רק יתרון."""
    core = [c for c in r.get("core") or [] if _counted(c)]
    # 10.12: המודל לפעמים כותב "M.Sc. advantage". הכותרת "יתרון" כבר אומרת את זה
    row = lambda c: [_ADV.sub("", tidy(c["req"]))[:56], 1 if _met(c) else 0]   # 9.12: הדרישות בעברית, קצת יותר ארוכות
    nice = [n for n in r.get("nice") or [] if not (GAP_FIX and SOFT_GAP.search(str(n.get("req") or "")))]   # כישור רך אינו "יתרון" שאפשר לבדוק
    return {"req": [row(c) for c in core][:10], "nice": [row(c) for c in nice][:8],
            "gn": bool(core) and all(_met(c) for c in core)}


# מתג (17.11): לשלוח לדירוג רק את החלקים שקובעים התאמה. calibrate 17.11: רק 5% פחות תווים, ההפרדה לא השתנתה (0.35),
# 6/17 משרות זזו חצי נקודה. נשאר כבוי. TODO: לבדוק שוב רק אם המכסה תהיה צוואר בקבוק.
AD_CORE = False
_AD_DROP = re.compile(r"^(about (?!(the |this |our )?(role|job|position|opportunity|you|team)\b)|who we are|our (story|mission|culture|company)|why (join|work)|"
                      r"what we offer|we offer|benefits|perks|compensation( and| &) benefits|equal (employment )?opportunit|eeo|"
                      r"privacy|diversity|life at|על החברה|מי אנחנו|מה אנחנו מציעים|אנחנו מציעים|הטבות|למה (לעבוד|להצטרף))", re.I)
_AD_HEAD = re.compile(r"^[^.!?]{2,60}:?$")
_AD_EEO = re.compile(r"equal opportunity employer|without regard to (race|religion)|reasonable accommodation", re.I)


def ad_core(desc: str) -> str:
    """המודעה בלי "על החברה", הטבות והצהרות משפטיות. כותרת שנשמטת מוחקת את החלק עד הכותרת הבאה.
    אם נשאר מעט מדי (פחות מ-200 תווים) — המודעה המקורית, כדי לא לאבד דרישות."""
    desc = desc or ""
    out, drop, cut = [], False, False
    for ln in desc.split("\n"):
        t = ln.strip().strip("*#•-– ").strip()
        bullet = re.match(r"\s*([-•–]|\*(?!\*)|\d+[.)])\s", ln)  # שורת רשימה היא לא כותרת
        if t and not bullet and _AD_HEAD.match(t) and len(t.split()) <= 7:
            drop = bool(_AD_DROP.match(t))
        if drop or _AD_EEO.search(t):
            cut = True
            continue
        out.append(ln)
    core = re.sub(r"\n{3,}", "\n\n", "\n".join(out)).strip()
    return core if cut and len(core) >= 200 else desc


# ── 9.12: ניתוח מודעה משותף. דרישות המשרה (core בלי met, nice, level, required_years) לא תלויות במשתמש.
# המשתמש הראשון מדורג כרגיל (בלי עלות נוספת), והדרישות נשמרות בכרטיס (adx). משתמש נוסף שרואה את אותה משרה
# מקבל דירוג התאמה בלבד מול הדרישות האלה — בלי המודעה בפרומפט, כ-35% פחות טוקנים, ודרישות זהות לכולם.
# מתג חזרה. הופעל רק אחרי השוואת איכות (scripts/shared_ad_check.py): ראה הערה ליד הערך.
SHARED_AD = False
AD_LOOKUP = None   # nightly מחבר: job_id → adx שמור אצל משתמש אחר (cloud_store.shared_ad)

MATCH_PROMPT = """You rate how well a job fits a candidate. Use ONLY facts written in the CV and the preferences.
Never invent experience or numbers. The job's requirements were already extracted from the full ad and are given below.

CANDIDATE CV:
{cv}

CANDIDATE PREFERENCES:
{prefs}

JOB: {title} at {company} ({location}). Written for level: {level}. Minimum years of work the ad demands: {years}.
CORE REQUIREMENTS (numbered, from the ad):
{core}
NICE-TO-HAVE (from the ad):
{nice}

How to judge:
1. For each CORE requirement decide "met":
   - kind "skill": met if the CV shows it in a job OR a project OR a course.
   - kind "work": met ONLY by a paid job written in the CV. Personal, academic or side projects never meet it.
   - kind "degree": met only if the CV states that degree, diploma or certification (or a higher one in the same field).
2. For juniors and students, personal, academic and side projects written in the CV DO count as hands-on experience
   with the technologies they use. If the job needs no prior job and the CV shows the skills (in projects too), the score should be high (4+).
3. Missing nice-to-have items lower the score by at most 0.3 in total. Missing CORE items matter most.

Return JSON only:
{{"met": [true/false for each CORE requirement, in the same order],
  "nice_met": [true/false for each NICE-TO-HAVE item, in the same order],
  "wrong_field": true/false (true only if the job is in a different profession than the CV, e.g. sales, cyber research, hardware),
  "fit": number 1.0-5.0 with one decimal,
  "reasons": [up to 3 short reasons. Each names ONE fact that is written in the CV (a project name, job, course or tool) and the requirement it matches. No praise and no claims the CV does not state],
  "gaps": [up to 2 CORE requirements above that the CV does not show; only nice-to-have if no core gaps. Write ONLY the requirement as a short noun phrase (e.g. "ניסיון ב-Java", "Design Patterns"), never a sentence about the CV or the candidate],
  "seniority_ok": true/false (false if the job clearly needs more work experience than the candidate has)}}
Write reasons and gaps in natural, fluent Hebrew (as a native Israeli recruiter would), max 12 words each.
Keep technology, project and company names in English, spelled exactly as they appear in the CV or the requirements.
Do not use location as a reason.
Scale: 5 = almost every core requirement is shown in the CV and the level fits; 3 = partial match or a level gap; 1 = wrong field."""


def ad_part(r: dict) -> dict:
    """החלק שלא תלוי במשתמש מתוך דירוג מלא. נשמר בכרטיס (adx) עם גרסת הדירוג."""
    return {"core": [{k: c.get(k) for k in ("req", "kind", "key", "src")} for c in r.get("core") or []],
            "nice": [{"req": n.get("req")} for n in r.get("nice") or []], "level": r.get("level") or "",
            "required_years": r.get("required_years") or 0, "about": r.get("about"), "v": RATING_V}


def adx_ok(adx) -> bool:
    return isinstance(adx, dict) and adx.get("v") == RATING_V and bool(adx.get("core"))


def parse_match(text: str, adx: dict) -> dict | None:
    """תשובת ההתאמה + הדרישות השמורות = אותו מבנה כמו parse_rating. מספר תשובות לא תואם → None (דירוג מלא)."""
    m = re.search(r"\{.*\}", text or "", re.S)
    if not m:
        return None
    try:
        d = json.loads(m.group(0))
        met, nm = d.get("met"), d.get("nice_met") or []
        if not isinstance(met, list) or len(met) != len(adx["core"]):
            return None
        tf = lambda v: v is True or str(v).lower() == "true"
        clip = lambda xs, n: [str(x).strip()[:140] for x in (xs or []) if str(x).strip()][:n]
        nice = [{**n, "met": tf(nm[i]) if i < len(nm) else False} for i, n in enumerate(adx.get("nice") or [])]
        return {"fit": round(max(1.0, min(5.0, float(d.get("fit", 0)))), 1), "reasons": clip(d.get("reasons"), 3),
                "gaps": clip(d.get("gaps"), 2), "seniority_ok": bool(d.get("seniority_ok", True)),
                "required_years": adx.get("required_years") or 0,
                "core": [{**c, "met": tf(met[i])} for i, c in enumerate(adx["core"])], "nice": nice,
                "nice_missing": sum(1 for n in nice if not n["met"]), "wrong_field": bool(d.get("wrong_field", False)),
                "level": str(adx.get("level") or "").lower(), "about": adx.get("about"), "shared": True}
    except (ValueError, TypeError):
        return None


def rate(job: dict, cv: str, prefs: str) -> dict | None:
    desc = job.get("description", "")
    if AD_CORE:
        desc = ad_core(desc)
    adx = None
    if SHARED_AD and AD_LOOKUP and job.get("id"):
        try:
            adx = AD_LOOKUP(job["id"])
        except Exception:  # noqa: BLE001  חיפוש שנכשל = דירוג מלא, כמו קודם
            adx = None
    if adx_ok(adx):
        core = "\n".join(f"{i + 1}. {c['req']} (kind: {c.get('kind') or 'skill'}{', key' if c.get('key') else ''}"
                         f"{', assumed (not written in the ad)' if str(c.get('src')) == 'guess' else ''})" for i, c in enumerate(adx["core"]))
        nice = "\n".join(f"{i + 1}. {n['req']}" for i, n in enumerate(adx.get("nice") or [])) or "(none)"
        mp = MATCH_PROMPT.format(cv=cv[:5000], prefs=prefs, title=job["title"], company=job["company"], location=job["location"],
                                 level=adx.get("level") or "unknown", years=adx.get("required_years") or 0, core=core, nice=nice)
        r = parse_match(chat("hunter", "rate_job_shared", [{"role": "user", "content": mp}], tier="judge", max_tokens=1200, temperature=0), adx)
        if r:
            return _finish(r, job, cv, desc)
    prompt = RANK_PROMPT.format(cv=cv[:5000], prefs=prefs, title=job["title"], company=job["company"],
                                location=job["location"], desc=(desc[:3500] or "(no description available)"))
    r = parse_rating(chat("hunter", "rate_job", [{"role": "user", "content": prompt}], tier="judge", max_tokens=2200, temperature=0))
    if r is None:  # תשובה שנחתכה או לא בפורמט — ניסיון נוסף אחד
        r = parse_rating(chat("hunter", "rate_job_retry", [{"role": "user", "content": prompt + "\n\nReturn ONLY the JSON object, nothing else."}],
                              tier="judge", max_tokens=2200, temperature=0))
    if r is None:
        act.log("hunter", f"לא הצלחתי לדרג את {job['title']} ב-{job['company']}. אנסה בריצה הבאה.")  # בלי json_mode: חלק מהמודלים נכשלים בו
        return None
    r = _finish(r, job, cv, desc)
    r["adx"] = ad_part(r)   # לשיתוף עם משתמשים אחרים שיראו את אותה משרה (נשמר בכרטיס). אחרי בדיקת המקור של התקציר
    return r


def _finish(r: dict, job: dict, cv: str, desc: str) -> dict:
    """אותו עיבוד אחרי דירוג מלא או דירוג התאמה: ציון מחושב, סיבות מקורות החיים, חסרים מהמודעה."""
    try:
        r["required_years"] = int(float(r.get("required_years") or 0))
    except (TypeError, ValueError):
        r["required_years"] = 0
    r["fit_model"] = r["fit"]
    r["fit"] = computed_fit(r)
    act.debug(f"[דורון/אבחון] {job['title']} @ {job['company']}: fit={r['fit']} (model {r['fit_model']}, core {sum(1 for c in r['core'] if c.get('met'))}/{len(r['core'])}) "
              f"years={r['required_years']} shared={bool(r.get('shared'))} reasons={r['reasons']} gaps={r['gaps']} desc_len={len(desc)}")
    r["about"] = ground_about(r.get("about"), desc)   # תקציר = רק מה שכתוב במודעה
    r["reasons"] = grounded(r["reasons"], cv)        # סיבה = עובדה מקורות החיים
    r["gaps"] = grounded(r["gaps"], desc)             # חסר = דרישה שכתובה במודעה
    if CLEAN_REASONS:
        r["reasons"] = [x for x in r["reasons"] if cites_cv(x, cv)]
        r["gaps"] = [g for g in (gap_text(x) for x in r["gaps"]) if g]
    r["reasons"], r["gaps"] = [tidy(x) for x in r["reasons"]], [tidy(x) for x in r["gaps"]]
    if GAP_FIX:
        r["gaps"] = fix_gaps(r["gaps"], cv)
        if not r["reasons"] and r["fit"] >= 3.5:
            r["reasons"] = fallback_reasons(r.get("core") or [], cv)
    r["partial"] = len(desc) < 300
    if r["partial"]:
        r["gaps"] = []  # בלי המודעה המלאה אין לנו דרישות אמיתיות להשוות אליהן
    return r


LATIN = re.compile(r"[A-Za-z][A-Za-z0-9+#.\-]{2,}")

# מתג חזרה (22.11): "חסר" = שם הדרישה בלבד, וסיבה חייבת לצטט משהו שכתוב בקורות החיים.
# נמצא: "חסר: הקודמת לא מציינת ידע בתבניות עיצוב", "סיבה: פורטפוליו חזק עם מותגים" (לא כתוב בקורות החיים)
CLEAN_REASONS = True
_GAP_LEAD = re.compile(r"^\s*(?:חסר[:\s]+|חוסר\s+|אין\s+(?:ל[וה]\s+)?|"
                       r"(?:קורות החיים|קו\"ח|הקודמת|המועמד(?:ת)?|היא|הוא|לא)\s+(?:לא\s+|אינ[והם]\s+)?(?:מציינ\w*|מרא\w*|מזכיר\w*|כולל\w*|מפרט\w*|מופיע\w*)\s+(?:על\s+)?)")
_HE_WORD = re.compile(r"[\u0590-\u05FF]{4,}")


def gap_text(g: str) -> str:
    """'הקודמת לא מציינת ידע בתבניות עיצוב' → 'ידע בתבניות עיצוב'. 'חוסר ניסיון ב-X' → 'ניסיון ב-X'."""
    g = str(g or "").strip().rstrip(".")
    for _ in range(3):
        n = _GAP_LEAD.sub("", g, count=1).strip()
        if n == g:
            break
        g = n
    return g


# ── 9.12: בדיקת "מה חסר" על 154 משרות שהוצגו (gaps_audit.yml): 34% מהחסרים באנגלית ("Cybersecurity domain knowledge"),
# חסר שהוא כישור רך ("Strong interpersonal skills"), חסר שכתוב בקורות החיים (Java), ומשרה "מתאימה" בלי אף סיבה. מתג חזרה
GAP_FIX = True
SOFT_GAP = re.compile(r"interpersonal|communication skills|team ?player|self.?motivat|proactive|fast learner|quick learner|detail.?oriented|"
                      r"passion|can.?do|positive attitude|work ethic|problem.?solving|תקשורת בין.?אישית|יחסי אנוש|עבודת צוות|מוטיבציה|יוזמה|תודעת שירות|ראש גדול|"
                      r"יכולת למידה|למידה מהירה|יכולת ביטוי|מיומנויות תקשורת|כישורי תקשורת|תשוקה|פתרון בעיות|חשיבה יצירתית|עצמאות", re.I)
_GENERIC = re.compile(r"\b(experience|knowledge|years?|degree|background|understanding|familiarity|skills?|proven|hands[- ]on|"
                      r"professional|industry|domain|ability|working|strong|solid)\b", re.I)
_HEB = re.compile(r"[\u0590-\u05FF]")
_AND = lambda x: re.sub(r"\s+and\s+", " ו-", x.strip(" .,:;-"))
_ADJ = r"(?:proven |hands[- ]on |professional |industry |practical |strong |solid |relevant |previous |prior )*"
def _ROLE(x: str, prep: str | None = "") -> str:
    """ב-X / כ-X (תפקיד) / בתפקיד דומה."""
    x = x.strip(" .,:;-")
    if re.fullmatch(r"(?:a\s+)?(?:related|relevant|similar)\s+(?:role|position)", x, re.I):
        return " בתפקיד דומה"
    return f" כ-{_AND(x)}" if (prep or "").lower() == "as" else f" ב-{_AND(x)}"


_DEG = re.compile(r"^(?:a |an )?(bachelor'?s?|master'?s?|(?:b\.?sc|m\.?sc|b\.?a|m\.?a|ph\.?d)\.?)(?![a-z])(?:\s+degree)?\s*(?:in\s+)?(.*)$", re.I)
_GAP_HE = [   # תבניות נפוצות במודעות → עברית. מה שלא מתאים לאף תבנית (שם טכנולוגיה) נשאר כמו שהוא
    (re.compile(r"^(\d+)\+?\s*(?:years?|yrs?)\b(?:\s+of)?\s*" + _ADJ + r"(?:experience|background)?\s*(in|with|as|of|on)?\s*(?:an?\s+)?(.*?)\s*(?:experience|background)?$", re.I),
     lambda m: ("שנת ניסיון" if m[1] == "1" else f"{m[1]}+ שנות ניסיון") + (_ROLE(m[3], m[2]) if m[3].strip() else "")),
    (re.compile(r"^(.+?)\s+domain knowledge$", re.I), lambda m: f"ידע בתחום {_AND(m[1])}"),
    (re.compile(r"^" + _ADJ + r"(?:experience|background)\s+(in|with|as|of|on)\s+(?:an?\s+)?(.+)$", re.I), lambda m: "ניסיון" + _ROLE(m[2], m[1])),
    (re.compile(r"^(?:knowledge|understanding|familiarity)\s+(?:of|in|with)\s+(.+)$", re.I), lambda m: f"ידע ב-{_AND(m[1])}"),
    (re.compile(r"^" + _ADJ + r"(.+?)\s+(?:experience|background)$", re.I), lambda m: f"ניסיון ב-{_AND(m[1])}"),
    (re.compile(r"^(.+?)\s+(?:knowledge|skills?)$", re.I), lambda m: f"ידע ב-{_AND(m[1])}"),
]


def gap_he(g: str) -> str:
    """'QA automation experience' → 'ניסיון ב-QA automation'. חסר שכבר בעברית או שם טכנולוגיה — בלי שינוי."""
    if _HEB.search(g):
        return g
    m = _DEG.match(g.strip())
    if m:   # תואר: "B.Sc. Mechanical Engineering" → "תואר B.Sc. ב-Mechanical Engineering"
        d = m[1].strip()
        d = "ראשון" if d.lower().startswith("bachelor") else "שני" if d.lower().startswith("master") else d
        return f"תואר {d}" + (f" ב-{_AND(m[2])}" if m[2].strip() else "")
    if not _GENERIC.search(g):
        return g
    for rx, fn in _GAP_HE:
        m = rx.match(g.strip())
        if m:
            return fn(m)
    return g


def fix_gaps(gaps: list[str], cv: str) -> list[str]:
    """בלי כישורים רכים (אי אפשר לבדוק מקורות חיים), בלי מיומנות שכתובה בקורות החיים, בעברית, בלי כפילויות."""
    low, out = (cv or "").lower(), []
    for g in gaps:
        if SOFT_GAP.search(g):
            continue
        terms = LATIN.findall(g)
        if terms and not _HEB.search(g) and not _GENERIC.search(g) and not re.search(r"\d", g) and len(g.split()) <= 3 \
                and all(t.lower().strip(".-,;:()") in low for t in terms):
            continue   # "Java" כשהמילה Java בקורות החיים: המודל טעה. דרישת ניסיון ("3+ years Java") נשארת
        h_ = gap_he(g)
        if h_.lower() not in {x.lower() for x in out}:
            out.append(h_)
    return out


def fallback_reasons(core: list[dict], cv: str) -> list[str]:
    """משרה מתאימה בלי אף סיבה שעברה בדיקה: דרישות שהתקיימו ושכתובות בקורות החיים."""
    return [f"{c['req']}: כתוב בקורות החיים" for c in core if _met(c) and cites_cv(c.get("req", ""), cv)][:2]


def cites_cv(reason: str, cv: str) -> bool:
    """סיבה טובה מזכירה משהו שכתוב בקורות החיים: מונח באנגלית, או מילה בעברית שמופיעה בהם."""
    low = (cv or "").lower()
    return any(w.lower().strip(".-,;:()") in low for w in LATIN.findall(reason or "")) or \
        any(w in (cv or "") for w in _HE_WORD.findall(reason or ""))


def _norm_term(w: str) -> str:
    w = w.lower().strip(".-,;:()")
    for suf in (".js", ".py", "'s", "s"):
        if w.endswith(suf) and len(w) - len(suf) >= 2:
            w = w[: -len(suf)]
    return w.replace("-", "").replace(".", "")


def grounded(items: list[str], source: str) -> list[str]:
    """בדיקת מקור: כל שם באנגלית (טכנולוגיה, מוסד, חברה) חייב להופיע בטקסט המקור. אחרת המשפט נזרק.
    ההשוואה סלחנית לרישיות, רבים (LLMs/LLM), סיומות .js ומקפים — אבל לא ממציאה."""
    src_raw = source.lower()
    src_norm = re.sub(r"[\s\-.]", "", src_raw)
    def ok(w: str) -> bool:
        lw = w.lower().strip(".-,;:()")
        return lw in src_raw or _norm_term(w) in src_norm
    return [t for t in items if all(ok(w) for w in LATIN.findall(t))]


def prefs_text(plan: dict) -> str:
    note = (plan.get("taste") or {}).get("note")   # מהשימוש באפליקציה. רק הסבר: הדרישות עדיין נבדקות מול קורות החיים
    sw = plan.get("switch_from")
    # 9.12: מחליף תחום. בלי זה כל משרה בתחום החדש קיבלה 1.0–1.8 (הרצה יבשה). כנה: דרישה שמזכירה את התפקיד עצמו נשארת לא מתקיימת
    sw_note = ([f"CAREER SWITCHER: the candidate has years of paid work in another field ({sw}) and is moving into this one. "
                "That paid work DOES meet 'work' requirements that are not specific to this role (working with customers, "
                "leading cross-functional work, the same industry or kind of product). A requirement that names this role "
                "(e.g. 'years as a product manager') stays unmet. Do not treat the job as a wrong field because of the switch"]
               if sw and SWITCH_NOTE else [])
    return "; ".join(sw_note + plan.get("why", []) + ([f"From how they use the app, the candidate {note}"] if note else [])) or "none given"


SWITCH_NOTE = True   # מתג חזרה (9.12)


# ── ריצה ───────────────────────────────────────────────────────────────────────
TECH = ["Python", "Java", "C++", "C#", "JavaScript", "TypeScript", "React", "Node.js", "SQL", "Docker", "Kubernetes",
        "AWS", "GCP", "Azure", "Linux", "Git", "TensorFlow", "PyTorch", "Keras", "OpenCV", "Go", "Kotlin", "REST", "GraphQL",
        "SolidWorks", "AutoCAD", "ANSYS", "CATIA", "Creo", "Inventor", "MATLAB", "Simulink", "GD&T", "CNC", "FEA", "PLM", "Siemens NX"]


def tags_for(desc: str, cv: str) -> list[str]:
    """טכנולוגיות שמופיעות גם במודעה וגם בקורות החיים. בלי ניחושים."""
    has = lambda t, txt: re.search(r"(?<![A-Za-z])" + re.escape(t) + r"(?![A-Za-z+#])", txt, re.I)
    return [t for t in TECH if has(t, desc) and has(t, cv)][:4]


def to_card(j: dict, r: dict, cv: str = "") -> dict:
    """הפורמט שהאפליקציה מציגה. ריק = לא ידוע, לעולם לא ניחוש."""
    days = None
    try:
        days = (date.today() - date.fromisoformat(j["posted"][:10])).days if j.get("posted") else None
    except ValueError:
        pass
    return {"id": j["id"], "co": j["company"], "title": j["title"], "loc": j["location"],
            **({"logo": j["logo"]} if j.get("logo") else {}), **({"site": s} if (s := j.get("site") or site_of(j)) else {}),   # 21.12: אתר מכל מקור
            "fit": r["fit"], "reasons": r["reasons"], "gaps": r["gaps"], "partial": r["partial"],
            "level_gap": LEVEL_HE.get(r.get("level_gap") or ""), "dims": r.get("dims"),
            "tags": tags_for(j.get("description", ""), cv),
            "src": {"indeed": "Indeed", "linkedin": "LinkedIn", "google": "Google Jobs", "greenhouse": "אתר החברה",
                    "lever": "אתר החברה", "ashby": "אתר החברה"}.get(j["source"], j["source"]),
            "posted_days": days, "salary": j.get("salary", ""), "desc": j.get("description", "")[:600], "ad": j.get("description", "")[:4000], "url": j["url"], "rv": RATING_V,
            **({"adx": r["adx"]} if r.get("adx") else {}), **({"about": r["about"]} if r.get("about") else {}),
            "q": j.get("query") or j.get("source", "")}   # מאיזה חיפוש הגיעה (לכלי הפיתוח)


MIN_SHOWN = 6     # אם פחות משרות עברו את הסף, משלימים מהקרובות לו
NEAR_FIT = 3.0    # "קרובה לסף": מוצגת רק כהשלמה, עם תגית
FILL_SKIPS_LEVEL_GAP = True   # מתג חזרה (13.11): ההשלמה לא מחזירה משרה שהורדה בגלל ניסיון


def logo_url(v) -> str:
    """לוגו של החברה מ-LinkedIn / Indeed (JobSpy). רק https, אחרת ריק."""
    v = _clean(v)
    return v if v.startswith("https://") and len(v) < 600 else ""


def site_domain(v) -> str:
    """הדומיין של אתר החברה (לסמל האתר כשאין לוגו). בלי קישורים של LinkedIn/Indeed עצמם."""
    m = re.match(r"https?://(?:www\.)?([a-z0-9.-]+\.[a-z]{2,})", _clean(v).lower())
    d = m.group(1) if m else ""
    return "" if any(x in d for x in ("linkedin.", "indeed.", "glassdoor.", "google.")) else d


def fill_blocked(r: dict, plan: dict) -> bool:
    """משרה שתקרת הניסיון הורידה (פער שנים / רמה) לא חוזרת כהשלמה — רק למי שאין לו ניסיון.
    למשתמש עם ניסיון (have_years>0) ההשלמה נשארת כמו שהייתה. נבדק בהרצת ניסיון (shadow): 0 משרות שנשמרו נפגעו."""
    return FILL_SKIPS_LEVEL_GAP and not plan.get("have_years") and r.get("level_gap") in ("short", "level")
RATING_V = 8  # גרסת שיטת הדירוג. משרות שדורגו בגרסה ישנה מדורגות מחדש


RERATE_MAX_TRIES = 2     # מתג חזרה (7.12): משרה ש-LinkedIn חסם את המודעה שלה פעמיים לא נבדקת שוב בכל סריקה (0 = בלי הגבלה)
RERATE_SECONDS = 180     # מתג חזרה (7.12): עד 3 דקות דירוג מחדש למשתמש בכל סריקה


def rerate_due(card: dict | None) -> bool:
    """האם לנסות שוב לדרג משרה מהתור. משרה ששמרת או שעוד לא נוסתה — כן. נחסמה RERATE_MAX_TRIES פעמים — לא."""
    c = card or {}
    return not RERATE_MAX_TRIES or int(c.get("rr_tries") or 0) < RERATE_MAX_TRIES


def rerate(card: dict, profile: dict, plan: dict, min_fit: float = 3.5) -> tuple[str, dict | None, str]:
    """דירוג מחדש של משרה שכבר בפיד ועוד לא החלטת עליה.
    מחזיר ("ok", כרטיס חדש, ""), ("filtered", None, סיבה) או ("later", None, סיבה)."""
    src = {v: k for k, v in {"indeed": "Indeed", "linkedin": "LinkedIn", "google": "Google Jobs"}.items()}
    j = {"id": card["id"], "title": card.get("title", ""), "company": card.get("co", ""), "location": card.get("loc", ""),
         "url": card.get("url", ""), "description": card.get("ad") or "", "posted": "", "salary": card.get("salary", ""),
         "source": src.get(card.get("src"), "greenhouse" if card.get("src") == "אתר החברה" else card.get("src", "")),
         "query": card.get("q") or ""}
    if len(j["description"]) < 300:
        j["description"] = ""
    enrich(j)
    if not has_full_ad(j):
        return "later", None, "עדיין אין מודעה מלאה"
    if too_senior(j, plan):
        return "filtered", None, f"במודעה המלאה כתוב „{years_phrase(j['description'])}”"
    cv = profile.get("cv_text", "")
    r = rate(j, cv, prefs_text(plan))
    if not r:
        return "later", None, "הדירוג לא הצליח"
    if ai_too_senior(r, plan, j["title"]):
        return "filtered", None, f"נדרשות {r.get('required_years') or 'יותר'} שנות ניסיון"
    note_stretch(r, plan)
    level_cap(r, plan, j["title"])
    if r["fit"] < min_fit:
        return "filtered", None, f"אחרי קריאת המודעה המלאה: {r['fit']:.1f}/5, מתחת לסף"
    new = to_card(j, r, cv)
    new["posted_days"] = card.get("posted_days")
    return "ok", new, f"{r['fit']:.1f}/5"


NO_DESC_FREE_SLOT = True   # מתג חזרה (16.11): משרה שאת המודעה שלה לא הצלחנו לקרוא לא תופסת מקום בתור הדירוג


def rating_slots(jobs: list[dict], rate_top: int, stats: dict):
    """המשרות שנכנסות לדירוג, לפי הסדר. מחזיר (משרה, יש מודעה מלאה).
    משרה בלי מודעה מלאה (LinkedIn חוסם מהענן) לא נספרת במכסה של rate_top, כדי שמשרות אחרות יקבלו את המקום.
    תקרה: עד rate_top משרות כאלה בסריקה, כדי לא להציף את LinkedIn בבקשות. נמצא ב-16.11: 25%–30% מהמקומות נשרפו כך."""
    used = nd = 0
    for j in jobs:
        if used >= rate_top:
            return
        enrich(j)
        if not has_full_ad(j):
            stats["no_desc"] = stats.get("no_desc", 0) + 1
            nd += 1
            if not NO_DESC_FREE_SLOT or nd > rate_top:
                used += 1
            yield j, False
            continue
        used += 1
        yield j, True


def run(profile: dict, plan: dict, raw: list[dict] | None = None, rate_top: int = 25, min_fit: float = 3.5, remember: bool = True,
        seen: set[str] | None = None, persist: bool = True) -> dict:
    """persist=False: לא כותבים קבצים מקומיים (בענן התוצאות נשמרות ב-Supabase)."""
    cv = profile.get("cv_text", "")
    raw = raw if raw is not None else collect(plan)
    qy: dict[str, dict] = {}  # תשואה לכל שאילתה: כמה הביאה, כמה חדשות, כמה מתאימות
    for j in raw:
        qy.setdefault(j.get("query") or j.get("source", "?"), {"got": 0, "new": 0, "fit": 0})["got"] += 1
    jobs = dedupe(raw)
    act.log("hunter", f"איחדתי כפילויות: {len(raw)} → {len(jobs)} משרות שונות")
    if seen is None:
        seen = set(json.loads(SEEN.read_text())) if SEEN.exists() else set()
    jobs, stats = prefilter(jobs, plan, seen)
    act.log("hunter", f"סיננתי {stats['too_senior']} בכירות מדי ו-{stats['already_seen']} שכבר ראית. נשארו {len(jobs)}.")
    for j in jobs:
        qy.setdefault(j.get("query") or j.get("source", "?"), {"got": 0, "new": 0, "fit": 0})["new"] += 1
    jobs.sort(key=lambda j: -cheap_rank(j, plan, cv))
    from agent_core.llm_router import using_own_key
    if using_own_key() and len(jobs) > rate_top * 2:   # מפתח אישי ויש הרבה משרות שמחכות: מדרגים יותר עכשיו, לא בסריקה הבאה
        extra = min(15, 50 - rate_top)
        if extra > 0:
            rate_top += extra
            act.log("hunter", f"יש {len(jobs)} משרות שמחכות לדירוג, ויש לך מפתח אישי, אז אדרג הפעם {rate_top} במקום {rate_top - extra}.")
    if jobs:
        act.log("hunter", f"מדרג את {min(len(jobs), rate_top)} המבטיחות מול קורות החיים שלך")
    cards, deferred, rejected, near = [], 0, [], []
    # משרה שנבדקה ונפסלה נשמרת (decision=filtered), כדי שלא נבזבז עליה את מכסת ה-AI בכל סריקה מחדש
    drop = lambda j, why, fit=None, adx=None: rejected.append({"id": j["id"], "co": j["company"], "title": j["title"], "url": j["url"],
                                                              "fit": fit or 0, "filtered_why": why, "rv": RATING_V, **({"adx": adx} if adx else {})})
    n_rated = 0
    for j, full in rating_slots(jobs, rate_top, stats):
        n_rated += full
        if not full:  # בלי מודעה מלאה אי אפשר לדרג באמת. לא מציגים — ננסה שוב בסריקה הבאה
            act.log("hunter", f"{j['title']} ב-{j['company']}: לא הצלחתי לקרוא את המודעה המלאה. לא מדרג לפי כותרת בלבד, אנסה שוב בסריקה הבאה.")
            continue
        if too_senior(j, plan):  # עכשיו כשיש תיאור מלא, בודקים שוב את שנות הניסיון
            stats["too_senior"] += 1
            act.log("hunter", f"{j['title']} ב-{j['company']}: במודעה כתוב „{years_phrase(j.get('description', ''))}”. יותר ניסיון ממה שיש לך, מדלג.")
            drop(j, "שנות ניסיון: " + years_phrase(j.get("description", "")))
            continue
        try:
            r = rate(j, cv, prefs_text(plan))
        except BudgetDeferred as e:
            if not deferred:
                print(f"[דורון] דירוג נדחה: {e}")
                act.log("hunter", "הגעתי למכסה היומית של ה-AI. שאר המשרות ידורגו בריצה הבאה.")
            deferred += 1; continue
        if not r:
            continue
        if ai_too_senior(r, plan, j["title"]):
            stats["too_senior"] += 1; stats["ai_senior"] = stats.get("ai_senior", 0) + 1
            act.log("hunter", f"{j['title']} ב-{j['company']}: " + (f"דורשת {r['required_years']} שנות ניסיון. מדלג." if r.get("required_years") else "תפקיד בכיר יותר ממה שמתאים לך. מדלג."))
            drop(j, "בכירה מדי", r["fit"], r.get("adx"))
            continue
        note_stretch(r, plan)
        level_cap(r, plan, j["title"])
        stats.setdefault("fits", []).append(r["fit"])
        ok = r["fit"] >= min_fit
        act.log("hunter", f"{j['title']} ב-{j['company']}: {r['fit']:.1f}/5" + (f" (נדרשות {r['required_years']} שנים)" if r.get("required_years") else "") + f" {'✓ מתאימה' if ok else '· מתחת לסף'}")
        if not ok:
            drop(j, f"ציון {r['fit']:.1f}", r["fit"], r.get("adx"))
            if r["fit"] >= NEAR_FIT and not fill_blocked(r, plan):
                near.append((j, r))
        if ok:
            cards.append(to_card(j, r, cv))
            qy.setdefault(j.get("query") or j.get("source", "?"), {"got": 0, "new": 0, "fit": 0})["fit"] += 1
    # תחום עם מעט משרות (נמצא בבדיקה: מכונות, 25 דורגו → 4 הוצגו): משלימים עד MIN_SHOWN מהקרובות לסף,
    # עם תגית "התאמה חלקית", במקום להשאיר את המשתמש עם מסך כמעט ריק
    if len(cards) < MIN_SHOWN and near:
        near.sort(key=lambda x: -x[1]["fit"])
        add = near[:MIN_SHOWN - len(cards)]
        ids = {j["id"] for j, _ in add}
        rejected[:] = [x for x in rejected if x["id"] not in ids]
        for j, r in add:
            c = to_card(j, r, cv)
            c["near"] = True
            c["tags"] = (c.get("tags") or []) + ["התאמה חלקית"]
            cards.append(c)
        act.log("hunter", f"מעט משרות עברו את הסף, אז הוספתי {len(add)} קרובות (ציון {add[-1][1]['fit']:.1f} ומעלה) עם תגית התאמה חלקית")
    cards.sort(key=lambda c: -c["fit"])
    stats.update(rated=n_rated - deferred, deferred=deferred, shown=len(cards), queries=qy)
    feed = {"generated_at": datetime.now(timezone.utc).isoformat(timespec="seconds"), "stats": stats,
            "plan": {k: plan.get(k) for k in ("queries", "locations", "levels", "why", "taste")}, "jobs": cards, "rejected": rejected}
    if not persist:
        return feed
    FEED.parent.mkdir(parents=True, exist_ok=True)
    FEED.write_text(json.dumps(feed, ensure_ascii=False, indent=2), encoding="utf-8")
    if remember:  # בריצת ניסיון לא מסמנים "כבר ראית"
        SEEN.write_text(json.dumps(sorted(seen | {c["id"] for c in cards})), encoding="utf-8")
    return feed
