"""דורון בלי רשת: נתונים מדומים ונתב מדומה."""
import sys, json, tempfile
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import agent_core.agents.hunter as h

tmp = Path(tempfile.mkdtemp())
h.FEED, h.SEEN = tmp / "jobs.json", tmp / "seen.json"
PLAN = {"queries": ["Student Full Stack Developer"], "locations": ["Tel Aviv"], "levels": ["student", "intern", "junior"],
        "max_years": 1, "titles": ["Full Stack Developer"], "why": ["סטודנט"]}
CV = "Third-year CS student. Python, React, Socket.IO, OpenCV, TensorFlow."
RAW = [
    {"title": "Full Stack Developer Student", "company": "Acme", "location": "Tel Aviv", "url": "u1",
     "description": "React and Python, students welcome. " * 20, "source": "linkedin", "posted": "2026-10-30", "salary": ""},
    {"title": "Full Stack Developer Student", "company": "ACME ", "location": "Tel Aviv", "url": "u1b",
     "description": "dup", "source": "indeed", "posted": "", "salary": ""},
    {"title": "Senior Backend Engineer", "company": "Big", "location": "Tel Aviv", "url": "u2",
     "description": "8 years", "source": "indeed", "posted": "", "salary": ""},
    {"title": "Backend Developer", "company": "Mid", "location": "Tel Aviv", "url": "u3",
     "description": "Requires 4+ years of Python", "source": "indeed", "posted": "", "salary": ""},
    {"title": "Junior Developer", "company": "Stretch", "location": "Tel Aviv", "url": "u5",
     "description": "2+ years of Python", "source": "indeed", "posted": "", "salary": ""},
    {"title": "QA Tester", "company": "Low", "location": "Tel Aviv", "url": "u4",
     "description": "", "source": "google", "posted": "", "salary": ""},
]


def fake_chat(agent, task, messages, **kw):
    txt = messages[0]["content"]
    if "Acme" in txt:
        return '{"fit": 4.6, "reasons": ["React ו-Python מופיעים בקורות החיים"], "gaps": ["TypeScript"], "seniority_ok": true}'
    return '{"fit": 2.1, "reasons": [], "gaps": ["תחום אחר"], "seniority_ok": true}'


def test_salary_only_when_published():
    assert h.salary_text({"min_amount": float("nan"), "max_amount": float("nan")}) == ""
    assert h.salary_text({"min_amount": 15000, "max_amount": 20000, "currency": "ILS", "interval": "monthly"}) == "₪15,000–20,000 לחודש"


def test_pipeline_dedupes_filters_rates_and_writes_feed():
    h.chat = fake_chat
    feed = h.run({"cv_text": CV}, PLAN, raw=[dict(j) for j in RAW])
    s = feed["stats"]
    assert s["collected"] == 5                      # הכפילות של Acme אוחדה; "2+ שנים" עובר כמתיחה
    assert s["too_senior"] == 2                     # Senior בכותרת + דרישה ל-4 שנים
    assert [j["co"] for j in feed["jobs"]] == ["Acme"]   # QA קיבל 2.1 ולא מוצג
    card = feed["jobs"][0]
    assert card["salary"] == "" and card["partial"] is False and card["src"] == "LinkedIn"
    assert json.loads(h.FEED.read_text())["jobs"][0]["fit"] == 4.6


def test_seen_jobs_not_shown_twice():
    h.chat = fake_chat
    feed = h.run({"cv_text": CV}, PLAN, raw=[dict(j) for j in RAW])
    assert feed["jobs"] == [] and feed["stats"]["already_seen"] == 1


def test_bad_model_output_is_ignored():
    assert h.parse_rating("no json here") is None
    r = h.parse_rating('{"fit": 9, "reasons": ["a","b","c","d"], "gaps": []}')
    assert r["fit"] == 5.0 and len(r["reasons"]) == 3


def test_partial_rating_claims_no_gaps():
    h.chat = lambda *a, **k: '{"fit": 4.0, "reasons": ["React"], "gaps": ["Node.js"], "seniority_ok": true}'
    r = h.rate({"title": "Dev", "company": "X", "location": "TA", "description": ""}, CV, "")
    assert r["partial"] is True and r["gaps"] == []


def test_html_text():
    assert h._html_text("<p>Hi&amp;bye</p><ul><li>Python</li></ul>") == "Hi&bye\n• Python"


