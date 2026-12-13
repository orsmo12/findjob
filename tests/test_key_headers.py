"""13.12: מפתח Gemini חדש (AQ.) נדחה באפליקציה, ונשלח ב-Bearer שגוגל דוחה. אותו זיהוי ספק ואותה כותרת בכל שלושת המקומות:
הסוכנים (llm_router), השרת (web/api/_llm.js) והאפליקציה (cloud.js)."""
import json
import re
import subprocess
from pathlib import Path

from agent_core import llm_router as L

ROOT = Path(__file__).resolve().parent.parent
KEYS = {"gsk_" + "a" * 40: "groq", "AIzaSy" + "b" * 33: "gemini", "AQ.Ab8RN6" + "c" * 40: "gemini",
        "sk-ant-api03-" + "d" * 40: "anthropic", "sk-proj-" + "e" * 40: "openai"}
AUTH = {"groq": "Authorization", "openai": "Authorization", "gemini": "x-goog-api-key", "anthropic": "x-api-key"}


def test_python_provider_and_header():
    for k, prov in KEYS.items():
        assert L.provider_of(k) == prov, k[:6]
        assert L.valid_key(k)
        L.use_key(k)
        h = L._compat_headers(prov)
        assert AUTH[prov] in h and k in h[AUTH[prov]], prov
        assert prov != "gemini" or "Authorization" not in h
    L.use_key(None)


def _node(js: str):
    return json.loads(subprocess.run(["node", "-e", js], capture_output=True, text=True, check=True).stdout)


def test_server_matches_python():
    out = _node(f"const L=require('{ROOT}/web/api/_llm.js');const K={json.dumps(list(KEYS))};"
                "console.log(JSON.stringify(K.map(k=>{const p=L.providerOf(k);return [p,Object.keys(L.headers(p,k)).find(h=>h!=='Content-Type'&&h!=='anthropic-version'),!!L.validKey(k)]})))")
    for (k, prov), (p, h, ok) in zip(KEYS.items(), out):
        assert (p, h, ok) == (prov, AUTH[prov], True), k[:6]


def test_app_accepts_every_key():
    src = (ROOT / "prototype/src/cloud.js").read_text()
    ak = re.search(r"const AK=\{.*?\n.*?\n.*?\n.*?\}\};", src, re.S).group(0)
    fns = "\n".join(l for l in src.split("\n") if l.startswith(("const akProvOf=", "const akValid=")))
    out = _node(ak + "\n" + fns + f"\nconsole.log(JSON.stringify({json.dumps(list(KEYS))}.map(k=>[akProvOf(k),akValid(k)])))")
    for (k, prov), (p, ok) in zip(KEYS.items(), out):
        assert (p, ok) == (prov, True), k[:6]
