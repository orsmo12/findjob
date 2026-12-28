/* ═════════ מצב דמו: ‎/?demo ═════════
   רץ רק בדפדפן: לא נוצר חיבור ל-Supabase, הדפדפן חוסם כל קריאת רשת (demoSeal), ושום דבר לא נשמר (LS ב-app1_head.js).
   לכן משתמש מחובר שנכנס לדמו לא מושפע. כל החברות, המשרות והאנשים כאן מומצאים. רענון = התחלה מחדש. */
function demoSeal(){const m=document.createElement('meta');m.httpEquiv='Content-Security-Policy';m.content="connect-src 'none'; form-action 'none'";document.head.appendChild(m)}
const demoExit=()=>{location.href=location.pathname};   // בלי ‎?demo: מסך הכניסה, או החשבון של מי שכבר מחובר
function demoLock(){closeOnb();openSheet(`<h3 id="sheetTitle">זה זמין אחרי הרשמה</h3><p class="sheet-sub" style="margin:6px 0 4px">בדמו אפשר לראות ולנסות את כל המסכים, אבל בלי AI חי, בלי העלאת קבצים ובלי לשמור.</p>
  <p lang="en" dir="ltr" class="dm-en">Live AI, uploads and saving are off in the demo. Sign up to use findjob with your own CV.</p>
  <button class="btn btn-primary btn-block" onclick="demoExit()">להרשמה</button><button class="btn btn-ghost btn-block" style="margin-top:8px" onclick="closeSheet()">להמשיך בדמו</button>`)}