def test_tags_only_when_in_ad_and_cv():
    assert h.tags_for("We use Python, React and Kotlin", "Python React Java") == ["Python", "React"]
    assert h.tags_for("C++ and C#", "C") == []


def test_reasons_must_come_from_cv():
    cv = "Third-year CS student at HIT. Python, React."
    assert h.grounded(["סטודנט ב-Bar-Ilan", "ניסיון ב-Python ו-React", "סטודנט שנה ג׳"], cv) == ["ניסיון ב-Python ו-React", "סטודנט שנה ג׳"]


def test_rank_fix_v2():
    from agent_core.agents import hunter as H
    # השוואה סלחנית: רבים, .js, רישיות
    assert H.grounded(["פרויקט עם LLMs ו-React.js"], "Built an llm agent in react") == ["פרויקט עם LLMs ו-React.js"]
    assert H.grounded(["ניסיון ב-Kubernetes"], "python react") == []
    # שנות ניסיון שה-AI קרא נאכפות בקוד
    assert H.years_too_many(3, {"max_years": 1}) and not H.years_too_many(2, {"max_years": 1})
    assert not H.years_too_many(5, {"max_years": None})
    # משרה בלי מודעה מלאה לא מדורגת לפי כותרת
    calls = []
    oe, orr, ol = H.enrich, H.rate, H.act.log
    H.enrich = lambda j, *a, **k: j
    H.rate = lambda *a, **k: calls.append(1)
    H.act.log = lambda *a, **k: None
    jobs = [{"id": "x", "title": "Junior Backend Developer", "company": "Minute", "location": "TA", "url": "https://www.linkedin.com/jobs/view/1",
             "description": "", "source": "linkedin", "posted": "", "salary": ""}]
    feed = H.run({"cv_text": "python"}, {"titles": [], "levels": ["junior"], "max_years": 1}, raw=jobs, seen=set(), persist=False)
    H.enrich, H.rate, H.act.log = oe, orr, ol
    assert feed["jobs"] == [] and feed["stats"]["no_desc"] == 1 and not calls
    print("ok rank v2")


def test_years_not_company_age():
    from agent_core.agents import hunter as H
    assert H.years_required("For over 50 years, organizations have trusted SAP") == []
    assert H.years_required("With over 20 years of experience in data collection") == []
    assert H.years_required("at least 1.5 years left to complete your degree") == []
    assert H.years_required("Requirements: 4+ years of Full-Stack experience") == [4]
    assert H.years_required("Requires 4+ years of Python") == [4]


def test_computed_fit():
    from agent_core.agents import hunter as H
    r = {"fit": 2.5, "core": [{"req": "Python", "met": True}, {"req": "LLM APIs", "met": True}, {"req": "React", "met": True},
                              {"req": "AWS Bedrock", "met": False}], "nice_missing": 3}
    assert H.computed_fit(r) == 3.7
    assert H.computed_fit({**r, "wrong_field": True}) == 2.0
    assert H.computed_fit({"fit": 3.3, "core": []}) == 3.3


def _r(core, years=0, level="junior", fit=4.8):
    from agent_core.agents.hunter import computed_fit
    r = {"fit": fit, "core": core, "required_years": years, "level": level, "nice_missing": 0}
    r["fit"] = computed_fit(r)
    return r


