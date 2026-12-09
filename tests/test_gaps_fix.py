"""9.12: "מה חסר" ו"למה מתאים". מהבדיקה על 154 משרות שהוצגו (gaps_audit.yml): 34% מהחסרים באנגלית, כישור רך כחסר,
חסר שכתוב בקורות החיים, משרה מתאימה בלי סיבה. אותו כלל באפליקציה (gapFix) למשרות שכבר נשמרו."""
from agent_core.agents import hunter as h

CASES = {"Cybersecurity domain knowledge": "ידע בתחום Cybersecurity", "QA automation experience": "ניסיון ב-QA automation",
         "B.Sc. degree": "תואר B.Sc.", "B.Sc. Mechanical Engineering": "תואר B.Sc. ב-Mechanical Engineering",
         "Bachelor's in Business/CS": "תואר ראשון ב-Business/CS", "5+ years mechanical design experience": "5+ שנות ניסיון ב-mechanical design",
         "3+ years of experience as a backend developer": "3+ שנות ניסיון כ-backend developer", "1 year related role": "שנת ניסיון בתפקיד דומה",
         "Industry experience in CV and Deep Learning": "ניסיון ב-CV ו-Deep Learning", "Experience as a Data Analyst": "ניסיון כ-Data Analyst",
         "knowledge of Kubernetes": "ידע ב-Kubernetes", "Node.js": "Node.js", "Stored Procedures": "Stored Procedures", "ניסיון ב-Java": "ניסיון ב-Java"}


def test_gap_in_hebrew():
    for en, he in CASES.items():
        assert h.gap_he(en) == he, (en, h.gap_he(en))


def test_fix_gaps_drops_soft_skills_cv_skills_and_duplicates():
    out = h.fix_gaps(["Java", "Strong interpersonal skills", "3+ years Java", "Kubernetes", "QA automation experience", "ניסיון ב-QA automation"],
                     "Java, Python, projects")
    assert out == ["3+ שנות ניסיון ב-Java", "Kubernetes", "ניסיון ב-QA automation"]


def test_good_fit_never_without_a_reason():
    core = [{"req": "Python", "met": True}, {"req": "Docker", "met": True}, {"req": "Go", "met": False}]
    assert h.fallback_reasons(core, "I built findjob with Python") == ["Python: כתוב בקורות החיים"]
    r = h._finish({"fit": 4.5, "reasons": ["סיבה בלי ציטוט"], "gaps": [], "core": core, "required_years": 0},
                  {"title": "Dev", "company": "X"}, "I built findjob with Python", "x" * 400)
    if r["fit"] >= 3.5:
        assert r["reasons"] == ["Python: כתוב בקורות החיים"]


def test_app_mirror_gives_same_results():
    """אותן דוגמאות באפליקציה (app1_head.js: gapHe, gapFix), למשרות שכבר נשמרו."""
    import json, shutil, subprocess
    from pathlib import Path
    if not shutil.which("node"):
        return
    src = (Path(__file__).resolve().parents[1] / "prototype" / "src" / "app1_head.js").read_text(encoding="utf-8")
    code = src[src.index("const SOFT_GAP="):src.index("function gapTxt(")]
    prog = code + ("global.prof=()=>({cv:'Java, Python, projects'});const C=" + json.dumps(CASES, ensure_ascii=False) +
                   ";process.stdout.write(JSON.stringify({he:Object.fromEntries(Object.keys(C).map(k=>[k,gapHe(k)])),"
                   "fix:gapFix(['Java','Strong interpersonal skills','3+ years Java','Kubernetes','QA automation experience','ניסיון ב-QA automation'])}))")
    r = subprocess.run(["node", "-e", prog], capture_output=True, text=True, timeout=20)
    assert r.returncode == 0, r.stderr
    out = json.loads(r.stdout)
    assert out["he"] == CASES
    assert out["fix"] == ["3+ שנות ניסיון ב-Java", "Kubernetes", "ניסיון ב-QA automation"]


def test_about_only_what_the_ad_says():
    ad = "We build payroll software for SMBs. You will write Python services and own the billing API. Hybrid, Tel Aviv. " * 4
    a = h.about_of({"role": "פיתוח שירותי Python ואחריות על billing API", "company": "תוכנת שכר לעסקים קטנים",
                    "highlights": ["היברידי", "Kubernetes בענן", "x" * 60]})
    g = h.ground_about(a, ad)
    assert g["role"] and g["company"] and g["highlights"] == ["היברידי"]          # Kubernetes לא במודעה → נמחק
    assert h.ground_about(h.about_of({"role": "עבודה עם Rust", "company": ""}), ad) is None
    assert h.about_of("x") is None and h.about_of({"role": "", "company": ""}) is None


def test_tidy_and_about_cleanup():
    """9.12 (הרצה יבשה): מקפים מיוחדים, תגיות שחוזרות על מקום/בכירות או באנגלית, כישור רך ב"יתרון"."""
    assert h.tidy("ניסיון ב‑PayFlow ,  ו-SQL .") == "ניסיון ב-PayFlow, ו-SQL."
    ad = "Hybrid work in Tel Aviv. Small PM team. Build AI search. " * 4
    g = h.ground_about({"role": "בניית חיפוש AI", "company": "חברת AI", "highlights": ["מודל היברידי", "מיקום בתל אביב", "Small PM team", "תפקיד סיניור", "צוות מוצר קטן"]}, ad)
    assert g["highlights"] == ["מודל היברידי", "צוות מוצר קטן"]
    v = h.req_view({"core": [{"req": "Python", "met": True, "kind": "skill"}], "nice": [{"req": "יכולת למידה מהירה"}, {"req": "Docker"}]})
    assert [n[0] for n in v["nice"]] == ["Docker"]
    v = h.req_view({"core": [], "nice": [{"req": "M.Sc. advantage"}, {"req": "Kafka is a plus"}]})
    assert [n[0] for n in v["nice"]] == ["M.Sc.", "Kafka"]
