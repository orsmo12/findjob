"""בדיקת עשן לאפליקציה הבנויה: כל המסכים וכל הלשוניות של חלון משרה נפתחים בלי שגיאה, גם עם משרה שמורה.
שימוש: python3 scripts/smoke_ui.py web/index.html   (או קובץ שנבנה עם build.py --cloud)
נוצרה אחרי 16.11: מסך ההגשות היה ריק רק כשהייתה משרה שמורה, ואף בדיקה לא פתחה אותו."""
import asyncio, sys, os
from playwright.async_api import async_playwright

CHECK = r"""()=>{const out=[];const ok=(n,f)=>{try{f();out.push([n,'ok'])}catch(e){out.push([n,e.message])}};
  ok('seed',()=>{document.querySelectorAll('.splash,#splash').forEach(x=>x.remove());
    setFeed({stats:{},jobs:[{id:'j1',title:'QA Automation Engineer',co:'Acme',loc:'Tel Aviv',fit:4.3,url:'https://example.com',reasons:['x'],gaps:['y'],
      dims:{req:[['Python',1],['CI/CD',0]],skills:'1/2'},tailor:{v:2,edits:[{before:'a',after:'b',why:'c'}]},letter:{text:'Dear Acme team,\n\nHello',v:6}}]});
    S.apps=[{id:'a-j1',jobId:'j1',status:'saved',date:new Date().toISOString(),letter:''},{id:'a-j2',jobId:'j1',status:'interview',date:new Date().toISOString(),when:new Date(Date.now()+864e5).toISOString()}];
    S.history=[{jobId:'zz',title:'Old',co:'Co',reason:'removed',date:new Date().toISOString()}]});
  for(const p of ['main','jobs','apps','prep','linkedin','profile','settings'])ok('page:'+p,()=>goPage(p));
  for(const g of ['open','progress','waiting','closed'])ok('apps:'+g,()=>{appGrp=g;renderApps()});
  for(const t of ['details','letter','ref'])ok('app:'+t,()=>{openApp('a-j1',t);if(document.getElementById('sheetBody').innerHTML.length<200)throw new Error('empty')});
  ok('job info',()=>openJobInfo('j1'));ok('fill how',()=>{goPage('apps');openApp('a-j1','letter');fillHow(null);if(!document.querySelector('.kc-how'))throw Error('no how')});ok('know meter',()=>{goPage('profile');const t=document.querySelector('.pv-kh .num').textContent;if(!/^\d+%$/.test(t))throw Error('know '+t)});ok('profile sections',()=>{for(const k of Object.keys(PSEC)){openProfSec(k);if(document.getElementById('profSecBody').innerHTML.length<80)throw Error('empty '+k)}closeSheet()});
  ok('ref kinds',()=>{openApp('a-j2','ref');for(const k of ['direct','mutual','cold'])refPick(k,'a-j2');if(!document.querySelector('.ref-seg'))throw Error('no seg')});
  ok('stage btn',()=>{openApp('a-j2','details');if(!document.querySelector('.app-stage'))throw Error('no stage')});
  ok('cv confirm',()=>{const a=ans();cvApply(a,{domains:['ניהול מוצר'],title:'Senior PM',exp:'יותר מ-10 שנים',mgmt:'ניהול צוות'});onbSingle=false;renderConf();
    if(!document.querySelectorAll('.cf-row').length)throw Error('no rows');confOpen='exp';renderConf();if(!document.querySelector('.cf-chips'))throw Error('no chips');
    confLater('domains');if((ans()._cv||[]).includes('domains'))throw Error('later');closeOnb&&closeOnb()});
  ok('no duplicate actions',()=>{   // 9.12: אותה פעולה פעמיים באותו חלון (המודעה המלאה, הכנה לראיון, פתיחת המשרה)
    const vis=()=>[...document.querySelectorAll('#sheetBody button,#sheetBody a,#sheetBody summary')].filter(e=>e.offsetParent!==null).map(e=>e.textContent);
    const RX=[/מודעה המלאה|כל המודעה|פתח את המשרה/,/הכנה לראיון|להכנה עם/,/לשאול את/];
    const chk=w=>{const t=vis();for(const rx of RX){const n=t.filter(x=>rx.test(x)).length;if(n>1)throw Error(w+': '+rx+' ×'+n)}};
    openJobInfo();chk('jobinfo');for(const t of ['details','letter','ref']){openApp('a-j2',t);chk('app '+t)}closeSheet()});
  ok('key tab stays',()=>{   // 14.12: פתיחת ספק המפתח לא מעבירה את דף האפליקציה
    const o=window.open,h=location.href;let n=0;window.open=()=>{n++;return {}};try{akOpen('gemini')}finally{window.open=o}
    if(n!==1||location.href!==h)throw Error('opened '+n);S.ak_pending=0;akMark(null);closeOnb()});
  ok('settings once',()=>{   // 13.12: "להוסיף מפתח" וגם "להחליף מפתח" (כפתור עם hidden שהוצג). כל פעולה פעם אחת בהגדרות ובפרופיל
    for(const pg of ['settings','profile']){goPage(pg);const t=[...document.querySelectorAll('#pg-'+pg+' button,#pg-'+pg+' a')].filter(e=>e.offsetParent!==null&&!e.closest('.dr,.tabbar,nav')).map(e=>e.textContent.trim()).filter(Boolean);
      const d=t.filter((x,i)=>t.indexOf(x)!==i);if(d.length)throw Error(pg+': '+d.join('|'));if(t.filter(x=>/^(להוסיף|להחליף|לחבר|להדביק)/.test(x)).length>1)throw Error(pg+': key x2')}});
  ok('bidi C++',()=>{   // 10.12: C++ בשורה בעברית מוצג "++C" בלי בידוד
    JOBS.j1.gaps=['C++ מודרני'];openJobInfo('j1');const t=document.querySelector('#sheetBody').innerHTML;closeSheet();if(!t.includes('\u2066C++\u2069'))throw Error('C++ not isolated')});
  ok('q list fade',()=>{openQuestions('roles');const b=document.querySelector('#onb.qmode .onb-body');const m=b&&getComputedStyle(b).webkitMaskImage;closeOnb();if(!m||m==='none')throw Error('no fade')});
  ok('kit help',()=>{openApp('a-j1','letter');kitHelp('cv','a-j1',document.querySelector('.kc-q'));if(!document.querySelector('.kc-bub'))throw Error('no bubble')});
  if(typeof openDev==='function')ok('dev tools',()=>{RUNS=[{created_at:new Date().toISOString(),stats:{usage_report:{rows:[{}],feedback:[{key:'k',name:'#1',at:'x',t:'y'}],funnel:[['a',1]],errors:[['e',1]]}}},{created_at:new Date().toISOString(),stats:{job:'n',failures:[{where:'w',user:'u',error:'e'}]}}];openDev()});ok('cv preview',()=>cvPreview('j1','a-j1'));
  return out}"""


