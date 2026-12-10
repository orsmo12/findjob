from agent_core.agents import ats


def test_comeet_url_prefers_job_page():
    host = "https://www.comeet.com/jobs/nayax/A1.B2C/dev/D3.E4F"
    assert ats.comeet_url({"uid": "D3.E4F", "url_active_page": "https://www.nayax.com/careers/", "url_comeet_hosted_page": host}) == host
    act = "https://co.com/careers/?coref=1&comeet_pos=D3.E4F"
    assert ats.comeet_url({"uid": "D3.E4F", "url_active_page": act, "url_comeet_hosted_page": host}) == act
    assert ats.comeet_url({"url_active_page": "https://co.com/jobs"}) == "https://co.com/jobs"


def test_url_fixes_only_generic_pages():
    from agent_core import cloud_store as db
    new = "https://www.comeet.com/jobs/nayax/A1.B2C/dev/D3.E4F"
    rows = [{"id": "j-1", "card": {"url": "https://www.nayax.com/careers/", "title": "Dev"}},
            {"id": "j-2", "card": {"url": "https://www.comeet.com/jobs/x/1"}},
            {"id": "j-3", "card": {"url": "https://co.com"}}]
    out = db.url_fixes(rows, {"j-1": new, "j-2": new})
    assert list(out) == ["j-1"] and out["j-1"]["url"] == new and out["j-1"]["title"] == "Dev"