def test_calibration_experience_caps_score():
    """כיול: משרות שדורשות ניסיון בעבודה לא מקבלות ציון גבוה רק בגלל שהכישורים מתאימים מפרויקטים."""
    from agent_core.agents.hunter import level_cap
    student = {"levels": ["student", "junior"], "max_years": 1, "have_years": 0}
    S = lambda req, key=False: {"req": req, "kind": "skill", "key": key, "met": True}
    skills = [S("Python", True), S("SQL"), S("REST APIs")]
    # 1. משרת סטודנט, כל הכישורים: גבוה
    r = _r(skills, level="student"); level_cap(r, student, "Software Engineer Student"); assert r["fit"] == 5.0 and r["dims"]["level"] == "ok"
    # 2. אותם כישורים, "ניסיון מוכח כמפתח Backend" בלי מספר: תקרה
    r = _r(skills + [{"req": "proven experience as backend developer", "kind": "work", "met": False}])
    assert r["fit"] == 5.0   # ממד הכישורים לבד לא נפגע
    level_cap(r, student, "Backend Developer"); assert r["fit"] == 3.6 and r["level_gap"] == "work"
    # 3. דורשת שנה (יש 0): פער קל
    r = _r(skills, years=1); level_cap(r, student, "Backend Developer"); assert r["fit"] == 3.8
    # 4. דורשת 2 שנים: מתחת לסף ההצגה
    r = _r(skills, years=2); level_cap(r, student, "Backend Developer"); assert r["fit"] < 3.5
    # 5. נכתבה ל-mid, בלי מספר שנים
    r = _r(skills, level="mid"); level_cap(r, student, "Software Engineer"); assert r["fit"] == 3.3
    # 6. כותרת ג׳וניור עם דרישת "ניסיון בעבודה": לא נענשת על זה
    r = _r(skills + [{"req": "industry experience", "kind": "work", "met": False}]); level_cap(r, student, "Junior Developer"); assert r["fit"] == 5.0
    # 7. מפתח עם 3 שנים, משרה ל-mid: בלי תקרה
    r = _r(skills, years=3, level="mid"); level_cap(r, {"levels": ["junior", "mid"], "max_years": 5, "have_years": 3}, "Backend Developer"); assert r["fit"] == 5.0


def test_key_requirements_weigh_double():
    r = _r([{"req": "Python", "kind": "skill", "key": True, "met": False}, {"req": "Git", "kind": "skill", "met": True},
            {"req": "Docker", "kind": "skill", "met": True}])
    assert r["fit"] == 3.0   # חסרה דרישה מרכזית: 2 מתוך 4 משקלות, לא 2 מתוך 3 (3.7)


def test_few_skill_items_blend_with_model():
    """מהכיול: משרה עם דרישת כישורים אחת שלא סומנה ירדה ל-1.0. עם מעט דרישות משקללים עם המודל."""
    from agent_core.agents.hunter import level_cap
    r = _r([{"req": "C++", "kind": "skill", "met": False}, {"req": "industry experience", "kind": "work", "met": False}], fit=4.7)
    assert 3.0 < r["fit"] < 4.0
    level_cap(r, {"levels": ["junior"], "max_years": 1, "have_years": 0}, "Software Engineer")
    assert r["fit"] <= 3.6


def test_thin_results_topped_up_with_near_misses():
    """מהבדיקה מקצה לקצה: מכונות, 25 דורגו → 4 הוצגו. פחות מ-6 עוברות → משלימים מהקרובות לסף (3.0+), עם תגית."""
    from agent_core.agents import hunter as H
    fits = iter([4.4, 3.4, 3.2, 2.5, 3.1])
    oe, orr, ol, ofa, otc = H.enrich, H.rate, H.act.log, H.has_full_ad, H.to_card
    H.enrich = lambda j, *a, **k: j
    H.has_full_ad = lambda j: True
    H.rate = lambda *a, **k: {"fit": next(fits), "core": [], "required_years": 0, "reasons": [], "gaps": [], "partial": False}
    H.to_card = lambda j, r, cv: {"id": j["id"], "fit": r["fit"], "tags": []}
    H.act.log = lambda *a, **k: None
    jobs = [{"id": f"j{i}", "title": f"Mechanical Engineer {i}", "company": f"Co{i}", "location": "TA", "url": f"https://x/{i}",
             "description": "x" * 900, "source": "linkedin", "posted": "", "salary": ""} for i in range(5)]
    try:
        feed = H.run({"cv_text": "solidworks"}, {"titles": [], "levels": ["junior"], "max_years": 1, "domains": ["הנדסת מכונות"]}, raw=jobs, seen=set(), persist=False)
    finally:
        H.enrich, H.rate, H.act.log, H.has_full_ad, H.to_card = oe, orr, ol, ofa, otc
    got = {c["fit"]: c for c in feed["jobs"]}
    assert set(got) == {4.4, 3.4, 3.2, 3.1}          # 4.4 עברה, 3.4/3.2/3.1 השלמה, 2.5 לא
    assert got[3.4].get("near") and "התאמה חלקית" in got[3.4]["tags"] and not got[4.4].get("near")
    assert [x["fit"] for x in feed["rejected"]] == [2.5]


