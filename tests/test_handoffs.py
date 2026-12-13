"""משימות בין סוכנים: מה חסר, תלויות, ומתי מותר להתחיל. בלי רשת."""
from agent_core import handoffs as H
from agent_core.agents.growth import tailor_edits


def test_missing_for_saved_order():
    assert H.missing_for_saved({}) == ["brief", "tailor", "prep", "letter"]
    full = {"brief": {"found": True}, "tailor": {"edits": []}, "prep": {"tasks": []}, "letter": {"v": H.LETTER_V}}
    assert H.missing_for_saved(full) == []
    assert H.missing_for_saved({**full, "letter": {"v": 2}}) == ["letter"]          # מכתב בגרסה ישנה נכתב מחדש
    assert H.missing_for_saved({**full, "prep": {"tasks": [], "more_tasks": True}}) == ["prep"]


def test_letter_waits_for_brief():
    ts = {t["kind"]: t for t in H.plan_tasks(["brief", "letter"])}
    assert ts["letter"]["after"] == "brief" and ts["brief"]["after"] is None
    assert H.plan_tasks(["letter"])[0]["after"] is None                             # אין סקירה חדשה: לא מחכים
    assert {t["to"] for t in H.plan_tasks(["brief", "tailor", "prep", "letter"])} == {"researcher", "linkedin", "coach", "assistant"}


def test_ready_respects_dependencies():
    tasks = [{"id": 1, "status": "pending"}, {"id": 2, "status": "pending", "depends_on": 1},
             {"id": 3, "status": "pending", "depends_on": 9}, {"id": 4, "status": "done"}]
    assert [t["id"] for t in H.ready(tasks, {1: "pending", 9: "done"})] == [1, 3]
    assert [t["id"] for t in H.ready(tasks, {1: "done", 9: "failed"})] == [1, 2, 3]    # תלות שנכשלה לא תוקעת לנצח


def test_high_fit_only_best_few():
    jobs = [{"fit": f} for f in (3.9, 4.5, 4.9, 4.7, 4.6)]
    assert [j["fit"] for j in H.high_fit(jobs)] == [4.9, 4.7, 4.6]


def test_order_letter_last():
    assert H.ORDER.index("assistant") > H.ORDER.index("researcher")


def test_tailor_keeps_only_true_edits():
    cv = "Projects\n- Built findjob, a multi-agent job search system in Python with Supabase.\n- Home Poker PWA in React."
    d = {"edits": [
        {"before": "Built findjob, a multi-agent job search system in Python with Supabase.",
         "after": "Built a multi-agent system in Python that turns job ads into structured data, stored in Supabase.", "why": "עיבוד מסמכים"},
        {"before": "Home Poker PWA in React.", "after": "Home Poker PWA in React and AWS for 500 users.", "why": "x"},  # המציא AWS ו-500
        {"before": "Something not in the CV", "after": "Whatever", "why": "x"}]}
    out = tailor_edits(cv, d)
    assert len(out) == 1 and out[0]["after"].startswith("Built a multi-agent")


def test_letter_upgrade_to_v4_is_gradual():
    full = {"brief": {"x": 1}, "tailor": {"x": 1}, "prep": {"tasks": []}}
    assert H.missing_for_saved({**full, "letter": {"v": H.LETTER_V, "text": "x"}}) == []
    assert H.missing_for_saved({**full, "letter": {"v": 3, "text": "x"}}) == ["letter"]   # v3 משודרג ל-v4
    old = [({**full, "letter": {"v": 3, "text": "x"}}, ["letter"]) for _ in range(5)]
    new = [({**full}, ["letter"])]   # בלי מכתב בכלל: תמיד נכתב, לא נספר בתקרה
    out = H.cap_upgrades(old + new)
    assert sum(1 for _, m in out if "letter" in m) == H.UPGRADES_PER_RUN + 1
    assert "letter" in out[-1][1]


