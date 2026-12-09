"""9.12: ניתוח מודעה משותף. משתמש שני רואה את הדרישות שנשלפו אצל הראשון ומקבל רק דירוג התאמה.
חייב: דרישות זהות, met לפי קורות החיים שלו, אותו ציון מחושב, ונפילה לדירוג מלא בכל ספק."""
from agent_core.agents import hunter as h

JOB = {"id": "li-1", "title": "Backend Developer", "company": "Acme", "location": "Tel Aviv",
       "description": "We need Python and SQL. 2+ years as a backend developer. Docker is an advantage. " * 6}
FULL = ('{"core": [{"req": "Python", "kind": "skill", "key": true, "src": "ad", "met": true},'
        '{"req": "2 years backend work", "kind": "work", "key": false, "src": "ad", "met": false}],'
        '"level": "junior", "nice": [{"req": "Docker", "met": false}], "nice_missing": 1, "wrong_field": false,'
        '"fit": 3.8, "required_years": 2, "reasons": ["Python בפרויקט findjob"], "gaps": ["ניסיון ב-SQL"], "seniority_ok": true}')
CV = "Python developer. Project findjob in Python and SQL."


def _with(chat, lookup, on=True):
    old = (h.chat, h.AD_LOOKUP, h.SHARED_AD)
    h.chat, h.AD_LOOKUP, h.SHARED_AD = chat, lookup, on
    return old


def _restore(old):
    h.chat, h.AD_LOOKUP, h.SHARED_AD = old


def test_first_user_full_rating_keeps_ad_part():
    calls = []
    old = _with(lambda a, t, *x, **k: (calls.append(t), FULL)[1], lambda jid: None)
    try:
        r = h.rate(dict(JOB), CV, "")
    finally:
        _restore(old)
    assert calls == ["rate_job"]                                  # בלי קריאה נוספת
    assert r["adx"]["core"] == [{"req": "Python", "kind": "skill", "key": True, "src": "ad"},
                                {"req": "2 years backend work", "kind": "work", "key": False, "src": "ad"}]
    assert r["adx"]["required_years"] == 2 and r["adx"]["v"] == h.RATING_V and "met" not in str(r["adx"])


def test_second_user_gets_match_only_with_same_requirements():
    adx = h.ad_part(h.parse_rating(FULL))
    calls = []
    ans = '{"met": [true, true], "nice_met": [true], "wrong_field": false, "fit": 4.4, "reasons": ["Python בפרויקט findjob"], "gaps": [], "seniority_ok": true}'
    old = _with(lambda a, t, msgs, **k: (calls.append((t, msgs[0]["content"])), ans)[1], lambda jid: adx)
    try:
        r = h.rate(dict(JOB), CV, "")
    finally:
        _restore(old)
    assert [c[0] for c in calls] == ["rate_job_shared"] and "We need Python" not in calls[0][1]   # בלי המודעה בפרומפט
    assert [c["req"] for c in r["core"]] == ["Python", "2 years backend work"] and all(c["met"] for c in r["core"])
    assert r["required_years"] == 2 and r["level"] == "junior" and r["nice_missing"] == 0 and r["shared"]
    assert r["fit_model"] == 4.4 and 1.0 <= r["fit"] <= 5.0 and "adx" not in r   # אותו ציון מחושב (_finish) כמו בדירוג מלא


def test_falls_back_to_full_rating():
    adx = h.ad_part(h.parse_rating(FULL))
    for bad_lookup in (lambda jid: {**adx, "v": h.RATING_V - 1}, lambda jid: {"core": []}, lambda jid: 1 / 0):
        calls = []
        old = _with(lambda a, t, *x, **k: (calls.append(t), FULL)[1], bad_lookup)
        try:
            assert h.rate(dict(JOB), CV, "") is not None
        finally:
            _restore(old)
        assert calls == ["rate_job"]
    calls = []   # תשובת התאמה עם מספר met לא נכון → דירוג מלא
    old = _with(lambda a, t, *x, **k: (calls.append(t), '{"met": [true], "fit": 4}' if t == "rate_job_shared" else FULL)[1], lambda jid: adx)
    try:
        h.rate(dict(JOB), CV, "")
    finally:
        _restore(old)
    assert calls == ["rate_job_shared", "rate_job"]
    calls = []   # מתג כבוי → תמיד מלא
    old = _with(lambda a, t, *x, **k: (calls.append(t), FULL)[1], lambda jid: adx, on=False)
    try:
        h.rate(dict(JOB), CV, "")
    finally:
        _restore(old)
    assert calls == ["rate_job"]