def test_off_field_titles_skip_rating():
    """מגלעד: 40 דורגו, רובן 1.0–2.0 (תחום אחר). כותרת שבבירור מתחום אחר לא נשלחת לדירוג. תחום מותאם: לא מסננים."""
    from agent_core.agents.hunter import off_field
    mech = {"domains": ["הנדסת מכונות"], "titles": ["Mechanical Engineer"]}
    sw = {"domains": ["פיתוח תוכנה"], "titles": ["Backend Developer"]}
    assert off_field({"title": "Frontend Developer"}, mech) and off_field({"title": "Account Executive"}, sw)
    assert not off_field({"title": "Junior Mechanical Planning Engineer"}, mech)
    assert not off_field({"title": "Process Engineer"}, mech) and not off_field({"title": "R&D Engineer"}, sw)
    assert not off_field({"title": "Frontend Developer"}, {"domains": ["הנדסת מכונות", "פיתוח תוכנה"]})
    assert not off_field({"title": "Sales Engineer"}, {"domains": ["שיווק דיגיטלי"]})


def test_guessed_requirements_do_not_lower_score():
    """ברוח career-ops: דרישה שהמודעה לא כותבת (src=guess) לא מורידה ציון ולא מפעילה תקרת ניסיון. דירוג ישן בלי src — כמו קודם."""
    base = [{"req": "Python", "kind": "skill", "key": True, "met": True}, {"req": "REST", "kind": "skill", "met": True},
            {"req": "SQL", "kind": "skill", "met": True}]
    old = {"fit": 4.5, "core": base}
    guess = {"fit": 4.5, "core": base + [{"req": "Kubernetes", "kind": "skill", "src": "guess", "met": False},
                                         {"req": "industry experience", "kind": "work", "src": "guess", "met": False}]}
    stated = {"fit": 4.5, "core": base + [{"req": "Kubernetes", "kind": "skill", "src": "ad", "met": False}]}
    assert h.computed_fit(guess) == h.computed_fit(old) == 5.0
    assert h.computed_fit(stated) < 5.0
    r = {**guess, "fit": h.computed_fit(guess), "nice": [{"req": "Docker", "met": False}, {"req": "FastAPI", "met": True}]}
    h.level_cap(r, {"levels": ["student", "junior"], "have_years": 0}, "Junior Developer")
    d = r["dims"]
    assert r["fit"] == 5.0 and d["level"] == "ok" and d["skills"] == "3/3" and d["gn"] is True
    assert [x[0] for x in d["req"]] == ["Python", "REST", "SQL"] and d["nice"] == [["Docker", 0], ["FastAPI", 1]]


def test_fill_skips_experience_gap_only_without_experience():
    """סבב 2 (13.11): ההשלמה החזירה משרות שהורדו ל-3.3 בגלל ניסיון (אור: 8 מ-9 דולגו). למשתמש עם ניסיון — כמו קודם."""
    from agent_core.agents.hunter import fill_blocked
    r = {"fit": 3.3, "level_gap": "short"}
    assert fill_blocked(r, {"have_years": 0}) and fill_blocked({**r, "level_gap": "level"}, {})
    assert not fill_blocked(r, {"have_years": 3})                       # גלעד: Senior ששמר נשארות
    assert not fill_blocked({"fit": 3.3, "level_gap": "work"}, {"have_years": 0})
    assert not fill_blocked({"fit": 3.3}, {"have_years": 0})            # פער כישורים בלבד: נשארת


def test_no_desc_does_not_take_a_rating_slot():
    """משרה שאת המודעה שלה לא הצלחנו לקרוא לא תופסת מקום בתור הדירוג (עם תקרה), והמתג מחזיר את ההתנהגות הישנה."""
    from agent_core.agents import hunter as H
    old = (H.enrich, H.has_full_ad, H.NO_DESC_FREE_SLOT)
    H.enrich = lambda j: j
    H.has_full_ad = lambda j: j["ok"]
    jobs = [{"id": i, "ok": i % 2 == 0} for i in range(10)]   # 0,2,4,6,8 עם מודעה
    try:
        st = {}
        got = list(H.rating_slots(jobs, 3, st))
        assert [j["id"] for j, f in got if f] == [0, 2, 4] and st["no_desc"] == 2
        st = {}
        assert len([1 for _, f in H.rating_slots([{"id": i, "ok": False} for i in range(20)], 3, st) if not f]) == 6   # תקרה: עוד 3 מעבר למכסה
        H.NO_DESC_FREE_SLOT = False
        assert [j["id"] for j, f in H.rating_slots(jobs, 3, {})] == [0, 1, 2]
    finally:
        H.enrich, H.has_full_ad, H.NO_DESC_FREE_SLOT = old