LIGHT_IN_DARK = r"""async()=>{const out=new Set();const scan=()=>document.querySelectorAll('body *').forEach(e=>{const r=e.getBoundingClientRect();
  if(r.width<60||r.height<24||!e.offsetParent||r.top>=innerHeight||r.bottom<=0||e.closest('.cv-page'))return;/* דף קורות החיים הוא נייר לבן בכוונה */const m=getComputedStyle(e).backgroundColor.match(/[\d.]+/g);if(!m)return;
  const [R,G,B,A=1]=m.map(Number);if(A>.4&&(R+G+B)/3>200)out.add(e.tagName.toLowerCase()+'.'+[...e.classList].join('.')+(e.classList.length?'':' in .'+[...(e.parentElement.classList)].join('.')+' "'+e.textContent.trim().slice(0,30)+'"'))});
  for(const pg of ['main','jobs','apps','profile','settings','linkedin']){try{closeSheet()}catch(e){}goPage(pg);await new Promise(r=>setTimeout(r,250));scan()}
  try{goPage('apps');openApp('a-j1','letter');await new Promise(r=>setTimeout(r,400));scan();openApp('a-j1','details');await new Promise(r=>setTimeout(r,300));scan()}catch(e){}
  try{closeSheet();openJobInfo('j1');await new Promise(r=>setTimeout(r,300));scan()}catch(e){}
  return [...out]}"""