def test_usage_funnel_and_dropoff():
    from agent_core import usage as U
    users = [{"id": "a" * 36, "created_at": "2026-11-01"}, {"id": "b" * 36, "created_at": "2026-11-02"}]
    profs = [{"user_id": "a" * 36, "first": "אור", "cv_text": "x" * 100, "state": {"usage": {"m": {"onb_done": 1, "jobs_seen": 1, "job_save": 1},
              "ev": [{"e": "tour_skip", "p": {"k": "main", "at": 1, "of": 6}}], "err": [{"m": "TypeError: x"}, {"m": "TypeError: x"}]}}},
             {"user_id": "b" * 36, "first": "גלעד", "state": {"usage": {"m": {}, "ev": [{"e": "onb_q", "p": {"q": "domain"}}]}}}]
    _, rep = U.report(users, profs, {})
    fun = dict(rep["funnel"])
    assert fun["סיים הרשמה"] == 1 and fun["שמר משרה"] == 1
    assert rep["rows"][0]["stuck"] == "לפני: פתח ערכת הגשה" and rep["rows"][0]["tour"] == "דילג בצעד 2 מתוך 6"
    assert rep["rows"][1]["stuck"] == "בהרשמה (domain)"
    assert rep["errors"] == [("TypeError: x", 2)]
    profs[1]["state"]["usage"]["m"] = {"onb_done": 1}
    _, rep = U.report(users, profs, {})
    assert rep["rows"][1]["stuck"].startswith("אין קורות חיים")


def test_search_status_for_owner_report():
    from datetime import datetime, timezone
    from agent_core.usage import search_status
    now = datetime.now(timezone.utc).isoformat()
    s = search_status([{"created_at": now, "stats": {"collected": 200, "too_senior": 13, "rated": 50, "shown": 6}}],
                      [{"created_at": now, "agent": "strategist", "stats": {"msg": "ישיבה שבועית", "failures": [{"x": 1}]}}])
    assert s["collected"] == 200 and s["shown"] == 6 and s["scans_24h"] == 1 and s["fails_24h"] == 1 and s["recent"][0]["a"] == "strategist"


def test_inactive_users_wait():
    """סבב 9: משתמש שלא נכנס 3 ימים — ההכנות מחכות. בלי נתוני שימוש = פעיל."""
    from datetime import datetime, timezone, timedelta
    from agent_core.handoffs import active_recently
    iso = lambda d: (datetime.now(timezone.utc) - timedelta(days=d)).isoformat()
    assert active_recently({"usage": {"last": iso(1)}}) and not active_recently({"usage": {"last": iso(5)}})
    assert active_recently({}) and active_recently(None) and active_recently({"usage": {"last": "x"}})


def test_scan_mode_slows_and_pauses():
    """לא עובר על המשרות: מעל 25 שמחכות או 3 ימים בלי כניסה → סריקה אחת ביום; 7 ימים → עצירה."""
    from datetime import datetime, timezone, timedelta
    from agent_core import handoffs as H
    now = datetime(2026, 11, 16, 12, tzinfo=timezone.utc)
    st = lambda d: {"usage": {"last": (now - timedelta(days=d)).isoformat()}}
    assert H.scan_mode(st(0), 5, morning=False, now=now) == "full"
    assert H.scan_mode(st(0), 25, morning=False, now=now) == "skip" and H.scan_mode(st(0), 25, morning=True, now=now) == "full"
    assert H.scan_mode(st(4), 0, morning=False, now=now) == "skip" and H.scan_mode(st(4), 0, morning=True, now=now) == "full"
    assert H.scan_mode(st(8), 0, morning=True, now=now) == "paused"
    assert H.scan_mode({}, 0, morning=False, now=now) == "full"          # משתמש חדש
    assert H.scan_mode(st(0), 30, morning=True, now=now) == "queue_full"   # 22.11: תור מלא = לא סורקים בכלל
    assert H.scan_mode(st(0), 29, morning=True, now=now) == "full"
    assert H.pending_jobs([{"decision": None}, {"decision": "save"}, {"decision": None, "card": {"closed_at": "x"}}]) == 1
    old = H.SCAN_PAUSE_DAYS; H.SCAN_PAUSE_DAYS = 0
    try:
        assert H.scan_mode(st(30), 0, morning=True, now=now) == "full"
    finally:
        H.SCAN_PAUSE_DAYS = old


