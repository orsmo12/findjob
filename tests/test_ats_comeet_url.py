from agent_core.agents import ats


def test_comeet_url_prefers_job_page():
    host = "https://www.comeet.com/jobs/nayax/A1.B2C/dev/D3.E4F"
    assert ats.comeet_url({"uid": "D3.E4F", "url_active_page": "https://www.nayax.com/careers/", "url_comeet_hosted_page": host}) == host
    act = "https://co.com/careers/?coref=1&comeet_pos=D3.E4F"
    assert ats.comeet_url({"uid": "D3.E4F", "url_active_page": act, "url_comeet_hosted_page": host}) == act
    assert ats.comeet_url({"url_active_page": "https://co.com/jobs"}) == "https://co.com/jobs"