DEMO = r"""async()=>{const out=[],w=ms=>new Promise(r=>setTimeout(r,ms)),ok=async(n,f)=>{try{await f()}catch(e){out.push(n+': '+e.message)}};
  await ok('open',()=>{if(ME||SB)throw Error('client');if(!document.querySelector('#demoBar button').offsetParent)throw Error('no bar');if(!document.querySelector('.dm-card'))throw Error('no card')});
  /* כל כפתור גלוי בכל מסך נלחץ פעם אחת (חוץ מיציאה) */
  for(const pg of ['main','jobs','apps','prep','linkedin','office','profile','settings'])await ok('page '+pg,async()=>{goPage(pg);await w(60);
    const n=document.querySelectorAll('#pg-'+pg+' button').length;for(let i=0;i<n;i++){const b=document.querySelectorAll('#pg-'+pg+' button')[i];if(!b||!b.offsetParent||b.disabled)continue;
      const t=b.textContent.trim().slice(0,30);try{b.click()}catch(e){out.push(pg+' "'+t+'": '+e.message)}await w(5);closeSheet();closeOnb();if(typeof tourEnd==='function'&&document.querySelector('#tour'))tourEnd();if(curPg!==pg)goPage(pg)}});
  for(const t of ['details','letter','ref'])await ok('app '+t,()=>{for(const a of [...S.apps])openApp(a.id,t);closeSheet()});
  for(const f of ['openAddJob','openOnb','confirmWipe','pushToggle','openFeedback'])await ok('lock '+f,()=>{window[f]?window[f]():eval(f+'()');if(!/אחרי הרשמה/.test(document.querySelector('#sheetBody').textContent))throw Error('open')});
  await ok('chat',()=>{closeSheet();toggleChat(true);for(const q of ['מה הכי חשוב לעשות היום?','שאלה חופשית'])chatAsk(q);if(S.chat.filter(m=>m.role==='assistant').length<2)throw Error('no answer');toggleChat()});
  setTheme('dark');save();setTheme('light');await w(900);
  let net=0;try{await fetch('https://example.com/');net=1}catch(e){}if(net)out.push('network open');
  return out}"""


async def demo(b, path):
    """מצב דמו: כל כפתור נלחץ, בלי שגיאות, בלי אף בקשה לשרת, ובלי לשנות את מה ששמור במכשיר של משתמש מחובר."""
    bad = []
    for w in (390, 1440):
        cx = await b.new_context(viewport={"width": w, "height": 900})
        pg = await cx.new_page()
        errs, reqs = [], []
        pg.on("pageerror", lambda e: errs.append(str(e)))
        pg.on("request", lambda r: reqs.append(r.url) if r.url.startswith("http") and "fonts.g" not in r.url else None)
        await pg.add_init_script("if(!localStorage.getItem('keep')){localStorage.setItem('keep','1');localStorage.setItem('findjob_state3','{\"mine\":1}');localStorage.setItem('fj_theme','light');localStorage.setItem('sb-x-auth-token','t')}")
        await pg.goto("file://" + os.path.abspath(path) + "?demo")
        await pg.wait_for_timeout(1500)
        before = await pg.evaluate("JSON.stringify(localStorage)")
        bad += [f"demo {w}px {x}" for x in await pg.evaluate(DEMO)]
        if await pg.evaluate("JSON.stringify(localStorage)") != before:
            bad.append(f"demo {w}px: האחסון במכשיר השתנה")
        bad += [f"demo {w}px pageerror: {e}" for e in errs] + [f"demo {w}px בקשה: {u}" for u in reqs if not u.startswith("https://example.com/")]
        await cx.close()
    return bad


async def main(path):
    async with async_playwright() as p:
        exe = "/usr/bin/google-chrome" if os.path.exists("/usr/bin/google-chrome") else None
        b = await p.chromium.launch(executable_path=exe, args=["--no-sandbox"])
        bad = []
        for w, theme in ((390, "light"), (1440, "light"), (390, "dark")):
            pg = await b.new_page(viewport={"width": w, "height": 900})
            errs = []
            pg.on("pageerror", lambda e: errs.append(str(e)))
            await pg.goto("file://" + os.path.abspath(path))
            await pg.wait_for_timeout(1200)
            if theme == "dark":
                await pg.evaluate("setTheme('dark')")
            res = await pg.evaluate(CHECK)
            bad += [f"{w}px {theme} {n}: {r}" for n, r in res if r != "ok"]
            if theme == "dark":   # במצב כהה: אין משטח בהיר גדול (נשאר לבן מהעיצוב הבהיר)
                light = await pg.evaluate(LIGHT_IN_DARK)
                bad += [f"{w}px dark: משטח בהיר {x}" for x in light]
            # שגיאות שקשורות לשרת האמיתי (אין רשת בבדיקה) לא נחשבות
            bad += [f"{w}px pageerror: {e}" for e in errs if not any(x in e for x in ("supabase", "fetch", "Failed to"))]
        bad += await demo(b, path)
        await b.close()
    for x in bad:
        print("✗", x)
    print("smoke: " + ("הכל תקין ✓" if not bad else f"{len(bad)} תקלות ✗"))
    sys.exit(1 if bad else 0)

asyncio.run(main(sys.argv[1] if len(sys.argv) > 1 else "web/index.html"))