function demoData(){
  const iso=d=>new Date(Date.now()-d*DAY).toISOString(),ex=p=>'https://example.com/'+p;   // example.com: דומיין ששמור לדוגמאות
  const mark=(bg,shape)=>/* base64: escB מוסיף תווי כיוון בין מספרים, וזה שובר נתיבי SVG */'data:image/svg+xml;base64,'+btoa(`<svg xmlns="http://www.w3.org/2000/svg" width="96" height="96" viewBox="0 0 48 48"><rect width="48" height="48" fill="${bg}"/><g fill="none" stroke="#fff" stroke-width="4" stroke-linecap="round" stroke-linejoin="round">${shape}</g></svg>`);
  const LG={Fernloop:mark('#2F6F62','<path d="M14 24c0-6 8-6 10 0s10 6 10 0-8-6-10 0-10 6-10 0"/>'),Mossbyte:mark('#4A7A46','<path d="M14 14h8v8h-8zM26 14h8v8h-8zM14 26h8v8h-8zM26 26h8v8h-8z"/>'),
    Duskfern:mark('#5B4B8A','<path d="M31 29a12 12 0 1 1-12-15 9 9 0 0 0 12 15z"/>'),Brackenly:mark('#9A5B34','<path d="M24 36V13M24 22l-8-6M24 22l8-6M24 30l-8-6M24 30l8-6"/>'),Tidepine:mark('#2E6E8E','<path d="M11 20q6-6 13 0t13 0M11 29q6-6 13 0t13 0"/>'),
    Kitestone:mark('#B5533C','<path d="M24 11l10 12-10 14-10-14zM14 23h20"/>'),Larkworks:mark('#B98322','<path d="M12 28l9-12 5 7 4-4 6 9z"/>'),Quillmoss:mark('#3E5C6A','<path d="M14 35c2-12 9-19 20-21-1 11-8 18-18 18"/>'),Otterbyte:mark('#34505F','<circle cx="24" cy="24" r="10"/><path d="M20 24h.1M28 24h.1"/>')};
  const letter=(co,role,why)=>({v:9,checked:true,lang:'en',text:`Dear ${co} team,\n\nI am a third-year Computer Science student applying for the ${role} role. ${why}\n\nFor my StudyBuddy project I built a Python service with LLM agents and a React dashboard, and wrote automated tests for it. I would be glad to show you the code and talk about the choices behind it.\n\nThank you for your time,\nNoa Regev`});
  const brief=(co,what,facts,why)=>({found:true,what,what_src:0,facts:facts.map(t=>({text:t,src:0})),why_you:why,sources:[{url:ex('about'),title:`אודות ${co} (מקור לדוגמה)`,domain:'example.com'}]});
  const prep=qs=>({no_more_tasks:true,questions:qs.map(([tag,q,h])=>({tag,q,h})),tasks:[{title:'שירות קיצור קישורים',summary:'שרת קטן שמקבל קישור ארוך, מחזיר קישור קצר וסופר כניסות.',req:['REST API','מסד נתונים','בדיקות'],time:'3–4 שעות',solution:['טבלה אחת: מזהה, קישור, מונה','יצירת מזהה קצר ובדיקה שהוא פנוי','הפניה שמעדכנת את המונה','בדיקות לקישור לא תקין ולמזהה שלא קיים'],why:'מתרגלת את מה שהמשרה מבקשת: שירות, נתונים ובדיקות.',url:ex('task'),repo:'example/tasks'}]});
  const edit=(after,why)=>({v:2,edits:[{before:'Built a study-planning app with LLM agents in Python and a React dashboard',after,why}]});
  const J=(id,co,title,loc,fit,days,req,nice,role,company,x)=>{const has=a=>a.filter(r=>r[1]).map(r=>r[0]),no=a=>a.filter(r=>!r[1]).map(r=>r[0]),miss=no(req);
    return Object.assign({id,co,title,loc,fit,posted_days:days,src:'אתר החברה',url:ex('jobs/'+id),logo:LG[co],reasons:has(req).slice(0,3),gaps:(miss.length?miss:no(nice)).slice(0,2),tags:has(req).filter(t=>/^[A-Za-z.+#]+$/.test(t)),
      dims:{req,nice,gn:!miss.length,level:'ok',skills:`${has(req).length}/${req.length}`},desc:role,about:{role,company}},x||{})};
  const Q=[['פרויקט','מה הפרויקט הכי טוב שבנית, ומה היה קשה בו?','מצב, משימה, פעולה, תוצאה. כדאי לתת מספר אחד לפחות.'],['Python','איך בודקים שירות שתלוי ב-API חיצוני?','תשובה מדומה בבדיקות, ובדיקה אחת מול ה-API האמיתי.'],['SQL','שאילתה איטית. מה בודקים קודם?','תוכנית הביצוע, אינדקסים, וכמה שורות חוזרות.']];
  return{iso,
    jobs:[
      J('d1','Fernloop','Junior AI Engineer','תל אביב · היברידי',4.6,0,[['Python',1],['סוכנים מבוססי LLM',1],['React',1],['Git',1]],[['Docker',0],['תואר במדעי המחשב',1]],'פיתוח סוכנים מבוססי LLM ב-Python, וממשק ב-React שמציג את התוצאות ללקוחות.','סטארט-אפ קטן שבונה כלי AI לצוותי שירות.',{letter:letter('Fernloop','Junior AI Engineer','Building LLM agents that people rely on every day is the work I enjoy most.'),tailor:edit('Built LLM agents in Python and a React dashboard for a study-planning app','המודעה פותחת בסוכנים וב-Python')}),
      J('d2','Mossbyte','Full Stack Developer','רמת גן',4.3,1,[['React',1],['Node.js',1],['SQL',1]],[['TypeScript',0]],'פיתוח מוצר לניהול לוחות זמנים, מהשרת ועד המסך.','חברת מוצר עם צוות פיתוח של שמונה אנשים.',{letter:letter('Mossbyte','Full Stack Developer','I like owning a feature from the database to the screen.')}),
      J('d3','Duskfern','Python Developer','הרצליה · היברידי',4.1,1,[['Python',1],['REST APIs',1],['SQL',1]],[['Kafka',0]],'פיתוח שירותי צד שרת שמעבדים נתונים בזמן אמת.','פלטפורמה לניטור מערכות ענן.',{letter:letter('Duskfern','Python Developer','Python services and clean APIs are where I have the most practice.')}),
      J('d4','Brackenly','QA Automation Engineer','תל אביב',3.8,2,[['Python',1],['Git',1],['Playwright',0]],[['CI/CD',0]],'כתיבת בדיקות אוטומטיות לאפליקציית ווב ולשירותים שמאחוריה.','מערכת הזמנות לעסקים קטנים.',{letter:letter('Brackenly','QA Automation Engineer','Writing tests for my own projects taught me how much they save later.')}),
      J('d5','Kitestone','Backend Developer','תל אביב · היברידי',4.4,8,[['Python',1],['SQL',1],['בדיקות אוטומטיות',1]],[['Redis',0],['Docker',0]],'פיתוח שירותי צד שרת למערכת תשלומים.','חברת פינטק שמפתחת תשתית תשלומים לחנויות.',{letter:letter('Kitestone','Backend Developer','Payments need careful, well-tested code, and that is how I like to work.'),brief:brief('Kitestone','מפתחת תשתית תשלומים לחנויות קטנות.',['הצוות עובד ב-Python וב-PostgreSQL','גייסה השנה לצוות הפיתוח'],['פרויקט StudyBuddy כולל שירות Python עם בדיקות']),prep:prep(Q),tailor:edit('Built and tested a Python service with LLM agents and a React dashboard for a study-planning app','המודעה מדגישה בדיקות')}),
      J('d6','Larkworks','Junior Software Engineer','פתח תקווה',4.2,5,[['Python',1],['React',1],['Git',1]],[['AWS',0]],'פיתוח כלים פנימיים לצוותי תפעול.','מערכת לניהול משלוחים.',{letter:letter('Larkworks','Junior Software Engineer','Tools that save people time every day are fun to build.'),brief:brief('Larkworks','מערכת לניהול משלוחים לעסקים.',['מפתחת את כל המוצר בישראל'],['ניסיון ב-React וב-Python']),prep:prep(Q),tailor:edit('Built a study-planning app: LLM agents in Python and a React dashboard','ניסוח קצר וברור יותר')}),
      J('d7','Tidepine','Data Engineer','תל אביב',4.0,10,[['Python',1],['SQL',1]],[['Spark',0]],'בניית תהליכי נתונים וניטור האיכות שלהם.','ניתוח נתוני אנרגיה לבניינים.',{letter:letter('Tidepine','Data Engineer','I enjoy turning messy data into something people can trust.')}),
      J('d8','Quillmoss','Frontend Developer','רעננה',3.9,14,[['React',1],['CSS',1]],[['TypeScript',0]],'פיתוח ממשק עריכה לצוותי תוכן.','כלי כתיבה לצוותים.',{letter:letter('Quillmoss','Frontend Developer','I care about interfaces that stay simple as they grow.')}),
      J('d9','Otterbyte','Software Developer','חיפה',3.7,20,[['Python',1],['Git',1]],[['C++',0]],'פיתוח תוכנה למכשירי מדידה.','ציוד מדידה למעבדות.',{letter:letter('Otterbyte','Software Developer','Software that meets the physical world is a direction I want to learn.')})],
    cv:`Noa Regev
noa@example.com | Tel Aviv

Profile
Third-year Computer Science student who likes building useful tools with Python and React

Projects
StudyBuddy | 2026
• Built a study-planning app with LLM agents in Python and a React dashboard
• Wrote automated tests and a REST API with a SQL database
Bus Watch | 2025
• Built a Node.js app that shows live bus arrivals on a map

Education
B.Sc. in Computer Science, 2024 - present

Skills
Python, JavaScript, React, Node.js, SQL, Git, HTML, CSS`}}

/* צ'אט: תשובות מוכנות לשאלות המוצעות. כל שאלה אחרת מקבלת הסבר, בלי AI */
const DEMO_QA=[['איזו משרה חדשה הכי מתאימה לי?',/מתאימ|משרה חדשה/,'**Junior AI Engineer ב-Fernloop**, התאמה 4.6.\n- Python, React וסוכנים מבוססי LLM מופיעים בפרויקט StudyBuddy\n- חסר: Docker, אבל זה יתרון ולא חובה'],
  ['תתרגל איתי ראיון ל-Kitestone',/תרגל|ראיון/,'בוא נתחיל. שאלה ראשונה: איך בודקים שירות שתלוי ב-API חיצוני?\n- רמז: תשובה מדומה בבדיקות, ובדיקה אחת מול ה-API האמיתי\n\nאחרי הרשמה אפשר לענות כאן ולקבל משוב.'],
  ['מה הכי חשוב לעשות היום?',/חשוב|היום/,'1. להתכונן לראיון ב-Kitestone. השאלות כבר מוכנות.\n2. להגיש ל-Larkworks: המכתב מוכן, והמשרה מחכה כמה ימים.']];
function demoChat(v){S.chat=S.chat||[];S.chat.push({role:'user',content:v});const hit=DEMO_QA.find(q=>q[0]===v)||DEMO_QA.find(q=>q[1].test(v)),r=hit?hit[2]:'בדמו אני עונה רק על השאלות המוכנות למטה. אחרי הרשמה אני עונה על כל שאלה, לפי קורות החיים והמשרות שלך.';
  S.chat.push({role:'assistant',content:r});addBotMsg(r,null,S.chat.length-1);chatSugs()}

function demoBar(){document.documentElement.classList.add('demo');
  document.body.insertAdjacentHTML('afterbegin','<div id="demoBar" role="region" aria-label="מצב דמו"><div><span><b>דמו</b> · חברות ומשרות מומצאות</span><button onclick="demoExit()">להרשמה</button></div></div>')}
function demoCard(){if(S.demoCardOff)return;const at=document.querySelector('#homeScroll .greet');if(!at)return;
  at.insertAdjacentHTML('beforebegin',`<section class="dm-card" lang="en" dir="ltr" aria-labelledby="dmH"><button class="dm-x" aria-label="Close" onclick="S.demoCardOff=1;this.parentNode.remove()">✕</button><h2 id="dmH">You are in the findjob demo</h2><p>Six AI agents run a job search. The app is in Hebrew. Start here:</p>
    ${[["goPage('jobs')",'See why a job fits'],["goPage('apps');openApp('a-d5','letter')",'Open a ready application kit'],["goPage('office')",'Visit the agents’ office']].map(([go,t])=>`<button class="dm-r" onclick="${go}"><span>${t}</span><span aria-hidden="true">›</span></button>`).join('')}</section>`)}

function demoBoot(){
  demoSeal();const D=demoData(),{iso}=D,iv=new Date(Date.now()+2*DAY);while([5,6].includes(iv.getDay()))iv.setDate(iv.getDate()+1);iv.setHours(14,0,0,0);
  /* כל מה שדורש שרת, AI, קובץ או חשבון. שם שנמחק מהקוד יפיל את tests/test_demo.py */
  openAddJob=submitAddJob=requestMoreTasks=prepNow=parseMail=cvTrim=openOnb=openQuestions=onCvFile=onCvEnFile=onLiFile=openFeedback=sendFeedback=pushToggle=confirmWipe=openLetterPrefs=openKitEdit=
    saveGithub=saveLinkedin=savePortfolio=addTarget=editTarget=renameTarget=confirmTarget=addChannel=openCvSuggest=editCvText=cvEditOwn=saveAiKey=removeAiKey=akOpen=buildPack=demoLock;
  akStatus=()=>'';targetCompanies=()=>realTargets()||[];   // בלי מצב מפתח, ובלי חברות מהקטלוג האמיתי
  cloudChat=demoChat;chatSugs=()=>{$('chatSugs').innerHTML=DEMO_QA.map(q=>`<button onclick="chatAsk(this.textContent)">${escB(q[0])}</button>`).join('')};
  const home=renderHome;renderHome=()=>{home();demoCard()};
  document.addEventListener('click',e=>{const t=e.target.closest('a[target="_blank"],input[type=file],label[for]');if(!t)return;
    if(t.tagName==='LABEL'){const f=$(t.htmlFor);if(!f||f.type!=='file')return}
    e.preventDefault();e.stopPropagation();t.tagName==='A'?toast('בדמו הקישורים החיצוניים כבויים'):demoLock()},true);
  Object.assign(S.profile,{first:'נועה',name:'נועה רגב',cv:D.cv,cvName:'Noa Regev CV.pdf',key:'demo',ans:{domains:['פיתוח תוכנה'],roles:['AI / ML','Full-Stack','Backend'],status:'סטודנט/ית',study:'לומד/ת לתואר',exp:'אין עדיין',scope:['משרה מלאה','משרה חלקית / משרת סטודנט'],locs:['תל אביב','גוש דן והמרכז'],mode:'היברידי',start:'מיידית',linkedin:'https://example.com/noa',github:'https://example.com/noa-code',salaryH:'לפי הצעה',kit:{email:'noa@example.com',phone:'050-0000000',city:'תל אביב',site:'https://example.com/noa',edu:'B.Sc. Computer Science, 2027',auth:'כן'}}});
  setFeed({generated_at:iso(.2),stats:{too_senior:9},jobs:D.jobs});
  const app=(n,status,d,x)=>({id:'a-d'+n,jobId:'d'+n,status,date:iso(d),letter:'',...x});
  Object.assign(S,{onboarded:true,tourDone:true,ak_snooze:Date.now(),tips:{main:1,jobs:1,apps:1,prep:1,linkedin:1,office:1,profile:1,settings:1},decisions:{d5:'save',d6:'save',d7:'save',d8:'save',d9:'save'},
    apps:[app(5,'interview',7,{when:iv.toISOString(),iv:iv.toLocaleDateString('he-IL',{weekday:'long'}).replace('יום ','')+', 14:00'}),app(6,'saved',4),app(7,'applied',9),app(8,'applied',3),app(9,'rejected',12,{stop:'applied'})],
    todos:[{id:'t1',text:'להעלות את StudyBuddy ל-GitHub',done:false}],stories:[{id:'s1',t:'StudyBuddy: באג לפני ההצגה',b:'מצב: יום לפני ההצגה הסוכן החזיר תשובות ריקות.\nמשימה: למצוא את הסיבה.\nפעולה: הוספתי יומן ובדיקה, ומצאתי מגבלת קצב.\nתוצאה: ההצגה עבדה, והבדיקה נשארה.'}]});
  LI={updated:iso(.2),fixes:[{id:'f1',t:'כותרת עם תפקיד ותחום',why:'מגייסים מחפשים לפי מילות מפתח בכותרת.',copy:'Computer Science Student | Python · React · LLM Agents'},{id:'f2',t:'תיאור עם פרויקט אחד',why:'פרויקט אמיתי מראה יותר מרשימת כישורים.',copy:'I built StudyBuddy, a study-planning app with LLM agents in Python and a React dashboard.'}],
    posts:[{id:'p1',author:'גיוס Mossbyte',role:'פוסט לדוגמה',mins:null,lang:'he',why:'חברה שמגייסת עכשיו',url:'https://example.com/post',text:'מחפשים מפתחים בתחילת הדרך. ספרו לנו על פרויקט אחד שבניתם ומה למדתם ממנו.',drafts:[{k:'ניסיון אישי',t:'בניתי אפליקציה לתכנון לימודים עם סוכנים ב-Python. הלקח הכי גדול: לכתוב בדיקות לפני שמוסיפים עוד סוכן.'},{k:'שאלה',t:'מה אתם מעדיפים לראות: פרויקט אחד לעומק, או כמה קטנים?'}]}],
    draft:'השבוע הוספתי בדיקות לסוכנים של StudyBuddy.\n\nמה שלמדתי: בדיקה קטנה שרצה בכל שינוי חוסכת שעות של חיפוש.'};
  const run=(agent,d,stats)=>({agent,created_at:iso(d),stats});
  RUNS=[run('assistant',.1,{brief_ai:{headline:'4 משרות חדשות מחכות לך',items:[{tone:'update',t:'ההכנה לראיון ב-Kitestone מוכנה',go:'prep'},{tone:'update',t:'מכתב פנייה מוכן ל-Larkworks',go:'apps'}]}}),
    run('hunter',.12,{log:'156 משרות נאספו, 4 מתאימות לך'}),run('hunter',.12,{msg:'סרקתי 156 משרות. 4 מתאימות לך, ו-9 בכירות מדי סיננתי.',to:'assistant'}),run('assistant',.15,{log:'כותב מכתב ל-Larkworks, רק ממה שכתוב בקורות החיים'}),
    run('assistant',.15,{msg:'המכתב ל-Larkworks מוכן. הוא מבוסס רק על קורות החיים והמודעה.'}),run('coach',.3,{log:'3 שאלות ומטלה אחת לראיון ב-Kitestone'}),run('coach',.3,{msg:'ההכנה לראיון ב-Kitestone מוכנה: 3 שאלות ומטלה לתרגול.'}),
    run('researcher',.5,{log:'סקירת חברה על Kitestone'}),run('strategist',1.1,{log:'תוכנית החיפוש: 3 תפקידים, 2 אזורים'}),
    run('hunter',.12,{boards:[{name:'Fernloop',status:'board',board:'אתר החברה',il:6,rel:2},{name:'Kitestone',status:'board',board:'אתר החברה',il:9,rel:1},{name:'Larkworks',status:'by_name_ok',n:1}]}),
    run('coach',2,{skills:{cards:[{skill:'Docker',jobs:3,time:'סוף שבוע',what:'אריזה של שירות עם כל מה שהוא צריך כדי לרוץ.',how:'להוסיף Dockerfile לשירות של StudyBuddy.',examples:['Fernloop','Kitestone']}]}})];
  window.__runsReady=true;applyTeam();demoBar();closeOnb();init()}
