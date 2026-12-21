"""
user_diag.py — כלי מפתח: למה משתמש מסוים מקבל את המשרות שהוא מקבל. קריאה בלבד ואנונימי (הריפו ציבורי):
בלי שמות, בלי מייל, בלי קורות חיים. משתמש לפי מספר הסדר בהרשמה (0 = הראשון). ברירת מחדל: האחרון שנרשם.
  python scripts/user_diag.py [מספר] [ימים=10]
"""
import os
import re
import sys
from collections import Counter
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from agent_core import cloud_store as db
from agent_core.profile import normalize_answers, build_search_plan
from scripts.insights import get


from agent_core.handoffs import cv_mixed, _CV_HEADS   # noqa: E402


def logo_stats(rows: list) -> str:
    """21.12: למה לוגואים נעלמים. מונים בלבד: מקור הלוגו, תוקף הקישור של LinkedIn (e=), ותשובת השרת לדגימה."""
    import time
    from collections import Counter
    import httpx
    now, c, exp, smp = time.time(), Counter(), Counter(), []
    for r in rows:
        card = r.get("card") or {}
        lg, site = card.get("logo") or "", card.get("site") or ""
        host = re.sub(r"^https?://([^/]+).*", r"\1", lg) if lg else ("site" if site else "none")
        c[host + ("+site" if lg and site else "")] += 1
        m = re.search(r"[?&]e=(\d{9,11})", lg)
        if m:
            exp["פג" if int(m.group(1)) < now else "בתוקף"] += 1
            if len(smp) < 4:
                smp.append(lg)
    st = []
    for u in smp:
        try:
            st.append(httpx.get(u, timeout=10).status_code)
        except Exception:  # noqa: BLE001
            st.append("err")
    return f"לוגואים ({len(rows)} משרות): מקור {dict(c.most_common(6))}, LinkedIn לפי e= {dict(exp)}, דגימה {st}"


def cv_shape(t: str) -> str:
    """13.12: למה קורות החיים מעורבבים, במדדים בלבד (בלי הטקסט). כותרות החלקים הן מילים כלליות ולכן מותר להציג."""
    import statistics
    ls = [l for l in str(t or "").split("\n") if l.strip()]
    heb = re.findall(r"[\u05D0-\u05EA]+", t or "")
    fin_start = sum(1 for w in heb if len(w) > 1 and w[0] in "םןץףך")      # אות סופית בתחילת מילה = עברית הפוכה
    fin_mid = sum(1 for w in heb if len(w) > 1 and any(c in "םןץףך" for c in w[:-1]))
    mixed = [l for l in ls if len(l) < 160 and len({x.group(0).lower() for x in _CV_HEADS.finditer(l)}) >= 2]
    heads = [sorted({x.group(0).lower() for x in _CV_HEADS.finditer(l)}) + [f"{len(l)} תווים, {len(l.split())} מילים"] for l in mixed][:6]
    return (f"צורת קו״ח: {len(ls)} שורות, אורך חציוני {int(statistics.median(len(l) for l in ls)) if ls else 0}, "
            f"מילים בעברית {len(heb)} (אות סופית בהתחלה {fin_start}, באמצע {fin_mid}), "
            f"שורות עם 2 כותרות {len(mixed)}: {heads}, "
            f"שורות עם 3+ רווחים רצופים {sum(1 for l in ls if '   ' in l)}")   # noqa: E402  (עבר לשם 7.12: גם הסריקה משתמשת בזה)


def age(p):
    try:
        return (date.today() - date.fromisoformat(str(p)[:10])).days
    except ValueError:
        return None


def plan_for(uid, p, st):
    """תוכנית החיפוש כמו ב-nightly: שאילתות שנלמדו, תפקידים שאושרו וסיבות דילוג."""
    learned = db.latest_plan(uid, "meeting")
    return build_search_plan({"cv_text": p.get("cv_text") or "", "answers": p.get("answers") or {},
                              "extra_titles": [x["value"] for x in st.get("accepted") or [] if x.get("type") == "role"],
                              "drop_queries": learned.get("drop_queries") or [], "learned_queries": learned.get("add_queries") or [],
                              "skip_reasons": {k: v.get("r") for k, v in (st.get("skip") or {}).items() if isinstance(v, dict)}}).to_dict()


