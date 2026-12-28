/* ═════════ applications: stages ═════════ */
const STATUSES={saved:'שמרתי',applied:'הגשתי',screening:'שיחה ראשונה',task:'מטלה או מבחן',interview:'ראיון',offer:'הצעה',accepted:'התקבלתי',rejected:'לא ממשיכים',ghosted:'אין מענה',withdrew:'ויתרתי',closed:'נסגרה'};
const CLOSED=['rejected','ghosted','withdrew','accepted','closed'];

/* ═════════ agent messages (live in the Office) ═════════ */
const UPDATES=[];

/* ═════════ LinkedIn ═════════ */
const LI_URL='https://www.linkedin.com/';
const liSearch=q=>'https://www.linkedin.com/search/results/people/?keywords='+encodeURIComponent(q);
const POSTS=[];
const LI_FIXES=[];
const PEOPLE=[];
const POST_DRAFT='';
const WEEK_GOAL={comments:5,posts:1};

/* ═════════ per-application extras ═════════ */
const REFERRALS={};
const refNote=(r,j)=>`היי ${r.name}, ראיתי שאתה ב-${j.co} ואני מתעניין במשרת ה-${nb(j.title)}. אני סטודנט למדעי המחשב. אשמח לשמוע ממך על הצוות, ואם זה מתאים, גם להמלצה.`;
const PREP={screening:{title:'שאלות סינון',lead:'',qs:[]},interview:{title:'הכנה לראיון',lead:'',qs:[]}};

/* ═════════ state ═════════ */
function defaultState(){return{
  v:2,onboarded:false,
  profile:{name:'',first:'',cv:'',cvName:'',key:'',ans:{}},qi:0,team:{},
  decisions:{},skipReasons:{},
  apps:[],
  todos:[],
  li:{handled:{},drafts:{},fixes:{},people:{},comments:0,posts:0},
  stories:[],
  history:[],notif:true,todoOpen:false,
}}
const SKEY=REAL?'state3':'state2';  // גרסה אמיתית מתחילה נקייה, בלי נתוני הדגמה
let S=LS.get(SKEY,null);
const initials=n=>{n=String(n||'?').trim();return /^[\u0590-\u05FF]/.test(n)?[...n][0]:n.slice(0,2)};
const salaryTxt=j=>j.salary||'לא פורסם';
if(!S){const old=REAL?null:LS.get('state',null);S=defaultState();if(old){S.onboarded=!!old.onboarded;S.qi=old.qi||0;if(old.profile)S.profile=Object.assign(S.profile,old.profile);}}
else S=Object.assign(defaultState(),S);
function save(){LS.set(SKEY,S);if(CLOUDM&&typeof cloudSync==='function')cloudSync()}
function applyTeam(){CAREER.agents.forEach((a,i)=>{a.name=(S.team&&S.team[a.key])||TEAM_DEFAULT[i].name});buildWorkflow()}
if(!S.team)S.team={};
if(S.profile&&S.profile.first==='Or')S.profile.first='אור';
applyTeam();
const prof=()=>S.profile;
const STATUS_SHORT={'סטודנט/ית':'סטודנט','בוגר/ת טרי/ה, מחפש/ת עבודה ראשונה':'בוגר טרי','ג׳וניור עם ניסיון של עד שנתיים':'ג׳וניור','עובד/ת ומחפש/ת לעבור':'מחפש מעבר','משתחרר/ת משירות':'משתחרר','לא עובד/ת כרגע':'מחפש עבודה'};
const goalTxt=()=>{const a=prof().ans||{};return [(a.roles||[]).slice(0,2).join(', ')||'עוד לא בחרת תפקיד',STATUS_SHORT[a.status],(a.locs||[])[0]].filter(Boolean).join(' · ')};
const queue=()=>DECK.filter(id=>!S.decisions[id]);
const appOf=id=>S.apps.find(a=>a.id===id);
const followDue=a=>a.status==='applied'&&daysSince(a.date)>=7;
const appNeedsMe=a=>a.status==='saved'||followDue(a)||['screening','task','interview'].includes(a.status);
const hotPosts=()=>CLOUDM?((typeof LI!=='undefined'&&LI.posts)||[]).filter(p=>!S.li.handled[p.id]):REAL?[]:POSTS.filter(p=>p.mins<60&&!S.li.handled[p.id]);
const fixesLeft=()=>CLOUDM?((typeof LI!=='undefined'&&LI.fixes)||[]).filter(f=>!S.li.fixes[f.id]):REAL?[]:LI_FIXES.filter(f=>!S.li.fixes[f.id]);
const liScore=()=>Math.min(100,62+Object.keys(S.li.fixes).length*8);
const nb=x=>String(x).replace(/ /g,'\u00A0');
const letterFor=()=>'';
const followText=j=>`שלום,

הגשתי לפני כשבוע מועמדות למשרת ה-${nb(j.title)}. אני עדיין מאוד מעוניין ואשמח לדעת אם יש עדכון לגבי התהליך.

תודה,
${prof().name}`;

/* clipboard with fallback (some app views refuse the async API) */
async function copyText(t,msg){
  let ok=false;
  try{await navigator.clipboard.writeText(t);ok=true}catch(e){
    try{const ta=document.createElement('textarea');ta.value=t;ta.setAttribute('readonly','');ta.style.cssText='position:fixed;opacity:0;top:0';document.body.appendChild(ta);ta.select();ok=document.execCommand('copy');ta.remove()}catch(e2){}
  }
  toast(ok?(msg||'הועתק'):'לא הצלחתי להעתיק. סמן את הטקסט והעתק ידנית');
  return ok;
}

