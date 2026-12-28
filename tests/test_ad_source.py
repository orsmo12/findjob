"""28.12: שם המקור על הכפתור תואם לכתובת שהוא פותח, ולא מציג שמות פנימיים."""
import json, re, shutil, subprocess
from pathlib import Path
SRC = (Path(__file__).resolve().parents[1] / "prototype/src/app1_head.js").read_text(encoding="utf-8")


def test_ad_button_names_the_site_it_opens():
    if not shutil.which("node"):
        return
    code = re.search(r"function srcName.*?(?=\nfunction fromFeed)", SRC, re.S).group(0)
    cases = [("https://il.linkedin.com/jobs/view/1", "Telegram", " ב-LinkedIn"), ("https://il.indeed.com/viewjob?jk=1", "LinkedIn", " ב-Indeed"),
             ("https://acme.com/careers/1", "LinkedIn", " באתר החברה"), ("https://acme.com/career", "comeet", " באתר החברה"),
             ("https://notlinkedin.com/1", "הוספת בעצמך", ""), ("https://boards.greenhouse.io/a/1", "אתר החברה", " באתר החברה"),
             ("https://t.me/a/1", "Telegram", " ב-Telegram"), ("", "", "")]
    out = subprocess.run(["node", "-e", code + f";console.log(JSON.stringify({json.dumps([c[:2] for c in cases])}.map(([url,src])=>adAt({{url,src}}))))"],
                         capture_output=True, text=True, check=True).stdout
    assert json.loads(out) == [c[2] for c in cases], out
