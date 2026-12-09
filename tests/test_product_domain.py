"""9.12: תחום ניהול מוצר. לפני: מנהל מוצר זוהה "פיתוח תוכנה", ומשרות Product Manager סוננו לו כ"מתחום אחר"."""
from agent_core.agents import hunter as h
from agent_core import profile as P
from agent_core.handoffs import seasoned

PM = {"domains": ["ניהול מוצר"], "titles": ["Senior Product Manager", "Group Product Manager"]}
SW = {"domains": ["פיתוח תוכנה"], "titles": ["Backend Developer"]}
MECH = {"domains": ["הנדסת מכונות"], "titles": ["Mechanical Engineer"]}
off = lambda t, plan=PM: h.off_field({"title": t}, plan)


def test_product_keeps_product_titles():
    for t in ["Senior Product Manager", "Group Product Manager - Payments", "Head of Product", "Product Owner", "VP Product",
              "Product Analyst", "Technical Product Manager", "מנהל/ת מוצר", "Director of Product, Growth"]:
        assert not off(t), t


def test_product_drops_other_professions():
    for t in ["Backend Developer", "Mechanical Engineer", "Account Executive", "Product Designer", "Data Engineer"]:
        assert off(t), t


def test_other_users_unchanged():
    assert off("Product Manager", SW) and off("Senior Product Manager", MECH)      # כמו לפני (MGMT_WORDS)
    assert not off("Backend Developer", SW) and not off("Mechanical Engineer", MECH)


def test_domain_from_cv_and_seasoned():
    cv = "Senior Product Manager, 12 years. Owned the roadmap, product discovery, PRD and go-to-market. SQL, Jira."
    assert P.domain_of({"cv_text": cv}) == "ניהול מוצר"
    assert P.domain_of({"cv_text": "Python, React, SQL, Node developer. Git."}) == "פיתוח תוכנה"
    assert "Head of Product" in P.role_titles("ניהול מוצר")["הנהלת מוצר"]
    assert "Engineering Manager" in P.role_titles("הנדסת מכונות")["ניהול צוות הנדסי"]
    assert seasoned({"exp": "יותר מ-10 שנים"}) and seasoned({"exp": "3–5 שנים"}) and not seasoned({"exp": "1–2 שנים"}) and not seasoned(None)


def test_career_switcher():
    """9.12: מהנדס עם 10+ שנים שעובר לניהול מוצר: הניסיון נחשב חלקית, בלי Junior/Senior בחיפוש, עם תפקיד גשר."""
    a = {"domains": ["ניהול מוצר"], "roles": ["ניהול מוצר", "מוצר טכני", "Product Owner", "ניהול צוות מוצר"], "exp": "פחות משנה",
         "cv_domains": ["הנדסת מכונות"], "cv_exp": "יותר מ-10 שנים"}
    assert P.switch_from(a) == "הנדסת מכונות" and seasoned(a)
    p = P.build_search_plan({"cv_text": "Senior Mechanical Engineer, SolidWorks", "answers": a}).to_dict()
    assert p["max_years"] == 3 and p["have_years"] == 2 and p["switch_from"] == "הנדסת מכונות"
    q = P.SearchPlan(**{k: v for k, v in p.items() if k in P.SearchPlan.__dataclass_fields__}).queries()
    assert "Hardware Product Manager" in q and not any(x.startswith(("Junior", "Senior", "Graduate")) or "Lead" in x for x in q)
    # לא מחליף תחום: אותו תחום כמו בקורות החיים, או שכבר יש ניסיון בתחום החדש, או המתג כבוי
    assert P.switch_from({**a, "domains": ["הנדסת מכונות"]}) == "" and P.switch_from({**a, "exp": "3–5 שנים"}) == ""
    assert P.switch_from({**a, "cv_exp": "1–2 שנים"}) == "" and P.switch_from({"domains": ["ניהול מוצר"], "exp": "אין עדיין"}) == ""
    old = P.SWITCHER
    P.SWITCHER = False
    try:
        assert P.switch_from(a) == ""
    finally:
        P.SWITCHER = old


def test_switcher_note_reaches_the_rating_only_for_switchers():
    assert "CAREER SWITCHER" in h.prefs_text({"why": ["x"], "switch_from": "הנדסת מכונות"})
    assert "CAREER SWITCHER" not in h.prefs_text({"why": ["x"]}) and h.prefs_text({}) == "none given"