def main(idx=None, days=10):
    users = sorted(db.auth_users(), key=lambda u: u.get("created_at") or "")
    for i, u in enumerate(users):
        print(f"   #{i} נרשם {str(u.get('created_at'))[:16]}")
    u = users[idx if idx is not None else -1]
    uid = u["id"]
    p = (get("profiles", select="answers,state,cv_text", user_id=f"eq.{uid}") or [{}])[0]
    st, a = p.get("state") or {}, normalize_answers(p.get("answers") or {})
    print(f"\nמשתמש #{users.index(u)}: onboarded={st.get('onboarded')} | קו״ח {len(p.get('cv_text') or '')} תווים{' (נשאר ערבוב בקריאה)' if cv_mixed(p.get('cv_text')) else ''} | מפתח אישי {'כן' if st.get('ai_key') else 'לא'}")
    if cv_mixed(p.get("cv_text")):
        print("   " + cv_shape(p.get("cv_text")))
    for k in ("study", "year", "work", "exp", "scope", "domains", "field", "roles", "custom_roles", "locs", "mode", "track", "status"):
        if a.get(k):
            print(f"   {k}: {a.get(k)}")
    us = st.get("usage") or {}
    print(f"   שימוש: אבני דרך {us.get('m')} | ימים {us.get('days')} | שגיאות {us.get('err')}")
    print(f"   אירועים אחרונים: {(us.get('ev') or [])[-15:]}")
    print(f"   טלגרם: {st.get('telegram') or st.get('tg_channels') or '-'} | דילוגים עם סיבה: {Counter(v.get('r') for v in (st.get('skip') or {}).values() if isinstance(v, dict))}")
    try:
        plan = plan_for(uid, p, st)
        print(f"   תוכנית חיפוש: levels={plan.get('levels')} domains={plan.get('domains')}\n   שאילתות: {plan.get('queries')}")
    except Exception as e:  # noqa: BLE001
        plan = {}
        print(f"   תוכנית חיפוש: {e}")
    since = (datetime.now(timezone.utc) - timedelta(days=days)).isoformat()
    runs = get("runs", select="stats,created_at", user_id=f"eq.{uid}", agent="eq.hunter", created_at=f"gte.{since}", order="created_at.asc")
    for r in runs:
        s = r.get("stats") or {}
        if "collected" in s:
            print(f"   סריקה {r['created_at'][5:16]}: נאספו {s.get('collected')}, דורגו {s.get('rated')}, הוצגו {s.get('shown')} | מקורות {s.get('sources') or ''}")
    jobs = get("jobs", select="card,fit,decision,created_at", user_id=f"eq.{uid}", created_at=f"gte.{since}", order="created_at.desc")
    shown = [j for j in jobs if j.get("decision") != "filtered"]
    print(f"\nמשרות שהוצגו ב-{days} ימים: {len(shown)} | לפי מקור {dict(Counter((j['card'] or {}).get('src') for j in shown))}")
    ages = [(j["card"] or {}).get("posted_days") if (j["card"] or {}).get("posted_days") is not None else age((j["card"] or {}).get("posted")) for j in shown]
    known = [x for x in ages if x is not None]
    print(f"   גיל מפרסום: ידוע ל-{len(known)}/{len(shown)}, מעל 30 יום {sum(x > 30 for x in known)}, מעל 90 {sum(x > 90 for x in known)}")
    for j in shown[:40]:
        c = j["card"] or {}
        print(f"   {j['created_at'][5:10]} {str(j.get('decision') or 'ממתין'):<7} {float(j.get('fit') or 0):.1f} | {str(c.get('src'))[:12]:<12} | לפני {str(c.get('posted_days') if c.get('posted_days') is not None else '?'):>3} ימים | {c.get('title', '')[:45]} @ {c.get('co', '')[:22]}")

    # למה משרה עברה ונדחתה: סיבת הדילוג, ציון, תקרת ניסיון, השלמה, ומה הסוכן המדרג קיבל מהטעם
    from agent_core.agents.hunter import off_field, prefs_text, MIN_SHOWN, NEAR_FIT
    from agent_core.taste import learn, role_words
    skips = st.get("skip") or {}
    try:   # 21.12: קריאה אחת עם המפתח האישי, בלי נפילה למשותף, כדי לראות את השגיאה האמיתית (בלי המפתח עצמו)
        from agent_core import llm_router as LR
        k = LR.valid_key(st.get("ai_key"))
        if k:
            os.environ.pop("GROQ_API_KEY", None)
            LR.use_key(k)
            print(f"בדיקת מפתח {LR.provider_of(k)}: מודלים {LR._models_for('light')[:3]}")
            if LR.provider_of(k) == "gemini":   # 21.12: איזו צורת שליחה Google מקבלת למפתח הזה
                import httpx
                m = LR._models_for("light")[0]
                body = {"model": m, "messages": [{"role": "user", "content": "Say OK"}], "max_tokens": 5}
                r1 = httpx.post("https://generativelanguage.googleapis.com/v1beta/openai/chat/completions", json=body,
                                headers={"Authorization": "Bearer " + k}, timeout=30)
                r2 = httpx.post(f"https://generativelanguage.googleapis.com/v1beta/models/{m}:generateContent",
                                json={"contents": [{"parts": [{"text": "Say OK"}]}]}, headers={"x-goog-api-key": k}, timeout=30)
                print(f"   compat+Bearer: {r1.status_code} {r1.text[:160]!r}")
                print(f"   native+x-goog-api-key: {r2.status_code} {r2.text[:160]!r}")
            out = LR.chat("diag", "key_ping", [{"role": "user", "content": "Reply with the word OK"}], tier="light", max_tokens=20)
            print(f"   עובד: {out[:20]!r}")
    except BaseException as e:  # noqa: BLE001
        print("   נכשל:", re.sub(r"(AQ\.|AIza|gsk_|sk-)[\w.-]+", "***", str(e))[:600])
    try:
        print(logo_stats(db.all_jobs(uid, days=90)))
    except Exception as e:  # noqa: BLE001
        print("   לוגואים: שגיאה", str(e)[:80])
    try:
        plan["taste"] = learn(db.all_jobs(uid, days=60), skips, st.get("taste_off") or [], role_words(plan))
        print(f"\nטעם: { {k: plan['taste'][k] for k in ('likes', 'dislikes', 'avoid_cos', 'avoid_locs', 'reasons', 'own', 'n')} }")
        print(f"   prefs_text לסוכן המדרג: {prefs_text(plan)[:600]}")
    except Exception as e:  # noqa: BLE001
        print(f"   טעם: {e}")
    print(f"\nהחלטות בפירוט (סף 3.5, השלמה ל-{MIN_SHOWN} מ-{NEAR_FIT}):")
    for j in [j for j in jobs if j.get("decision") in ("skip", "removed", "save", "applied")][:40]:
        c, k = j["card"] or {}, skips.get((j["card"] or {}).get("id")) or {}
        print(f"   {j['decision']:<7} {float(j.get('fit') or 0):.1f} near={int(bool(c.get('near')))} off_field={int(off_field({'title': c.get('title')}, plan))} "
              f"gap={c.get('level_gap') or '-'} dims={c.get('dims') or {}} | סיבה={k.get('r') or '-'} {('«' + k['x'] + '»') if k.get('x') else ''} | q={c.get('q') or '?'} | {str(c.get('title'))[:50]}")
    qs = {}
    for r in runs:
        for q, v in ((r.get("stats") or {}).get("queries") or {}).items():
            t = qs.setdefault(q, [0, 0, 0]); t[0] += v.get("got", 0); t[1] += v.get("new", 0); t[2] += v.get("fit", 0)
    print("\nתשואה לפי שאילתה (נאספו → חדשות → עברו סף):")
    for q, (g, n, f) in sorted(qs.items(), key=lambda x: -x[1][1]):
        print(f"   {str(q)[:45]:<45} {g:>5} → {n:>4} → {f:>3}")
    tot = Counter({k: 0 for k in ("same_job", "hands_on", "post", "no_desc", "deferred")})   # תמיד מודפסים, גם כשהם 0
    for r in runs:
        tot.update({k: v for k, v in (r.get("stats") or {}).items() if isinstance(v, int)})
    print(f"   סיכום משפך: {dict(tot)}")
    # הסוכנים: ריצות, משימות ותקלות של המשתמש, וטוקנים היום (מכסה משותפת, מתאפסת כל יום)
    ag = get("runs", select="agent,stats,created_at", user_id=f"eq.{uid}", created_at=f"gte.{since}")
    fails = Counter(r["agent"] for r in ag if (r.get("stats") or {}).get("failures"))
    print(f"\nריצות לפי סוכן: {dict(Counter(r['agent'] for r in ag))} | עם תקלות: {dict(fails)}")
    tk = get("agent_tasks", select="kind,status", user_id=f"eq.{uid}", created_at=f"gte.{since}") or []
    print(f"   agent_tasks: {dict(Counter((t.get('kind'), t.get('status')) for t in tk))}")
    for d, ag in sorted((db.system_memory("budget_hist").get("days") or {}).items())[-7:]:
        print(f"   טוקנים {d}: " + ", ".join(f"{a} {sum(v.values()):,}" for a, v in sorted(ag.items(), key=lambda x: -sum(x[1].values()))))
    for f in (db.system_memory("budget").get("files") or {}).values():
        d = f if isinstance(f, dict) else {}
        for k, u in (d.get("usage") or {}).items():
            print(f"   טוקנים {d.get('date')} {k}: {u.get('calls')} קריאות, {u.get('tokens')} טוקנים, משימות {u.get('tasks')}")
    # מכתבים: מספרים בלבד (בלי טקסט, הריפו ציבורי)
    import re, statistics
    from agent_core.agents.letter_graph import slop_in
    lrows = [j for j in (get("jobs", select="id,letter,decision", user_id=f"eq.{uid}", letter="not.is.null") or []) if (j.get("letter") or {}).get("text")]
    lt = [j["letter"] for j in lrows]
    if lrows:
        from agent_core.handoffs import LETTER_V
        print(f"\nמכתבים ישנים (מתחת ל-v{LETTER_V}) לפי החלטה: {dict(Counter(j.get('decision') for j in lrows if (j['letter'].get('v') or 0) < LETTER_V))} (רק שמורות נכתבות מחדש)")
        sc = [x["score"] for x in lt if x.get("score")]
        if sc:
            print(f"   6 הכללים (מכתבים חדשים, {len(sc)}): " + ", ".join(f"{k} {sum(bool(d.get(k)) for d in sc)}/{len(sc)}" for k in sc[0]))
            for lab, grp in (("בחלקים", [x["score"] for x in lt if x.get("score") and x.get("parts")]),
                             ("מלא או לפני הסימון (7.12)", [x["score"] for x in lt if x.get("score") and not x.get("parts")])):
                if grp:
                    print(f"     {lab} ({len(grp)}): " + ", ".join(f"{k} {sum(bool(d.get(k)) for d in grp)}/{len(grp)}" for k in grp[0]))
        from agent_core.agents.letter_graph import letter_why   # למה נכשל: קודים בלבד, בלי טקסט
        cards = {j["id"]: j.get("card") or {} for j in (get("jobs", select="id,card", user_id=f"eq.{uid}", letter="not.is.null") or [])}
        why = Counter(c for j in lrows if (j["letter"].get("v") or 0) >= LETTER_V
                      for c in letter_why(j["letter"]["text"], {"title": cards.get(j.get("id"), {}).get("title"), "co": cards.get(j.get("id"), {}).get("co"), "loc": cards.get(j.get("id"), {}).get("loc")}))
        print(f"   למה נכשל (קודים): {dict(why.most_common(12))}")
        for j in lrows:   # מבנה לכל מכתב שנכשל בפתיחה/סגירה: פסקאות, איפה החברה והתואר, מילים לפסקה (בלי טקסט)
            if (j["letter"].get("v") or 0) >= LETTER_V:
                c = cards.get(j.get("id"), {})
                w = letter_why(j["letter"]["text"], {"title": c.get("title"), "co": c.get("co"), "loc": c.get("loc")})
                if any(x.startswith(("closing", "opening")) for x in w):
                    print("     " + " ".join(w))
    if lt:
        wc = [len(x["text"].split()) for x in lt]
        paras = [x["text"].strip().split("\n\n") for x in lt]
        firsts = Counter(re.sub(r"\W+", " ", (pp[1] if len(pp) > 1 else pp[0]).lower())[:60] for pp in paras)
        prj = Counter(tuple(sorted(x.get("projects") or [])) for x in lt)
        print(f"\nמכתבים: {len(lt)} | גרסאות {dict(Counter(x.get('v') for x in lt))} | שפה {dict(Counter(x.get('lang') for x in lt))} | סבבי תיקון {dict(Counter(x.get('rounds') for x in lt))} | לא עברו בדיקת אמת {sum(not x.get('checked') for x in lt)}")
        print(f"   מילים: חציון {statistics.median(wc)}, טווח {min(wc)}–{max(wc)} | פסקאות {dict(Counter(len(pp) for pp in paras))} | ביטויים שחוקים {sum(bool(slop_in(x['text'])) for x in lt)}")
        print(f"   פתיחות שונות: {len(firsts)}/{len(lt)} (הנפוצה ×{firsts.most_common(1)[0][1]}) | צירופי פרויקטים שונים: {len(prj)} (הנפוץ ×{prj.most_common(1)[0][1]}) | בלי פרויקט {sum(not x.get('projects') for x in lt)}")
        print(f"   העתקת מכתב (אירועים אחרונים): {sum(1 for e in (us.get('ev') or []) if e.get('e') == 'letter_copy')} | אחרונה {(us.get('m') or {}).get('letter_copy')}")

if __name__ == "__main__":
    main(int(sys.argv[1]) if len(sys.argv) > 1 and sys.argv[1] != "" else None, int(sys.argv[2]) if len(sys.argv) > 2 else 10)
