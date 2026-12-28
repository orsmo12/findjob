"""28.12: "0–2 שנים" לא מוצג כחסר, ורק כשהסוכן קבע שהניסיון מתאים לרמה. "1–2 שנים" נשאר חסר."""
import json, re, shutil, subprocess
from pathlib import Path
SRC = (Path(__file__).resolve().parents[1] / "prototype/src/app1_head.js").read_text(encoding="utf-8")


def test_zero_years_shown_as_met():
    if not shutil.which("node"):
        return
    code = re.search(r"const ZERO_YRS=.*?(?=\nfunction fromFeed)", SRC, re.S).group(0)
    cases = [("ניסיון של עד שנתיים בפיתוח", "ok", 1), ("0-2 years of experience", "ok", 1), ("0–2 שנות ניסיון", "ok", 1),
             ("ניסיון של עד שנתיים בפיתוח", "short", 0), ("1-2 שנות ניסיון", "ok", 0), ("10-20 years", "ok", 0), ("Docker", "ok", 0)]
    out = subprocess.run(["node", "-e", code + f";console.log(JSON.stringify({json.dumps(cases)}.map(([t,level])=>zeroYrs({{level,req:[[t,0]]}}).req[0][1])))"],
                         capture_output=True, text=True, check=True).stdout
    assert json.loads(out) == [c[2] for c in cases], out
    empty = subprocess.run(["node", "-e", code + ";console.log(JSON.stringify([zeroYrs(null),zeroYrs({level:'ok'})]))"], capture_output=True, text=True, check=True).stdout
    assert json.loads(empty) == [None, {"level": "ok"}]
