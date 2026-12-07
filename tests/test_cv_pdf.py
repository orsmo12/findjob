"""קורות חיים ומכתב כ-PDF (app3.js, בין CVPDF-START ל-CVPDF-END): חיבור שורות שנשברו, כותרות, תבליטים,
פריסה לעמוד אחד וקיצור. בעקבות המשוב של לירן (29.11): חצאי שורות, דף שני חתוך. רץ ב-node; בלי node מדלג."""
import json, re, shutil, subprocess
from pathlib import Path
SRC = (Path(__file__).resolve().parents[1] / "prototype" / "src" / "app3.js").read_text(encoding="utf-8")
CODE = SRC[SRC.index("/* CVPDF-START"):SRC.index("/* CVPDF-END */")] + re.search(r"function cvTrimPick\(.*\n", SRC).group(0)
FONT = "const F={widthOfTextAtSize:(t,s)=>t.length*s*.5};"

def js(expr, data=None):
    if not shutil.which("node"):
        return None
    prog = "const escB=x=>x;" + CODE + FONT + "const D=JSON.parse(require('fs').readFileSync(0,'utf8'));process.stdout.write(JSON.stringify(" + expr + "))"
    r = subprocess.run(["node", "-e", prog], input=json.dumps(data), capture_output=True, text=True, timeout=20)
    assert r.returncode == 0, r.stderr
    return json.loads(r.stdout)

CV = """Dana Levi
052-1234567 | dana@example.com | LinkedIn: Dana Levi
Summary
B.Sc. graduate in Computer Science with expertise in Backend Engineering ,
FastAPI , Microservices , and
Cloud Infrastructure (AWS, Kubernetes, Docker). Passionate about clean code.
Experience
Acme | Backend Developer | 2023 - Present
● Built REST APIs in Python serving millions of requests per day for the payments team and
partners across three regions.
● Led the migration to Kubernetes.
Education
B.Sc. in Computer Science | HIT | 2024"""


def test_blocks_join_broken_lines_and_detect_sections():
    b = js("cvBlocks(D)", CV)
    if b is None:
        return
    kinds = [x["t"] for x in b]
    assert kinds[:3] == ["name", "contact", "h"]
    assert [x["x"] for x in b if x["t"] == "h"] == ["Summary", "Experience", "Education"]   # גם כותרת באותיות רגילות
    summary = [x["x"] for x in b if x["t"] == "p"]
    assert summary == ["B.Sc. graduate in Computer Science with expertise in Backend Engineering, FastAPI, Microservices, and "
                       "Cloud Infrastructure (AWS, Kubernetes, Docker). Passionate about clean code."]
    lis = [x["x"] for x in b if x["t"] == "li"]
    assert lis[0].endswith("partners across three regions.") and len(lis) == 2   # "●" הוא תבליט, והשורה השבורה מתחברת
    assert [x["x"] for x in b if x["t"] == "role"] == ["Acme | Backend Developer | 2023 - Present", "B.Sc. in Computer Science | HIT | 2024"]


def test_label_line_is_not_glued_to_previous():
    b = js("cvBlocks(D)", "Name\nSkills\nLanguages: Python, Java, TypeScript, Go, Rust, Kotlin and a few more of them\nFrameworks: React, FastAPI")
    if b is None:
        return
    assert [x["x"] for x in b if x["t"] == "p"][-1] == "Frameworks: React, FastAPI"


def test_layout_one_page_then_tighter_then_over():
    short = js("CV_LV.map(lv=>cvLayout(cvBlocks(D),{r:F,b:F},lv).length)", CV)
    if short is None:
        return
    assert short == [1, 1, 1]
    long_cv = CV + "\n" + "\n".join(f"● Bullet number {i} with enough words to wrap onto a second printed line in the page width here" for i in range(45))
    pages = js("CV_LV.map(lv=>cvLayout(cvBlocks(D),{r:F,b:F},lv).length)", long_cv)
    assert pages[0] >= 2 and pages[-1] <= pages[0]   # רמה צפופה יותר לא מוסיפה עמודים
    every_bullet_has_dot = js("cvLayout(cvBlocks(D),{r:F,b:F},CV_LV[0]).flat().filter(o=>o.t==='•').length", long_cv)
    assert every_bullet_has_dot == 47                # גם תבליט שעבר לעמוד הבא


def test_font_safe_text():
    out = js("cvWin(D)", "● Python – “AI” ‏עברית ✓")
    if out is None:
        return
    assert out == "• Python – “AI” "


def test_trim_pick_only_existing_lines_and_at_most_40_percent():
    if js("1") is None:
        return
    assert js("cvTrimPick(D,10)", [3, 3, "4", 99, -1, 1.5, 7, 8, 9, 0]) == [3, 4, 7, 8]
    assert js("cvTrimPick(D,10)", None) == []
