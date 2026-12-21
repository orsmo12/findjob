"""21.12: לוגו ואתר לכל חברה, בלי AI. רק כשהדומיין דומה לשם החברה, ובלי לוחות משרות."""
from agent_core import logos as L
from agent_core.agents import ats


def test_site_of_from_url_and_ad():
    assert L.site_of({"company": "Kela Technologies", "url": "https://www.comeet.com/jobs/kela/1",
                      "description": "Join us at www.kela.io, or jobs@kela.io. linkedin.com/company/kela"}) == "kela.io"
    assert L.site_of({"company": "Huskeys", "url": "https://www.linkedin.com/jobs/view/1", "description": "visit huskeys.com"}) == "huskeys.com"
    assert L.site_of({"company": "Acme", "url": "https://careers.acme.co.il/job/1"}) == "acme.co.il"
    # לא דומה לשם החברה, מייל פרטי, לוח משרות → ריק
    assert L.site_of({"company": "BeeComm", "url": "https://il.indeed.com/x", "description": "cv to hr@gmail.com, see wix.com"}) == ""
    assert L.site_of({"company": "Monday", "url": "https://boards.greenhouse.io/monday/1"}) == ""
    assert L.site_of({"company": "X", "site": "x.com"}) == "x.com"


def test_shared_table_fill_and_remember():
    t = {}
    assert L.remember(t, [{"co": "Kela Technologies Ltd", "logo": "https://media.licdn.com/a.png", "site": "kela.io"}])
    assert not L.remember(t, [{"co": "Kela Technologies", "logo": "https://media.licdn.com/a.png"}])   # אין שינוי
    assert L.fill({"co": "KELA", "title": "Dev"}, t) == {"logo": "https://media.licdn.com/a.png", "site": "kela.io"}
    assert L.fill({"co": "Kela", "logo": "https://own.png", "site": "kela.io"}, t) == {}            # לא דורסים
    assert L.fill({"co": "Other"}, t) == {}


def test_comeet_site_from_company_page():
    assert ats._co_site({"url_active_page": "https://www.nayax.com/careers/?coref=1"}) == "nayax.com"
    assert ats._co_site({"url_active_page": "https://www.comeet.com/jobs/x/1"}) == ""
    assert ats._co_site({}) == ""