def test_round_b_post_and_management_filters():
    """פוסט שנאסף כמשרה יורד; משרות אמיתיות בלי מילת תפקיד נשארות. ניהול/לוגיסטיקה יורדים כשאין מילה מהתחום."""
    from agent_core.agents import hunter as H
    assert H.is_post({"title": "Would LOVE to join Cross River!!"})
    for t in ("Firmware Embedded - MSP", "🚀 We Are Hiring: Junior Data Quality Analyst!", "NPI העברה מפיתוח לייצור", "כרסם /ת חרט/ת CNC"):
        assert not H.is_post({"title": t}), t
    mech = {"domains": ["הנדסת מכונות"], "titles": ["Mechanical Engineer"]}
    for t in ("Head of Account Management / Customer Operations", "Logistic Subject Matter Expert", "Technical Project Manager"):
        assert H.off_field({"title": t}, mech), t
    assert not H.off_field({"title": "Mechanical Project Manager"}, mech)   # מילה מהתחום: נשאר
    H.OFF_FIELD_MGMT = False
    try:
        assert not H.off_field({"title": "Technical Project Manager"}, mech)
    finally:
        H.OFF_FIELD_MGMT = True


def test_taste_ignores_company_words():
    from agent_core.taste import learn
    rows = [{"card": {"id": str(i), "title": "SW Automation Student, Annapurna Labs", "co": "Annapurna Labs"}, "decision": "save"} for i in range(3)]
    likes = learn(rows)["likes"]
    assert "automation" in likes and "annapurna" not in likes and "labs" not in likes


def test_round_b_shadow_false_positives_kept():
    """נמצא ב-shadow: משרה ששמרת (Applied Scientist ב-Amazon, "Talent Acquisition" בכותרת) ו-Integrator עם "Logistics" לא יורדות."""
    from agent_core.agents import hunter as H
    sw = {"domains": ["פיתוח תוכנה"], "titles": ["Backend Developer"]}
    assert not H.off_field({"title": "2027 Applied Scientist Internship – Masters, Amazon University Talent Acquisition"}, sw)
    assert not H.off_field({"title": "Automation & Logistics Systems Integrator (570)"}, sw)
    assert H.off_field({"title": "Logistic Subject Matter Expert"}, sw)


def test_management_title_with_my_role_word_stays():
    """R&D Project Manager נשאר למי שבחר R&D; Technical Project Manager יורד."""
    from agent_core.agents import hunter as H
    mech = {"domains": ["הנדסת מכונות"], "titles": ["R&D Mechanical Engineer", "Manufacturing Engineer"]}
    assert not H.off_field({"title": "R&D Project Manager"}, mech)
    assert H.off_field({"title": "Technical Project Manager"}, mech)


def test_company_logo_and_site():
    from agent_core.agents import hunter as H
    assert H.logo_url("https://media.licdn.com/dms/image/x/company-logo_200_200/0?e=1") .startswith("https://media.licdn.com")
    assert H.logo_url("http://x/logo.png") == "" and H.logo_url(None) == "" and H.logo_url(float("nan")) == ""
    assert H.site_domain("https://www.wix.com/jobs") == "wix.com" and H.site_domain("https://il.linkedin.com/company/x") == ""


def test_rerate_due_stops_after_blocked_twice():
    """7.12: משרה ש-LinkedIn חסם את המודעה שלה פעמיים לא נבדקת שוב בכל סריקה (הסריקה חרגה מ-55 דק')."""
    from agent_core.agents import hunter as Hm
    assert Hm.rerate_due({}) and Hm.rerate_due(None) and Hm.rerate_due({"rr_tries": 1})
    assert not Hm.rerate_due({"rr_tries": 2})
    old = Hm.RERATE_MAX_TRIES
    try:
        Hm.RERATE_MAX_TRIES = 0          # מתג החזרה: בלי הגבלה
        assert Hm.rerate_due({"rr_tries": 9})
    finally:
        Hm.RERATE_MAX_TRIES = old