def test_tailor_never_drops_tools_or_facts():
    """16.11: התאמה שמחקה Linux ו-VS Code, או Supabase ו-49 בדיקות, נזרקת. סידור מחדש בלי מחיקה עובר."""
    from agent_core.agents.growth import lost_terms
    cv = "Tools: Git, Linux, Playwright, VS Code\n- Shipped a mobile web app with Supabase (auth, Postgres) and Vercel serverless functions, covered by 49 automated tests."
    d = {"edits": [
        {"before": "Tools: Git, Linux, Playwright, VS Code", "after": "Tools: Playwright, Git, Python", "why": "x"},
        {"before": "Shipped a mobile web app with Supabase (auth, Postgres) and Vercel serverless functions, covered by 49 automated tests.",
         "after": "Delivered a web app with automated tests.", "why": "x"},
        {"before": "Tools: Git, Linux, Playwright, VS Code", "after": "Tools: Playwright, Git, Linux, VS Code", "why": "x"}]}
    out = tailor_edits(cv, d)
    assert [e["after"] for e in out] == ["Tools: Playwright, Git, Linux, VS Code"]
    assert lost_terms("Tools: Git, Linux, VS Code", "Tools: Git") == ["Code", "Linux", "VS"]
    assert H.missing_for_saved({"brief": {"x": 1}, "tailor": {"edits": [], "v": 1}, "prep": {"tasks": []}, "letter": {"v": H.LETTER_V}}) == ["tailor"]


def test_english_cv_used_for_english_ads_and_letters():
    """17.11: מי שהעלה גם קורות חיים באנגלית — ההתאמות, ה-PDF והמכתבים למודעה באנגלית נבנים מהם. מודעה בעברית: הראשיים."""
    he, en = "אור — מפתח תוכנה", "Or — Software Developer"
    ans = {"cv_en": en}
    assert H.cv_src(ans, "We are looking for a backend developer") == "en" and H.cv_src(ans, "דרוש/ה מפתח/ת צד שרת לחברה מובילה") == "main"
    assert H.cv_src({}, "We are looking") == "main"
    assert H.cv_for(he, ans, "We are hiring") == en and H.cv_for(he, ans, "דרוש מפתח לחברה מובילה בתל אביב") == he and H.cv_for(he, ans, "", english=True) == en
    row = {"brief": {"x": 1}, "card": {"desc": "We are hiring"}, "tailor": {"edits": [], "v": 2, "src": "main"}, "prep": {"tasks": []}, "letter": {"v": H.LETTER_V}}
    assert H.missing_for_saved(row, ans) == ["tailor"] and H.missing_for_saved(row, {}) == []


def test_portfolio_joins_the_cv_once():
    a = {"kit": {"site": "https://noa.design"}}
    assert H.with_portfolio("CV text", a).endswith("Portfolio: https://noa.design")
    assert H.with_portfolio("CV noa.design", a) == "CV noa.design"          # כבר כתוב
    assert H.with_portfolio("CV text", {}) == "CV text"
    assert H.cv_for("CV text", a).endswith("Portfolio: https://noa.design")


def test_cv_redo_push_once_per_upload():
    """7.12: קורות חיים שנשמרו מעורבבים → התראה אחת. אחרי העלאה מחדש (טקסט אחר) ועדיין מעורבב → שוב."""
    from agent_core.handoffs import cv_redo_push, cv_mixed
    mixed = "Dana\nExperience Education\nAcme 2020"
    assert cv_mixed(mixed) and not cv_mixed("Dana\nExperience\nAcme\nEducation\nHIT")
    # 13.12: כותרת כפולה היא חלק אחד, לא ערבוב. שתי כותרות בלי חיבור = שתי עמודות
    for ok in ("Education & Certifications", "EDUCATION AND CERTIFICATIONS", "Skills / Languages", "ניסיון וכישורים", "השכלה והסמכות"):
        assert not cv_mixed("Dana\n" + ok + "\nHIT"), ok
    assert cv_mixed("Experience   Education") and cv_mixed("Experience Acme 2020 Education HIT")
    assert cv_redo_push(mixed, None) and cv_redo_push(mixed, {})
    assert not cv_redo_push(mixed, {"len": len(mixed)})
    assert cv_redo_push(mixed + " x", {"len": len(mixed)})
    assert not cv_redo_push("Dana\nExperience\nAcme", None) and not cv_redo_push("", None)