/* מעקב שימוש ללמידה: ספירות, אבני דרך (הפעם הראשונה שמשהו קרה), 200 האירועים האחרונים ושגיאות.
   בלי תוכן: לא קורות חיים, לא מכתבים, לא מה שנכתב בצ׳אט. רק מה נלחץ ומתי. נשמר בפרופיל (state.usage) */
const MILES=['onb_done','ai_key','jobs_seen','job_save','job_skip','kit_open','letter_copy','fill_help','applied','chat','prep_now','scan_first','push_on','tour_done','tour_skip','profile_kit','my_letters','feedback'];
function track(ev,p){try{const u=S.usage=S.usage||{c:{},days:[]},now=new Date().toISOString();u.c[ev]=(u.c[ev]||0)+1;const d=now.slice(0,10);
  if(!u.days.includes(d)){u.days.push(d);u.days=u.days.slice(-60)}u.last=now;if(!u.first)u.first=now;
  if(MILES.includes(ev)){u.m=u.m||{};if(!u.m[ev])u.m[ev]=now}
  u.ev=(u.ev||[]).concat([{e:ev,t:now.slice(5,16),...(p&&typeof p==='object'?{p}:{})}]).slice(-200)}catch(e){}}
/* 13.12: גם שגיאה בפעולה אסינכרונית (fetch, await) נרשמת, ונשלחת לענן מיד */
window.addEventListener('unhandledrejection',e=>{try{const u=S.usage=S.usage||{c:{},days:[]},m=String((e.reason&&(e.reason.message||e.reason))||'').slice(0,120);if(!m)return;
  u.err=(u.err||[]).concat([{m:'async: '+m,f:'',t:new Date().toISOString().slice(5,16)}]).slice(-20);save()}catch(x){}});
window.addEventListener('error',e=>{try{const u=S.usage=S.usage||{c:{},days:[]},m=String(e.message||'').slice(0,120);if(!m)return;
  u.err=(u.err||[]).concat([{m,f:String(e.filename||'').split('/').pop().slice(0,30)+':'+(e.lineno||0),t:new Date().toISOString().slice(5,16)}]).slice(-20)}catch(x){}});

function openFeedback(){openSheet(`<h3 id="sheetTitle">משוב</h3><div class="sheet-sub">מה עבד, מה לא, מה חסר לך. כל מילה עוזרת לשפר.</div>
  <div class="field" style="margin-top:12px"><label for="fbTx" class="vh">המשוב שלך</label><textarea id="fbTx" class="textbox" rows="6" placeholder="למשל: המשרות לא בתחום שלי, או: המכתב היה ארוך מדי"></textarea></div>
  <button class="btn btn-primary btn-block" onclick="sendFeedback()">שליחה</button>`)}
function sendFeedback(){const t=($('fbTx').value||'').trim();if(!t){toast('המשוב ריק');return}S.feedback=S.feedback||[];
  S.feedback.push({t:t.slice(0,1000),at:new Date().toISOString(),page:(document.querySelector('.page.active')||{}).id||''});track('feedback');save();closeSheet();toast('תודה! המשוב נשמר')}

/* ═════════ טעינה: "הצוות עובד" ═════════
   שש נקודות, אחת לכל סוכן, נדלקות בתורן במנטה. שפה אחת לכל המתנה באפליקציה:
   - עד 300ms: כלום (שלא יהבהב).  - המתנה קצרה: הנקודות בתוך הכפתור, והכפתור נעול.
   - המתנה ארוכה (מעל 3 שניות): שלבים כתובים שמתחלפים, כדי שיהיה ברור שמשהו באמת קורה.
   - טעינת תוכן: כרטיסי שלד עם קו סריקה.  הפחתת תנועה: נקודות סטטיות, בלי סריקה. */
const LD=(cls='')=>`<span class="ld ${cls}" aria-hidden="true">${'<i></i>'.repeat(6)}</span>`;
function btnBusy(btn,on,label){if(!btn)return;
  if(on){if(btn._busy)return;btn._busy={html:btn.innerHTML,t:setTimeout(()=>{btn.innerHTML=LD('ld-s')+(label?`<span>${escB(label)}</span>`:'');btn.classList.add('is-busy')},300)};
    btn.disabled=true;btn.setAttribute('aria-busy','true');return}
  const b=btn._busy;if(!b)return;clearTimeout(b.t);btn.innerHTML=b.html;btn.classList.remove('is-busy');btn.disabled=false;btn.removeAttribute('aria-busy');btn._busy=null}
/* שלבים: מציג את הראשון, ומתקדם כל כמה שניות. השלב האחרון נשאר עד הסוף. מחזיר פונקציה לעצירה */
function stages(el,msgs,every=3500){if(!el)return()=>{};let i=0;el.setAttribute('role','status');
  const show=()=>{el.innerHTML=`<span class="stage">${LD('ld-s')}<span>${escB(msgs[i])}</span></span>`};
  const t0=setTimeout(()=>{show();el._st=setInterval(()=>{if(i<msgs.length-1){i++;show()}},every)},300);
  return()=>{clearTimeout(t0);clearInterval(el._st);el.innerHTML=''}}
const skelHtml=(n=3)=>`<div class="skel-wrap" role="status" aria-label="טוען">${'<div class="skel glass"><b></b><i></i><i></i></div>'.repeat(n)}</div>`;
