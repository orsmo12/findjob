/* ═════════ הפרופיל שלי ═════════ */
const ROW_IC={doc:'<svg viewBox="0 0 24 24"><path d="M14 3H7a2 2 0 00-2 2v14a2 2 0 002 2h10a2 2 0 002-2V8z"/><path d="M14 3v5h5"/></svg>',
  target:'<svg viewBox="0 0 24 24"><circle cx="12" cy="12" r="8"/><circle cx="12" cy="12" r="3"/></svg>',
  pin:'<svg viewBox="0 0 24 24"><path d="M12 21s-7-6.5-7-12a7 7 0 0114 0c0 5.5-7 12-7 12z"/><circle cx="12" cy="9" r="2.5"/></svg>',
  bolt:'<svg viewBox="0 0 24 24"><path d="M13 2L4 14h7l-1 8 9-12h-7z"/></svg>',
  bell:'<svg viewBox="0 0 24 24"><path d="M18 8a6 6 0 00-12 0c0 7-3 8-3 8h18s-3-1-3-8"/><path d="M13.7 21a2 2 0 01-3.4 0"/></svg>',
  globe:'<svg viewBox="0 0 24 24"><circle cx="12" cy="12" r="9"/><path d="M3 12h18M12 3a14 14 0 010 18M12 3a14 14 0 000 18"/></svg>',
  replay:'<svg viewBox="0 0 24 24"><path d="M3 12a9 9 0 109-9"/><path d="M3 4v5h5"/></svg>',
  trash:'<svg viewBox="0 0 24 24"><path d="M4 7h16M10 11v6M14 11v6M6 7l1 13h10l1-13M9 7V4h6v3"/></svg>',
  book:'<svg viewBox="0 0 24 24"><path d="M4 19.5A2.5 2.5 0 016.5 17H20V3H6.5A2.5 2.5 0 004 5.5z"/><path d="M4 19.5A2.5 2.5 0 006.5 22H20v-5"/></svg>'};
function learnedChips(){const c={};Object.values(S.skipReasons).forEach(r=>c[r]=(c[r]||0)+1);return Object.entries(c)}
/* "מה אני מחפש": כל התשובות בשורות עם כותרת, כל שורה פותחת את השאלה שלה */
function seekRows(){const a=ans(),j=x=>[].concat(x||[]).filter(v=>v&&v!==OTHER).join(', ');
  const R=[['תפקידים',j(a.roles)+(a.roles_other?` + ${a.roles_other}`:''),'roles'],['תחום',j(domainsOf(a)),'domains'],
    ['לימודים וניסיון',[a.study===OTHER?a.study_other:a.study,a.year,a.work===OTHER?a.work_other:a.work,a.exp&&('ניסיון: '+a.exp)].filter(Boolean).join(' · '),'study'],
    ['איפה ומתי',[j(a.locs),a.mode,a.start&&('התחלה '+a.start),j(a.scope)].filter(Boolean).join(' · '),'locs'],
    ['שכר',a.salary?`${a.salary} ברוטו לחודש`:'','salary']];
  return R.map(([l,v,q])=>`<button class="row seek" onclick="openQuestions('${q}')"><span class="rl"><small class="rlab">${l}</small><b dir="auto">${escB(v||'עוד לא ענית')}</b></span><span class="chev" aria-hidden="true"></span></button>`).join('')}
/* 7.12: הפרופיל כרשימות. כל שורה פותחת חלון עם התוכן המלא (לא נעלם מידע, רק יורד מהמסך הראשי) */
const PSEC={
  seek:['החיפוש שלי',()=>{const p=prof(),a=ans(),{done,total}=qProgress(),learned=learnedChips();
  const L={'בכירה מדי':'פחות משרות בכירות','מיקום':'משרות קרובות יותר','טכנולוגיה':'טכנולוגיות שמתאימות לך','לא מעניין אותי':'פחות תפקידים מהסוג שדילגת'};
  return`
      ${typeof suggestionsHtml==='function'?suggestionsHtml():''}
      ${seekRows()}
      ${done<total?`<button class="btn btn-sm btn-ghost btn-block" style="margin-top:10px" onclick="openQuestions()">להשלים את השאלון (${done} מתוך ${total})</button>`:''}
      <details class="sub-d"${S.planOpen?' open':''} ontoggle="S.planOpen=this.open"><summary>איך ${escB(N('strategist'))} מחפש בשבילך${planAlert()}<span class="cd-s">${planTags().slice(-1)}</span></summary>
      <div class="card-sub">${escB(N('strategist'))} בנה את זה מקורות החיים ומהתשובות שלך, ומעדכן בכל שינוי.</div>
      <ul class="plan-list">${planWhy().map(w=>`<li>${escB(w)}</li>`).join('')}</ul>
      <details class="sub-d"><summary>מה למדנו מהשימוש שלך<span class="cd-s">${learned.length?learned.length+" סיבות":""}</span></summary>${tasteHtml()}
      <div id="learned"><h3 class="sub-h">מה למדנו מהדילוגים</h3>
      ${learned.length?`<div class="card-sub">מהמשרות שדילגת עליהן. אם משהו לא נכון, אפשר להסיר.</div><div class="learned">${learned.map(([r,n])=>`<span class="chip">${escB(L[r]||r)} <span class="num" style="color:var(--ink3)">(${n})</span><button aria-label="להסיר: ${escB(L[r]||r)}" onclick="forget('${r}')">×</button></span>`).join('')}</div>`
        :`<div class="card-sub" style="margin:0">כשתדלג על משרה ותגיד למה, נלמד ונסנן בהתאם. ${FILTERED_OUT} משרות בכירות מדי כבר סוננו לפי התשובות שלך.</div>`}</div>
      </details>
      ${typeof lastMeeting==='function'&&lastMeeting()?`<button class="link" style="font-size:13px;color:var(--brand);margin:6px 0" onclick="openMeeting()">לדוח של הישיבה השבועית</button>`:''}
      <details class="sub-d"><summary>ערוצי טלגרם<span class="cd-s">${((p.ans||{}).telegram||[]).length||"ברירת מחדל"}</span></summary>
      <div class="card-sub">${escB(N('hunter'))} קורא ערוצים ציבוריים של משרות, בלי חשבון.${(p.ans||{}).telegram&&p.ans.telegram.length?'':(domainOf(ans())==='פיתוח תוכנה'?' כרגע: hitechjobsjunior (ברירת מחדל).':'')}</div>
      <div class="learned">${((p.ans||{}).telegram||[]).map(c=>`<span class="chip" dir="ltr">${escB(c)}<button aria-label="להסיר את ${escB(c)}" onclick="rmChannel('${escB(c).replace(/'/g,"\\'")}')">×</button></span>`).join('')}</div>
      <div class="todo-foot" style="padding:8px 0 0;border:0"><label for="tgCh" class="vh">ערוץ טלגרם להוספה</label><input id="tgCh" class="ltr" placeholder="t.me/channel" onkeydown="if(event.key==='Enter')addChannel()"><button class="btn btn-sm btn-ghost" onclick="addChannel()">הוסף</button></div>
      </details>
      </details>`}],
  targets:['חברות יעד',()=>{const p=prof(),a=ans(),{done,total}=qProgress(),learned=learnedChips();
  const L={'בכירה מדי':'פחות משרות בכירות','מיקום':'משרות קרובות יותר','טכנולוגיה':'טכנולוגיות שמתאימות לך','לא מעניין אותי':'פחות תפקידים מהסוג שדילגת'};
  return`
      <div class="card-sub">כך ${escB(N('hunter'))} בדק אותן בסריקה האחרונה:</div>
      ${(()=>{const rt=realTargets();return rt?targetsHtml(rt):`<div class="learned">${targetCompanies().map(c=>`<span class="chip" title="${escB(c.why.join(' · '))}">${escB(c.name)}<button aria-label="להסיר את ${escB(c.name)}" onclick="removeTarget('${escB(c.name).replace(/'/g,"\\'")}')">×</button></span>`).join('')}</div>`})()}
      <div class="todo-foot" style="padding:12px 0 0;border:0"><label for="tgIn" class="vh">חברה להוספה</label><input id="tgIn" placeholder="להוסיף חברה" onkeydown="if(event.key==='Enter')addTarget()"><button class="btn btn-sm btn-ghost" onclick="addTarget()">הוסף</button></div>
      ${(S.targets&&(S.targets.added.length||S.targets.removed.length))?`<button class="link" style="font-size:13px;color:var(--brand);margin-top:8px" onclick="S.targets={added:[],removed:[]};save();renderProfile()">להחזיר לבחירה של ${escB(N('strategist'))}</button>`:''}`}],
  docs:['קורות חיים ומסמכים',()=>{const p=prof(),a=ans(),{done,total}=qProgress(),learned=learnedChips();
  const L={'בכירה מדי':'פחות משרות בכירות','מיקום':'משרות קרובות יותר','טכנולוגיה':'טכנולוגיות שמתאימות לך','לא מעניין אותי':'פחות תפקידים מהסוג שדילגת'};
  return`
      <div class="row"><span class="ri">${ROW_IC.doc}</span><span class="rl"><b>${escB(p.cvName||(p.cv?'הודבקו כטקסט':'עוד לא הועלו'))}</b><span>${p.cv||p.cvName?'כל הסוכנים עובדים לפיהם':'בלעדיהם הסוכנים לא יכולים להתאים לך משרות'}</span></span>${p.cv||p.cvName?'<span class="pill-ok">פעיל</span>':'<span class="pill-warn">חסר</span>'}</div>
      <div class="duo"><label for="cvFile" class="btn btn-sm btn-ghost">${p.cvName?'להחליף קובץ':'להעלות קובץ'}</label><button class="btn btn-sm btn-ghost" onclick="editCvText()">לערוך כטקסט</button></div>
      ${CLOUDM&&domainOf(ans())!=='פיתוח תוכנה'?`<div class="field" style="margin-top:12px"><label for="pfIn">קישור לתיק עבודות או לפרויקטים</label><div style="display:flex;gap:8px"><input id="pfIn" class="ltr" type="url" placeholder="https://" value="${escB(kitOf(p).site||'')}" autocomplete="off"><button class="btn btn-sm btn-ghost" onclick="savePortfolio()">שמירה</button></div><div class="help">נכנס לטפסי הגשה ולמכתבים. ב${escB(domainOf(ans()))} תיק עבודות שווה יותר מ-GitHub.</div></div>`:''}
      ${CLOUDM&&domainOf(ans())==='פיתוח תוכנה'?`<div class="field" style="margin-top:12px"><label for="ghIn">שם המשתמש שלך ב-GitHub</label><div style="display:flex;gap:8px"><input id="ghIn" class="ltr" placeholder="username" value="${escB((p.ans||{}).github||'')}" autocomplete="off"><button class="btn btn-sm btn-ghost" onclick="saveGithub()">שמירה</button></div></div>`:''}
      ${(p.cv&&isHeb(p.cv))||(p.ans||{}).cv_en?`<div class="row"><span class="ri">${ROW_IC.doc}</span><span class="rl"><b>קורות חיים באנגלית</b><span>${(p.ans||{}).cv_en?'הועלו ✓ משמשים לטפסים, למכתבים ולמשרות באנגלית':'רוב המשרות והטפסים באנגלית. גרסה באנגלית תיכנס ל-PDF ולמכתבים'}</span></span><label for="cvEnFile" class="btn btn-sm btn-ghost">${(p.ans||{}).cv_en?'להחליף':'להעלות'}</label></div><input type="file" id="cvEnFile" class="vh" accept=".pdf,.docx,.txt,application/pdf" onchange="onCvEnFile(this)">`:''}
      ${CLOUDM?`<button class="row" style="margin-top:8px" onclick="openLetterPrefs()"><span class="ri">${ROW_IC.doc}</span><span class="rl"><b>מכתבים שכתבת בעבר</b><span>${(S.my_letters||[]).length?`${S.my_letters.length} מכתבים. שי לומד מהם את הסגנון שלך`:'לא חובה. שי ילמד מהם את הסגנון שלך'}</span></span><span class="chev" aria-hidden="true"></span></button>`:''}
      ${typeof cvSuggestHtml==='function'?cvSuggestHtml():''}
      `}],
  linkedin:['LinkedIn',()=>{const p=prof(),a=ans(),{done,total}=qProgress(),learned=learnedChips();
  const L={'בכירה מדי':'פחות משרות בכירות','מיקום':'משרות קרובות יותר','טכנולוגיה':'טכנולוגיות שמתאימות לך','לא מעניין אותי':'פחות תפקידים מהסוג שדילגת'};
  return`
      <div class="field"><label for="liUrl">הקישור לפרופיל שלך</label><div style="display:flex;gap:8px"><input id="liUrl" class="ltr" type="url" placeholder="https://www.linkedin.com/in/…" value="${escB((p.ans||{}).linkedin||'')}" autocomplete="off"><button class="btn btn-sm btn-ghost" onclick="saveLinkedin()">שמירה</button></div></div>
       <div class="card-sub" style="margin-top:6px">הקישור נכנס לטפסים ולמכתבים.</div>
       <details class="sub-d"${p.li_text?'':''}><summary>ניתוח הפרופיל (לא חובה)<span class="cd-s">${p.li_text?'הועלה ✓':''}</span></summary>
       <div class="card-sub">LinkedIn לא מאפשר לקרוא פרופיל מקישור. כדי ש${escB(N('linkedin'))} יציע שיפורים, מעלים עותק PDF של הפרופיל. <button class="link" style="color:var(--brand);font-weight:600" onclick="liHow()">איך?</button></div>
      <label for="liFile" class="btn btn-sm btn-ghost btn-block">${p.li_text?'עדכנתי את הפרופיל':'להעלות PDF של הפרופיל'}</label>
      <input type="file" id="liFile" class="vh" accept=".pdf,application/pdf" onchange="onLiFile(this)"></details>`}],
  team:['הצוות שלי',()=>{const p=prof(),a=ans(),{done,total}=qProgress(),learned=learnedChips();
  const L={'בכירה מדי':'פחות משרות בכירות','מיקום':'משרות קרובות יותר','טכנולוגיה':'טכנולוגיות שמתאימות לך','לא מעניין אותי':'פחות תפקידים מהסוג שדילגת'};
  return`
      <div class="card-sub">אפשר לתת לכל סוכן שם אחר. התפקיד נשאר אותו תפקיד.</div>
      ${CAREER.agents.map((g,i)=>`<div class="row tm-row"><span class="tm-face" aria-hidden="true"><canvas id="tm-${i}" width="96" height="96"></canvas></span>
        <span class="rl"><label for="tmn-${i}" class="vh">השם של ${escB(g.role)}</label><input class="tm-in" id="tmn-${i}" value="${escB(g.name)}" maxlength="14" autocomplete="off" onchange="renameAgent('${g.key}',this.value)" onkeydown="if(event.key==='Enter')this.blur()"><span>${escB(g.role)}</span></span>
        <button class="tm-info" aria-label="מה ${escB(g.name)} עושה" onclick="openAgSheet(${i})">?</button></div>`).join('')}
      ${Object.keys(S.team).length?`<button class="btn btn-sm btn-ghost btn-block" style="margin-top:8px" onclick="S.team={};save();applyTeam();renderProfile();syncChrome();toast('השמות חזרו לברירת המחדל')">לשמות המקוריים</button>`:''}`}]};
let profSec='';
function openProfSec(k){if(!PSEC[k])return;profSec=k;openSheet(`<h3 id="sheetTitle">${PSEC[k][0]}</h3><div id="profSecBody" class="psec">${PSEC[k][1]()}</div>`);if(k==='team')drawTeam()}
/* מה מוצג בשורה: הנתון האמיתי, ומה שחסר בענבר */
/* 9.12: כותרת בתוך הכרטיס, עם תגית: מנטה כשהכל מוכן, ענבר כשחסר. המספר מתמלא אחרי הבנייה (pvMark) */
const pvHead=t=>`<h3 class="pv-g">${t}<span class="pv-st"></span></h3>`;
function pvMark(){document.querySelectorAll('#profScroll .pv-list').forEach(l=>{const b=l.querySelector('.pv-st');if(!b)return;const w=l.querySelectorAll('.pv-warn').length;
  b.textContent=w?`${w} להשלמה`:'הכל מוכן';b.classList.toggle('warn',!!w)})}
function profRows(){const p=prof(),a=ans(),{done,total}=qProgress(),d=kitData(),km=['phone','email','city','edu','auth'].filter(k=>!d[k]).length,list=x=>[].concat(x||[]).filter(v=>v&&v!==OTHER);
  const roles=list(a.roles),rl=roles.length>3?roles.slice(0,3).join(', ')+` ועוד ${roles.length-3}`:roles.join(', '),tc=targetCompanies().length,
    conf=(()=>{const rt=typeof realTargets==='function'&&realTargets();return rt?(rt.filter?rt.filter(b=>b.status==='confirm').length:0):0})(),
    soft=domainOf(a)==='פיתוח תוכנה',cvNo=!(p.cv||p.cvName),cvEnNo=p.cv&&isHeb(p.cv)&&!(p.ans||{}).cv_en,pfNo=!soft&&!kitOf(p).site,redo=p.cv&&cvMixed(p.cv);
  const R=(k,ic,t,v,warn,go)=>`<button class="pv-row" onclick="${go||`openProfSec('${k}')`}"><span class="pv-ic" aria-hidden="true">${PV_IC[ic]}</span><span class="pv-tx"><b>${t}</b><span${warn?' class="pv-warn"':''} dir="auto">${escB(v)}</span></span><span class="chev" aria-hidden="true"></span></button>`;
  return`<div class="pv-list">${pvHead('החיפוש')}
    ${R('seek','target','תפקידים, מקום ושכר',roles.length?rl+(a.locs&&a.locs.length?`. ${list(a.locs).slice(0,2).join(', ')}`:''):'השאלון עוד לא הושלם',!roles.length||done<total&&done<total*.6)}
    ${R('targets','build','חברות יעד',tc?`${tc} חברות${conf?`, ${conf} מחכות לאישור שלך`:''}`:'הצוות יבחר לפי קורות החיים',conf>0)}</div>
  <div class="pv-list">${pvHead('המסמכים שלי')}
    ${R('docs','doc','קורות חיים',cvNo?'עוד לא הועלו':redo?'כדאי להעלות שוב: הקובץ נקרא בסדר לא נכון':cvEnNo?'חסרה גרסה באנגלית':pfNo?'חסר קישור לתיק עבודות':(p.ans||{}).cv_en?'עברית ואנגלית':(p.cvName||'הודבקו כטקסט'),cvNo||redo||cvEnNo||pfNo)}
    ${R('','form','פרטים לטפסים',km?`חסרים ${km} פרטים`:'הטפסים מתמלאים מהם',km>0,'openKitEdit()')}
    ${CLOUDM?R('linkedin','li','LinkedIn',(p.ans||{}).linkedin?(p.li_text?'קישור ופרופיל לניתוח':'הקישור נשמר'):'אין קישור',!(p.ans||{}).linkedin):''}
    ${CLOUDM?R('','me','המצב הנוכחי שלי',(p.ans||{}).now?String(p.ans.now).slice(0,60):'משפט אחד שנכנס למכתבים',!(p.ans||{}).now,'openLetterPrefs()'):''}</div>
  <div class="pv-list"><h3 class="pv-g">הצוות שלי</h3><button class="pv-row" onclick="openProfSec('team')"><span class="pv-faces" aria-hidden="true">${CAREER.agents.map((_,i)=>`<canvas id="pvf-${i}" width="96" height="96"></canvas>`).join('')}</span><span class="pv-tx"><b>${CAREER.agents.length} סוכנים</b><span>שמות, תפקידים ומתי כל אחד עובד</span></span><span class="chev" aria-hidden="true"></span></button></div>`}
const PV_IC={target:ROW_IC.target,doc:ROW_IC.doc,
  build:'<svg viewBox="0 0 24 24"><path d="M4 20V6l7-2v16M11 9h9v11M7 9h1M7 13h1M15 13h1M15 16h1M2.5 20h19"/></svg>',
  form:'<svg viewBox="0 0 24 24"><rect x="4" y="3.5" width="16" height="17" rx="2"/><path d="M8 8.5h8M8 12.5h8M8 16.5h4"/></svg>',
  li:'<svg viewBox="0 0 24 24"><rect x="3.5" y="3.5" width="17" height="17" rx="3"/><path d="M8 10.5v6M8 7.5v.01M12 16.5v-3.5a2.5 2.5 0 015 0v3.5M12 10.5v6"/></svg>',
  me:'<svg viewBox="0 0 24 24"><circle cx="12" cy="8.5" r="3.5"/><path d="M5 20c.8-3.6 3.6-5.5 7-5.5s6.2 1.9 7 5.5"/></svg>'};
function renderProfile(){
  const p=prof();
  $('profScroll').innerHTML=`<div class="pv">
    <div class="pv-top"><div style="min-width:0"><h2 class="pv-name">${escB(p.name||'השם שלך')}</h2><p dir="auto">${escB(goalTxt())}</p></div><button class="pv-ed" aria-label="עריכת שם" onclick="editMe()"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M4 20l4.5-1 10-10-3.5-3.5-10 10z"/></svg></button></div>
    ${knowHtml()}
    ${profRows()}</div>`;
  pvMark();
  CAREER.agents.forEach((g,i)=>face($('pvf-'+i),i,'idle'));
  if(profSec&&$('profSecBody')&&$('sheet').classList.contains('open')){$('profSecBody').innerHTML=PSEC[profSec][1]();if(profSec==='team')drawTeam()}
}
function renameAgent(key,v){v=v.trim();const i=CAREER.agents.findIndex(a=>a.key===key);
  if(!v||v===TEAM_DEFAULT[i].name){delete S.team[key]}else S.team[key]=v;save();applyTeam();syncChrome();renderProfile();toast(`נשמר: ${N(key)}, ${AG(key).role}`)}
/* כמה הסוכנים מכירים אותך: כל מקור שהסוכנים משתמשים בו, לפי משקל. מקור שלא קיים בגרסה (בלי ענן) לא נספר */
function knowParts(){const p=prof(),a=ans(),{done,total}=qProgress(),d=kitData(),kf=['phone','email','city','edu','auth'],kv=kf.filter(k=>d[k]).length,
  docs="openProfSec('docs')",P=[['השאלון',40,total?done/total:1,"openQuestions()"],['קורות חיים',25,(p.cv||'').trim().length>=CV_MIN?1:0,docs],
   ['קורות חיים באנגלית',10,p.cv&&!isHeb(p.cv)||(p.ans||{}).cv_en?1:0,docs],['פרטים לטפסי הגשה',10,kv/kf.length,"openKitEdit()"]];
  if(domainOf(ans())!=='פיתוח תוכנה')P.push(['תיק עבודות',10,kitOf(p).site?1:0,docs]);   // בעיצוב ובתחומים אחרים: שווה יותר מ-GitHub
  if(CLOUDM)P.push(['מצבי הנוכחי',5,(a.now||'').trim()?1:0,"openLetterPrefs()"],['LinkedIn',5,a.linkedin||p.li_text?1:0,"openProfSec('linkedin')"],['מכתבים שכתבת',5,(S.my_letters||[]).length?1:0,"openLetterPrefs()"]);
  return P}
function knowPct(P){const w=P.reduce((s,x)=>s+x[1],0);return Math.round(100*P.reduce((s,x)=>s+x[1]*x[2],0)/w)}
/* הפס מחולק לפי המשקל האמיתי של כל מקור. מה שמולא צבוע; לחיצה על "הכי שווה עכשיו" פותחת אותו */
function knowHtml(){const P=knowParts(),pct=knowPct(P),w=P.reduce((s,x)=>s+x[1],0),nx=P.filter(x=>x[2]<1).sort((x,y)=>y[1]*(1-y[2])-x[1]*(1-x[2]))[0];
  const hint={'השאלון':'התשובות שלך קובעות מה מחפשים ואיך מדרגים','קורות חיים':'בלעדיהם אי אפשר להתאים משרות','קורות חיים באנגלית':'רוב המשרות והטפסים באנגלית',
    'פרטים לטפסי הגשה':'הטפסים מתמלאים מהם מהר יותר','תיק עבודות':'נכנס למכתבים ולהתאמות','מצבי הנוכחי':'משפט אחד שנכנס למכתבים','LinkedIn':'הקישור נכנס לטפסים ולמכתבים','מכתבים שכתבת':'כדי ללמוד את הסגנון שלך'};
  return`<section class="pv-know" aria-label="כמה הסוכנים מכירים אותך: ${pct}%"><div class="pv-kh"><b>כמה הסוכנים מכירים אותך</b><span class="num" dir="ltr">${pct}%</span></div>
    <div class="pv-bar" aria-hidden="true">${P.map(x=>`<i style="flex:${x[1]}"><u style="width:${Math.round(x[2]*100)}%"></u></i>`).join('')}</div>
    <div class="pv-leg" aria-hidden="true"><span style="flex:${P[0][1]}">שאלון</span><span style="flex:${P[1][1]}">קורות חיים</span><span style="flex:${w-P[0][1]-P[1][1]}">השאר</span></div>
    ${nx?`<button class="pv-next" onclick="${nx[3]}"><span>להשלים: ${nx[0]}<small>${hint[nx[0]]||''}</small></span><em class="num" dir="ltr">+${Math.max(1,Math.round(100*nx[1]*(1-nx[2])/w))}%</em></button>`
      :'<p class="pv-done">יש לסוכנים את כל מה שהם צריכים</p>'}</section>`}
function knowOpen(id){const c=document.querySelector(`[data-fold="${id}"]`);if(!c)return;const d=c.querySelector('details');if(d)d.open=true;c.scrollIntoView({behavior:'smooth',block:'start'})}
function editMe(){const p=prof();openSheet(`<h3 id="sheetTitle">השם שלך</h3><div class="sheet-sub">כך נפנה אליך באפליקציה ובמכתבים</div>
  <div class="field" style="margin-top:14px"><label for="meFirst">איך לקרוא לך</label><input id="meFirst" value="${escB(p.first)}" maxlength="20"></div>
  <div class="field"><label for="meFull">שם מלא, כמו במכתבים</label><input id="meFull" value="${escB(p.name)}" maxlength="40"></div>
  <button class="btn btn-primary btn-block" onclick="saveMe()">שמירה</button>`)}
function saveMe(){const f=$('meFirst').value.trim(),n=$('meFull').value.trim();if(!f){$('meFirst').focus();toast('צריך שם');return}prof().first=f;if(n)prof().name=n;save();closeSheet();syncChrome();renderProfile();toast('נשמר')}
function drawTeam(){CAREER.agents.forEach((g,i)=>face($('tm-'+i),i))}
function forget(r){Object.keys(S.skipReasons).forEach(k=>{if(S.skipReasons[k]===r)delete S.skipReasons[k]});save();renderProfile();toast('הוסר')}
function editStory(id){
  const st=id?S.stories.find(x=>x.id===id):{id:'',t:'',b:'מצב: \nמשימה: \nפעולה: \nתוצאה: '};
  openSheet(`<h3 id="sheetTitle">${id?'עריכת סיפור':'סיפור חדש'}</h3><div class="sheet-sub">מצב, משימה, פעולה ותוצאה. עדיף עם מספר אחד לפחות.</div>
    <div class="field" style="margin-top:14px"><label for="stT">כותרת</label><input id="stT" value="${escB(st.t)}" placeholder="למשל: Lifeboard, מגבלת API"></div>
    <div class="field"><label for="stB">הסיפור</label><textarea id="stB" rows="8">${esc(st.b)}</textarea></div>
    <div class="duo">${id?`<button class="btn btn-ghost" onclick="S.stories=S.stories.filter(x=>x.id!=='${id}');save();closeSheet();curPg==='prep'?renderPrep():renderProfile();toast('הסיפור נמחק')">מחיקה</button>`:''}<button class="btn btn-primary" style="flex:2" onclick="saveStory('${id}')">שמירה</button></div>`);
}
function saveStory(id){const t=$('stT').value.trim(),b=$('stB').value;if(!t){$('stT').focus();toast('צריך כותרת לסיפור');return}
  if(id){Object.assign(S.stories.find(x=>x.id===id),{t,b})}else S.stories.push({id:'s'+Date.now(),t,b});save();closeSheet();curPg==='prep'?renderPrep():renderProfile();toast('הסיפור נשמר')}
function editCvText(){openSheet(`<h3 id="sheetTitle">קורות חיים כטקסט</h3><div class="sheet-sub">הסוכנים עובדים לפי הטקסט הזה</div><div class="field" style="margin-top:14px"><label for="cvEdit" class="vh">קורות חיים</label><textarea id="cvEdit" rows="12">${esc(prof().cv)}</textarea></div><button class="btn btn-primary btn-block" onclick="prof().cv=$('cvEdit').value;save();closeSheet();renderProfile();toast('קורות החיים נשמרו')">שמירה</button>`)}
function onCvEnFile(inp){const f=inp.files[0];if(!f)return;toast('קורא את הקובץ…');
  readCv(f).then(cvFix).then(x=>{if(x&&x.trim().length>=CV_MIN){if(isHeb(x)){toast('הקובץ הזה בעברית. צריך את הגרסה באנגלית');return}
    const p=prof();p.ans=p.ans||{};p.ans.cv_en=x.slice(0,15000);save();track('cv_en');renderProfile();toast('נשמר. ההתאמות למשרות באנגלית ייכתבו מחדש מהגרסה הזו')}
    else toast('לא הצלחתי לקרוא את הקובץ. אפשר PDF או docx')})}
function onCvFile(inp){
  const f=inp.files[0];if(!f)return;
  const tw=document.createElement('div');tw.className='cv-wait';inp.insertAdjacentElement('afterend',tw);const stop=stages(tw,['קורא את הקובץ…','מחלץ את הטקסט מקורות החיים…'],2500);
  readCv(f).then(cvFix).then(t=>{stop();tw.remove();
    if(t&&t.trim().length>=CV_MIN){prof().cv=t.slice(0,20000);prof().cvName=f.name;S.cv_err='';track('cv_ok')}
    else{S.cv_err=/\.doc$/i.test(f.name)?'קובץ Word ישן (.doc) לא נקרא כאן. שמור אותו כ-PDF או כ-.docx והעלה שוב, או הדבק את הטקסט למטה.'
      :/\.(jpe?g|png|heic|webp)$/i.test(f.name)?'זו תמונה, ואי אפשר לקרוא ממנה טקסט. העלה PDF או Word, או הדבק את הטקסט למטה.'
      :'לא הצלחתי לקרוא טקסט מהקובץ (אולי זה PDF סרוק). שמור מ-Word כ-PDF, או הדבק את הטקסט למטה.';track('cv_fail',{ext:(f.name.split('.').pop()||'').slice(0,5)})}
    save();afterCv()});
  inp.value='';
}
/* קריאת PDF לפי מיקום (XY-cut): מוצאים רווח אנכי שעובר לכל גובה האזור = עמודות, וקוראים כל עמודה מלמעלה למטה.
   כותרת מעל עמודות נחתכת קודם. עמודה צרה (תאריכים מיושרים לצד) לא נחשבת עמודה, כדי שלא ינותקו מהשורה. */
const CV_HEB=/[֐-׿]/g;
function cvLines(items,force){
  const it=items.filter(o=>o.s&&o.s.trim()).map(o=>({s:o.s,x0:o.x,x1:o.x+Math.max(o.w,1),y:o.y,h:Math.max(o.h||10,4)}));
  if(!it.length)return'';
  const heb=s=>(s.match(CV_HEB)||[]).length,rtl=heb(it.map(o=>o.s).join(''))>it.map(o=>o.s).join('').replace(/\s/g,'').length*.3;
  const W=Math.max(...it.map(o=>o.x1))-Math.min(...it.map(o=>o.x0));
  const nl=a=>new Set(a.map(o=>Math.round(o.y/3))).size;  // כמה שורות (עמודה אמיתית: 3 לפחות בכל צד, כדי ששורת תפקיד + תאריכים לא תתפצל)
  /* עמודות אמיתיות ולא טבלה של שורות (תפקיד ← תאריכים): 3 שורות לפחות בכל צד, והצד הקטן לא מקביל שורה-שורה לצד השני,
     אלא אם בשני הצדדים יש כותרות של חלקים (Skills מול Experience) */
  const ys=a=>[...new Set(a.map(o=>Math.round(o.y)))];
  const hd=x=>x.some(o=>/^\s*(experience|education|skills|projects|summary|languages|ניסיון|השכלה|כישורים|פרויקטים|שפות)(?![A-Za-z])/i.test(o.s));
  const col=(a,b)=>{if(nl(a)<2||nl(b)<2)return false;if(force||hd(a)&&hd(b))return true;if(nl(a)<3||nl(b)<3)return false;
    const ya=ys(a),yb=ys(b),[sm,bg]=ya.length<=yb.length?[ya,yb]:[yb,ya];return sm.filter(y=>bg.some(z=>Math.abs(z-y)<=2)).length/sm.length<.8};
  const vcut=R=>{  // רווח אנכי לכל גובה האזור, ששני צדדיו רחבים מספיק
    const s=[...R].sort((a,b)=>a.x0-b.x0),lo=s[0].x0,hi=Math.max(...s.map(o=>o.x1));let end=s[0].x1,best=null;
    for(const o of s){if(o.x0-end>=8){const L=end-lo,Rw=hi-o.x0;if(L>=W*.15&&Rw>=W*.15&&col(s.filter(q=>q.x1<=end+.1),s.filter(q=>q.x0>=o.x0-.1))&&(!best||o.x0-end>best.g))best={at:(end+o.x0)/2,g:o.x0-end}}end=Math.max(end,o.x1)}
    return best&&best.at};
  const hgaps=R=>{  // רווחים אופקיים לכל רוחב האזור, מלמעלה למטה (y גדל למעלה ב-PDF)
    const s=[...R].sort((a,b)=>b.y-a.y),out=[];let bot=s[0].y-s[0].h*.2;
    for(const o of s){const top=o.y+o.h*.8;if(bot-top>=1)out.push({at:(bot+top)/2,g:bot-top});bot=Math.min(bot,o.y-o.h*.2)}return out};
  const lines=R=>{const s=[...R].sort((a,b)=>b.y-a.y),L=[];
    for(const o of s){const l=L[L.length-1];if(l&&Math.abs(l.y-o.y)<=Math.min(l.h,o.h)*.5)l.a.push(o);else L.push({y:o.y,h:o.h,a:[o]})}
    return L.map(l=>{const a=l.a.sort((p,q)=>p.x0-q.x0),r=heb(a.map(o=>o.s).join(''))>0&&rtl;if(r)a.reverse();
      let t='',prev=null;for(const o of a){if(prev&&(r?prev.x0-o.x1:o.x0-prev.x1)>1&&!t.endsWith(' ')&&!o.s.startsWith(' '))t+=' ';t+=o.s;prev=o}return t.trim()})};
  const cut=(R,d)=>{if(d>12||R.length<2)return lines(R);
    const v=vcut(R);if(v!=null){const a=R.filter(o=>(o.x0+o.x1)/2<v),b=R.filter(o=>(o.x0+o.x1)/2>=v);return[...cut(rtl?b:a,d+1),'',...cut(rtl?a:b,d+1)]}
    const G=hgaps(R);
    for(const g of G){const top=R.filter(o=>o.y>g.at),bot=R.filter(o=>o.y<g.at);  // כותרת מעל עמודות
      if(vcut(bot)!=null||vcut(top)!=null)return[...cut(top,d+1),...cut(bot,d+1)]}
    return lines(R)};
  return cut(it,0).join('\n').replace(/\n{3,}/g,'\n\n').trim()}
/* סימן לערבוב: שתי כותרות של חלקים באותה שורה */
const CV_HEADS=/\b(experience|education|skills|projects|summary|languages|military service|certifications)\b|ניסיון|השכלה|כישורים|פרויקטים|שירות צבאי|שפות/gi;
/* 13.12: "Education & Certifications" = כותרת אחת (רק כותרות ומילות חיבור, ולפחות חיבור אחד). כמו _joint_head בפייתון */
function cvJointHead(l){const r=l.replace(CV_HEADS,'');return/&|\band\b|\/|,|\+|ו/i.test(r)&&!r.replace(/[\s&\/,+:|\-–]|\band\b|ו/gi,'')}
function cvMixed(t){return String(t||'').split('\n').filter(l=>l.length<160&&new Set((l.match(CV_HEADS)||[]).map(x=>x.toLowerCase())).size>=2&&!cvJointHead(l)).length>0}
/* קריאת קורות חיים בדפדפן: PDF (pdf.js), Word (mammoth), טקסט. הקובץ לא נשלח לשום מקום */
function loadScript(src){return new Promise((ok,no)=>{if(document.querySelector(`script[src="${src}"]`))return ok();const e=document.createElement('script');e.src=src;e.onload=ok;e.onerror=no;document.head.appendChild(e)})}
async function readCv(f){try{
  if(/\.(txt|md)$/i.test(f.name))return await f.text();
  if(/\.pdf$/i.test(f.name)||f.type==='application/pdf'){
    const base='https://cdnjs.cloudflare.com/ajax/libs/pdf.js/3.11.174/';await loadScript(base+'pdf.min.js');
    pdfjsLib.GlobalWorkerOptions.workerSrc=base+'pdf.worker.min.js';
    const doc=await pdfjsLib.getDocument({data:await f.arrayBuffer()}).promise;let out='';
    for(let i=1;i<=doc.numPages;i++){const c=await (await doc.getPage(i)).getTextContent();
      const it=c.items.map(o=>({s:o.str,x:o.transform[4],y:o.transform[5],w:o.width,h:o.height||Math.abs(o.transform[3])}));
      let t=cvLines(it);if(cvMixed(t)){const t2=cvLines(it,true);if(!cvMixed(t2))t=t2}out+=t+'\n\n'}
    return out.replace(/[ \t]+\n/g,'\n').replace(/\n{3,}/g,'\n\n')}
  if(/\.docx$/i.test(f.name)){await loadScript('https://cdnjs.cloudflare.com/ajax/libs/mammoth/1.6.0/mammoth.browser.min.js');
    return (await mammoth.extractRawText({arrayBuffer:await f.arrayBuffer()})).value}
}catch(e){console.warn(e)}return''}
/* כשהקריאה עדיין מעורבבת: ה-AI מחזיר רק סדר של מספרי שורות. הטקסט נבנה מהשורות שלנו, ולכן אי אפשר להוסיף או לשנות מילה.
   סדר לא תקין (שורה חסרה או כפולה) = נשארים עם הקריאה שלנו. הקובץ עצמו לא יוצא מהדפדפן */
function cvApplyOrder(lines,order){if(!Array.isArray(order)||order.length!==lines.length)return null;const seen=new Set();
  for(const i of order){if(!Number.isInteger(i)||i<0||i>=lines.length||seen.has(i))return null;seen.add(i)}return order.map(i=>lines[i]).join('\n')}
async function cvFix(t){if(!t||!cvMixed(t)||typeof SB==='undefined')return t;
  try{const lines=t.split('\n').filter(l=>l.trim());if(lines.length>220)return t;const {data:{session}}=await SB.auth.getSession();if(!session)return t;
    const r=await fetch('/api/cvorder',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({lines,token:session.access_token})});
    const fixed=r.ok?cvApplyOrder(lines,(await r.json()).order):null;return fixed&&!cvMixed(fixed)?fixed:t}catch(e){return t}}
function openLetterPrefs(){const p=prof();
  openSheet(`<h3 id="sheetTitle">למכתבים של ${escB(N('assistant'))}</h3><div class="sheet-sub">${escB(N('assistant'))} כותב כל מכתב לפי המצב שלך היום, ובסגנון של מכתבים שכתבת. משתמשים רק בעובדות שלך.</div>
    <div class="field" style="margin-top:12px"><label for="lpNow">המצב שלי היום</label><textarea id="lpNow" class="textbox" rows="3" placeholder="למשל: מחכה לציון אחרון בתואר, ממוצע 85. זמין להתחיל מיד.">${esc((p.ans||{}).now||'')}</textarea>
      <div class="help">גובר על מה שכתוב בקורות החיים, כי הוא מתעדכן.</div></div>
    <div class="field"><label for="lpLet">מכתבים שכתבת ואהבת (עד 3)</label><textarea id="lpLet" class="textbox ltr" rows="9" dir="auto" placeholder="מדביקים מכתב. בין מכתב למכתב: שורה עם ---">${esc((S.my_letters||[]).join('\n---\n'))}</textarea>
      <div class="help">${escB(N('assistant'))} ילמד מהם את הסגנון שלך, וישתמש בפסקאות מהם כשהן נכונות למשרה.</div></div>
    <button class="btn btn-primary btn-block" onclick="saveLetterPrefs()">שמירה</button>`)}
function saveLetterPrefs(){track('my_letters');const p=prof();p.ans=p.ans||{};p.ans.now=$('lpNow').value.trim();
  S.my_letters=$('lpLet').value.split(/\n\s*-{3,}\s*\n/).map(x=>x.trim()).filter(x=>x.length>80).slice(0,3);save();closeSheet();renderProfile();
  toast(`נשמר. המכתבים הבאים של ${N('assistant')} ייכתבו לפי זה`)}
function chName(v){const m=String(v||'').trim().match(/(?:t\.me\/(?:s\/)?|@)?([A-Za-z][A-Za-z0-9_]{3,31})\/?$/);return m?m[1]:''}
function addChannel(){const c=chName($('tgCh').value);if(!c){toast('צריך קישור לערוץ ציבורי, למשל t.me/hitechjobsjunior');return}
  const p=prof();p.ans=p.ans||{};p.ans.telegram=p.ans.telegram||[];if(!p.ans.telegram.includes(c))p.ans.telegram.push(c);save();renderProfile();toast(`${N('hunter')} יקרא את ${c} מהסריקה הבאה`)}
function rmChannel(c){const p=prof();p.ans.telegram=(p.ans.telegram||[]).filter(x=>x!==c);save();renderProfile()}
function savePortfolio(){const v=($('pfIn').value||'').trim(),p=prof();p.ans=p.ans||{};p.ans.kit=Object.assign({},p.ans.kit,{site:v});save();toast('נשמר')}
function liHow(){openSheet(`<h3 id="sheetTitle">איך ${escB(N('linkedin'))} קורא את הפרופיל</h3>
  <div class="sheet-sub">findjob לא נכנס לחשבון ה-LinkedIn שלך. ${escB(N('linkedin'))} קורא עותק שאתה שומר:</div>
  <ol class="how-ol"><li>בפרופיל שלך ב-LinkedIn לוחצים More (או "עוד")</li><li>בוחרים Save to PDF</li><li>כאן לוחצים ${prof().li_text?'"עדכנתי את הפרופיל"':'"להעלות את הפרופיל"'} ובוחרים את הקובץ</li></ol>
  <p class="card-sub">כל פעם שאתה משנה משהו בפרופיל, מעלים עותק חדש, ו${escB(N('linkedin'))} בודק שוב.</p>`)}
function onLiFile(inp){const f=inp.files[0];if(!f)return;readCv(f).then(cvFix).then(t=>{if(t&&t.trim().length>80){prof().li_text=t.slice(0,15000);save();renderProfile();toast(`${N('linkedin')} יעבור על הפרופיל בשעתיים הקרובות`)}else toast('לא הצלחתי לקרוא את הקובץ. ודא שזה ה-PDF ש-LinkedIn מייצר',{ms:4200})});inp.value=''}
function afterCv(){if($('onb').classList.contains('open'))renderOnb();else{renderProfile();toast(S.cv_err||'קורות החיים עודכנו',{ms:S.cv_err?6000:2400})}}
const CV_MIN=80;   // פחות מזה זה לא קורות חיים שאפשר לעבוד איתם

/* ═════════ הגדרות ═════════ */
function renderSettings(){
  const p=prof();
  $('setScroll').innerHTML=`
    <section class="card glass" aria-labelledby="aiH"><h2 class="card-h" id="aiH">הסוכנים</h2>
      ${CLOUDM?`${typeof akStatus==='function'?akStatus():''}<div class="card-sub" style="margin:12px 0 0">${N('hunter')} מחפש פעמיים ביום ובודק כל בוקר שהמשרות ששמרת עדיין פתוחות. ${N('assistant')}, ${N('researcher')} ו${N('coach')} מכינים מכתב, סקירה והכנה לכל משרה ששמרת, אחרי כל סריקה ועוד כמה פעמים ביום.</div>`:p.key?`<div class="ok-line">הסוכנים מחוברים ועובדים</div>`:`<div class="warn-line">הסוכנים עוד לא מחוברים</div><div class="card-sub" style="margin:6px 0 0">עד החיבור מוצגות דוגמאות.</div>`}
      ${CLOUDM?'':`<button class="btn btn-sm ${p.key?'btn-ghost':'btn-primary'} btn-block" style="margin-top:12px" onclick="openOnb(3)">${p.key?'להחליף מפתח':'לחבר עכשיו'}</button>`}</section>

    <section class="card glass" aria-labelledby="ntH"><h2 class="card-h" id="ntH">התראות</h2>
      <div class="row"><span class="ri">${ROW_IC.bell}</span><span class="rl"><b id="nb">משרות חדשות בטלפון</b><span>${CLOUDM?(S.push?'מופעל. הודעה אחת כש'+escB(N('hunter'))+' מוצא משרות חדשות':'הודעה אחת כש'+escB(N('hunter'))+' מוצא משרות חדשות. בלי מייל'):'זמין בגרסה המחוברת'}</span></span>${CLOUDM?`<button class="switch${S.push?' on':''}" role="switch" aria-checked="${!!S.push}" aria-labelledby="nb" onclick="pushToggle()"></button>`:''}</div>
      <div class="card-sub" style="margin-top:6px">בתוך האפליקציה: מספר על התפריט ובכותרת הלשונית כשיש משרות חדשות.</div></section>

    <section class="card glass" aria-labelledby="gnH"><h2 class="card-h" id="gnH">כללי</h2>
      ${(()=>{let t='light';try{t=localStorage.getItem('fj_theme')||'light'}catch(e){}return `<div class="row" style="flex-wrap:wrap"><span class="rl"><b>מראה</b><span>כהה נוח בערב. "לפי המכשיר" מתחלף לבד</span></span>
        <div class="tabs mini" role="radiogroup" aria-label="מראה" style="width:100%;margin:8px 0 0">${[['light','בהיר'],['dark','כהה'],['auto','לפי המכשיר']].map(([k,l])=>`<button role="radio" aria-checked="${t===k}" onclick="setTheme('${k}')">${l}</button>`).join('')}</div></div>`})()}
      <div class="row"><span class="ri">${ROW_IC.globe}</span><span class="rl"><b>שפה</b><span>עברית</span></span></div>
      <button class="row" onclick="openOnb(0)"><span class="ri">${ROW_IC.replay}</span><span class="rl"><b>להתחיל את ההיכרות מחדש</b><span>קורות חיים, שאלון וחיבור</span></span><span class="chev" aria-hidden="true"></span></button>
      <a class="row ext" href="/privacy.html" target="_blank" rel="noopener"><span class="ri">${ROW_IC.globe}</span><span class="rl"><b>פרטיות</b><span>מה נשמר, למה, ואיך מוחקים</span></span><span class="chev" aria-hidden="true"></span></a>
      <button class="row" onclick="tourStart()"><span class="ri">${ROW_IC.replay}</span><span class="rl"><b>סיור באפליקציה</b><span>דקה אחת, מה יש איפה</span></span><span class="chev" aria-hidden="true"></span></button>
      ${CLOUDM&&ME?'':`      <button class="row" onclick="confirmWipe()"><span class="ri">${ROW_IC.trash}</span><span class="rl"><b class="danger">${CLOUDM?'למחוק את החשבון והנתונים שלי':'למחוק את כל הנתונים שלי'}</b><span>קורות חיים, משרות, מכתבים ומפתח</span></span></button>`}</section>
    ${CLOUDM&&ME?`<section class="card glass" aria-labelledby="accH"><h2 class="card-h" id="accH">החשבון</h2><div class="card-sub" dir="ltr" style="text-align:right">${escB(ME.email||'')}</div><button class="btn btn-sm btn-ghost btn-block" style="margin-top:12px" onclick="cloudLogout()">יציאה</button>
            <button class="row" onclick="confirmWipe()"><span class="ri">${ROW_IC.trash}</span><span class="rl"><b class="danger">${CLOUDM?'למחוק את החשבון והנתונים שלי':'למחוק את כל הנתונים שלי'}</b><span>קורות חיים, משרות, מכתבים ומפתח</span></span></button></section>`:''}
    <p style="text-align:center;font-size:12px;color:var(--ink3)">findjob · גרסה 0.2</p>`;
}
function confirmWipe(){openSheet(`<h3 id="sheetTitle">${CLOUDM?'למחוק את החשבון והנתונים?':'למחוק את כל הנתונים?'}</h3><div class="sheet-sub">${CLOUDM?'החשבון, קורות החיים, המשרות, המכתבים וההיסטוריה יימחקו לצמיתות, מהענן ומהמכשיר.':'קורות החיים, המשרות, המכתבים והמפתח יימחקו מהמכשיר.'} אי אפשר לשחזר.</div><div class="duo" style="margin-top:20px"><button class="btn btn-ghost" onclick="closeSheet()">ביטול</button><button class="btn" style="background:var(--rose);color:#fff" onclick="${CLOUDM?'deleteAccount()':'LS.clear();location.reload()'}">למחוק הכל</button></div>`)}

/* ═════════ chat with the assistant ═════════ */
let chatOpen=false;
const SUGS=['מה כדאי לעשות היום?','איזו משרה הכי מתאימה לי?','בוא נתרגל ראיון'];
function toggleChat(force){
  chatOpen=force===true?true:!chatOpen;$('chatPop').classList.toggle('open',chatOpen);
  $('chatName').textContent=N('assistant');
  if(chatOpen){if(CLOUDM)renderChatHistory();if(!$('chatMsgs').children.length)addMsg('bot',`היי ${prof().first}, אני ${N('assistant')}. אני רואה את המשרות, ההגשות וההכנות שלך, ויכול גם לעדכן דברים באפליקציה, באישור שלך. במה לעזור?`);
    if(CLOUDM)chatSugs();else $('chatSugs').innerHTML=SUGS.map(s=>`<button onclick="chatAsk('${s}')">${s}</button>`).join('');face($('chatFace'),5);setTimeout(()=>$('chatInput').focus(),260)}
}
function addMsg(who,text){const d=document.createElement('div');d.className='msg '+who;d.textContent=text;$('chatMsgs').appendChild(d);$('chatMsgs').scrollTop=1e6}
function chatAsk(t){$('chatInput').value=t;sendChat()}
function sendChat(){
  const v=$('chatInput').value.trim();if(!v)return;addMsg('me',v);$('chatInput').value='';
  if(CLOUDM){cloudChat(v);return}
  const q=queue();let r;
  if(/היום|לעשות|כדאי/.test(v)){const n=nextSteps();r=n.length?'הכי חשוב עכשיו:\n'+n.slice(0,3).map((x,i)=>`${i+1}. ${x.b}`).join('\n'):'אין משהו דחוף. זה זמן טוב לעבור על בנק הסיפורים בפרופיל.'}
  else if(/מתאימ|משרה/.test(v)) r=q.length?`הכי חזקה כרגע: ${JOBS[q[0]].title} ב-${JOBS[q[0]].co}, התאמה ${JOBS[q[0]].fit} מתוך 5. ${JOBS[q[0]].reasons[0]}.`:'עברת על כל המשרות של היום. בהגשות יש משרות ששמרת ומחכות להגשה.';
  else if(/ראיון|תרגל|סינון/.test(v)) r='נתחיל. איך היית מתכנן מערכת התראות לבורד עם מיליון משתמשים? כתוב את הרכיבים הראשונים, ואני אגיב.';
  else r='רשמתי. ברגע שהסוכנים יהיו מחוברים, אענה מהנתונים האמיתיים שלך.';
  setTimeout(()=>addMsg('bot',r),550);
}

/* ═════════ init ═════════ */
function init(){
  syncChrome();
  goPage('main');
  setTimeout(()=>{$('splash').classList.add('hide');if(!S.onboarded)openOnb(0)},1100);
}

function saveLinkedin(){const v=($('liUrl').value||'').trim();const p=prof();p.ans=p.ans||{};
  if(v&&!/^https?:\/\/([a-z]+\.)?linkedin\.com\/in\//i.test(v)){toast('זה לא נראה כמו קישור לפרופיל LinkedIn');return}
  p.ans.linkedin=v;save();toast(v?'הקישור נשמר':'הקישור נמחק')}

/* ═════════ מה דורון למד ממך: מהמשרות ששמרת, מהדילוגים ומסיבות הדילוג (agent_core/taste.py) ═════════
   מוצג בשקיפות, וכל פריט אפשר לבטל (state.taste_off). משפיע רק על אילו משרות מגיעות לדירוג, לא על הציון. */
function tasteNow(){const r=(typeof RUNS!=='undefined'&&RUNS||[]).find(x=>x.agent==='hunter'&&x.plan&&x.plan.taste);return r?r.plan.taste:null}
function tasteHtml(){const t=tasteNow(),off=new Set((S.taste_off||[]).map(x=>String(x).toLowerCase()));if(!t)return'';
  const chip=(w,cls)=>off.has(String(w).toLowerCase())?'':`<span class="taste-chip ${cls}">${escB(w)}<button aria-label="לבטל את ${escB(w)}" onclick="tasteOff('${escB(w).replace(/'/g,"\\'")}')">✕</button></span>`;
  const rows=[[t.likes,'like','עולות בעדיפות: משרות עם'],[t.dislikes,'dis','יורדות בעדיפות: משרות עם'],[t.avoid_cos,'dis','חברות שדילגת עליהן'],[t.avoid_locs,'dis','מקומות שדילגת עליהם']]
    .filter(([xs])=>(xs||[]).some(w=>!off.has(String(w).toLowerCase())));
  if(!rows.length)return`<h3 class="sub-h">מה ${escB(N('hunter'))} למד ממך</h3><p class="help">עוד מעט: אחרי עוד כמה שמירות ודילוגים ${escB(N('hunter'))} יתחיל להתאים לך את הסדר.</p>`;
  return`<h3 class="sub-h">מה ${escB(N('hunter'))} למד ממך</h3><p class="help">מהמשרות ששמרת ומהדילוגים. משנה רק את הסדר שבו משרות נבדקות, לא את הציון. אפשר לבטל כל פריט.</p>
    ${rows.map(([xs,cls,l])=>`<div class="taste-row"><span>${l}</span><div>${xs.map(w=>chip(w,cls)).join('')}</div></div>`).join('')}`}
function tasteOff(w){S.taste_off=[...new Set([...(S.taste_off||[]),w])];save();renderProfile();toast(`${N('hunter')} לא ישתמש יותר ב"${w}" מהסריקה הבאה`)}

/* ═════════ סיור באפליקציה (בסגנון TipKit) ═════════
   מצביע על הכפתורים האמיתיים, ומותאם למצב של המשתמש: משרות שמחכות, סריקה ראשונה שרצה, קורות חיים חסרים, התחום.
   סיור ראשי פעם אחת, וטיפ קצר בפעם הראשונה שנכנסים לכל מסך. כל צעד נמדד (track) כדי ללמוד איפה נוטשים. */
const tv=x=>typeof x==='function'?x():x;
function tourMain(){const q=queue().length,a=ans(),sw=domainOf(a)==='פיתוח תוכנה',scan=typeof _prep!=='undefined'&&_prep&&_prep.scan,hasCv=!!(prof().cv||prof().cvName);
  return [
    {sel:'.brief',t:'מה חדש',d:`כאן ${N('assistant')} מסכם מה הצוות עשה בשבילך ב-24 השעות האחרונות. משרות חדשות תמיד ראשונות.`},
    q?{sel:'.br-go',t:`${q} משרות מחכות לך`,d:'לחיצה כאן פותחת אותן. מחליקים ימינה כדי לשמור, שמאלה כדי לדלג. כל דילוג מלמד את דורון.'}
     :scan?{sel:'#prepBar',t:`${N('hunter')} כבר מחפש`,d:'הסריקה הראשונה שלך רצה עכשיו. בעוד כמה דקות יופיעו כאן המשרות הראשונות.'}
     :{sel:'#menuBtn',t:'משרות',d:`${N('hunter')} מחפש פעמיים ביום. כשיש משרות חדשות, מופיע מספר על התפריט.`},
    {sel:'.next',t:'הצעדים הבאים',d:'מה כדאי לעשות עכשיו, לפי סדר חשיבות. לחיצה מובילה ישר למקום.'},
    {sel:'#chatBtn',t:`${N('assistant')} עונה על הכל`,d:'איך משהו עובד באפליקציה, איזו משרה מתאימה, תרגול ראיון, שאלה מטופס הגשה, או לשנות הגדרות חיפוש. הוא מבקש אישור לפני כל שינוי.'},
    hasCv?{sel:'#tbAvatar',t:'הפרופיל שלך',d:`כדאי להשלים "פרטים לטפסי הגשה"${sw?'':' ותיק עבודות'}. ככה ערכת ההגשה מוכנה, והמכתבים מדויקים יותר.`}
         :{sel:'#tbAvatar',t:'חסרים קורות חיים',d:'בלי קורות חיים הסוכנים לא יכולים לדרג משרות או לכתוב מכתבים. מעלים בפרופיל, לוקח דקה.'},
    {sel:'#menuBtn',t:'הכל בתפריט',d:'משרות, הגשות, הכנה לראיון, LinkedIn והמשרד. שום דבר לא נשלח בשמך בלי שתלחץ בעצמך. הסיור נפתח שוב מהתפריט.'},
  ].filter(Boolean)}
const PAGE_TIPS={
  jobs:[{sel:'#deck .jcard:not([aria-hidden])',t:'ככה מחליטים',d:'ימינה = לשמור (הצוות מכין מכתב, סקירה והכנה). שמאלה = לדלג. לחיצה על הכרטיס = כל הפרטים ולמה הציון.'},
        {sel:'#addJobBtn',t:'מצאת משרה בעצמך?',d:'מדביקים קישור, ודורון מדרג אותה כמו כל משרה אחרת.'}],
  apps:[{sel:'#appsList .app',t:'המשרות ששמרת',d:'בכל משרה: ערכת הגשה (מכתב, פרטים, מילוי טופס), הכנה לראיון וסקירת החברה. מסמנים "הגשתי" אחרי ששלחת.'},
        {sel:'#appsList > .btn',t:'לא רוצה לחכות?',d:'"לעדכן הכל עכשיו" מריץ את הסוכנים רק בשבילך. בדרך כלל 2 עד 4 דקות.'}],
  profile:[{sel:'#planCard',t:'מה מחפשים בשבילך',d:'כאן רואים ומשנים תפקידים, אזורים, חברות יעד וערוצי טלגרם. אפשר גם פשוט לבקש מ'+N('assistant')+' בצ׳אט.'}],
};
let tourSteps=[],tourI=-1,tourKind='';
function tourStart(kind){kind=kind||'main';if(kind==='main'){if(curPg!=='main')goPage('main');closeDrawer&&closeDrawer()}
  /* רק אלמנטים שבאמת נראים עכשיו: מסכים אחרים קיימים בדף אבל מוסתרים (טיפ של "הגשות" הופיע מעל LinkedIn) */
  tourSteps=(kind==='main'?tourMain():PAGE_TIPS[kind]||[]).filter(st=>tourVisible(document.querySelector(st.sel)));if(!tourSteps.length)return;
  tourKind=kind;tourI=0;track('tour_start',{k:kind});setTimeout(tourShow,kind==='main'?150:450)}
const tourVisible=el=>{if(!el||el.offsetParent===null)return false;const r=el.getBoundingClientRect();return r.width>0&&r.height>0};
/* עברו למסך אחר באמצע טיפ של מסך: סוגרים בלי לסמן שנראה, כדי שיופיע בפעם הבאה במקום הנכון */
function tourAbortFor(pg){if(tourI<0||tourKind==='main'||tourKind===pg)return;const k=tourKind;tourI=-1;S.tips=S.tips||{};S.tips[k]=0;save();$('tour')&&$('tour').remove();document.removeEventListener('keydown',tourKey)}
function pageTip(pg){if(!PAGE_TIPS[pg]||tourI>=0)return;S.tips=S.tips||{};if(S.tips[pg])return;
  setTimeout(()=>{if(curPg===pg&&tourI<0&&!document.querySelector('.sheet.on, #onb.on')){S.tips[pg]=1;save();tourStart(pg)}},700)}
function tourEnd(done){const k=tourKind;track(done?'tour_done':'tour_skip',{k,at:tourI,of:tourSteps.length});
  tourI=-1;if(k==='main')S.tourDone=true;else{S.tips=S.tips||{};S.tips[k]=1}save();$('tour')&&$('tour').remove();document.removeEventListener('keydown',tourKey)}
function tourKey(e){if(e.key==='Escape')tourEnd(false);if(e.key==='ArrowLeft'||e.key==='Enter'){e.preventDefault();tourNext()}if(e.key==='ArrowRight'&&tourI>0){tourI--;tourShow()}}
function tourNext(){tourI++;tourI>=tourSteps.length?tourEnd(true):tourShow()}
function tourShow(){
  if(tourKind!=='main'&&curPg!==tourKind){tourAbortFor(curPg);return}
  const st=tourSteps[tourI],el=document.querySelector(st.sel);if(!tourVisible(el)){tourNext();return}
  const rm=matchMedia('(prefers-reduced-motion:reduce)').matches;
  /* גוללים רק בתוך אזור גלילה אמיתי (.scroll). scrollIntoView גלל גם מסכים עם overflow:hidden (משרות),
     והתוכן נשאר מוזז מתחת לסרגל העליון עם כותרת חתוכה גם אחרי הסיור */
  const sc=el.closest('.scroll');if(sc){const a=el.getBoundingClientRect(),b=sc.getBoundingClientRect();
    sc.scrollBy({top:a.top+a.height/2-(b.top+b.height/2),behavior:rm?'auto':'smooth'})}
  setTimeout(()=>{const r=el.getBoundingClientRect(),pad=8,vh=innerHeight,below=r.top+r.height/2<vh/2;
    let w=$('tour');if(!w){w=document.createElement('div');w.id='tour';document.body.appendChild(w);document.addEventListener('keydown',tourKey)}
    const last=tourI===tourSteps.length-1,ax=Math.max(28,Math.min(innerWidth-28,r.left+r.width/2));
    w.innerHTML=`<div class="tour-hole${rm?'':' pulse'}" style="top:${r.top-pad}px;left:${r.left-pad}px;width:${r.width+pad*2}px;height:${r.height+pad*2}px"></div>
      <div class="tour-card" role="dialog" aria-modal="true" aria-labelledby="tourT" aria-describedby="tourD" style="top:0;visibility:hidden;--ax:${ax}px">
        <div class="tour-top"><span class="tour-n">${tourI+1} מתוך ${tourSteps.length}</span><button class="tour-x" aria-label="לסגור את הסיור" onclick="tourEnd(false)">✕</button></div>
        <b id="tourT">${escB(tv(st.t))}</b><p id="tourD">${escB(tv(st.d))}</p>
        <div class="tour-foot"><span class="tour-dots" aria-hidden="true">${tourSteps.map((_,i)=>`<i${i===tourI?' class="on"':i<tourI?' class="done"':''}></i>`).join('')}</span>
          <span>${tourI>0?`<button class="btn btn-sm btn-ghost" onclick="tourI--;tourShow()">הקודם</button>`:`<button class="btn btn-sm btn-ghost" onclick="tourEnd(false)">דלג</button>`}<button class="btn btn-sm tour-go" id="tourNext" onclick="tourNext()">${last?'הבנתי':'הבא'}</button></span></div></div>`;
    tourPlace(w.querySelector('.tour-card'),r,pad,below);$('tourNext').focus()},rm?40:320)}
/* החלון תמיד כולו בתוך המסך: מתחת למטרה אם יש מקום, אחרת מעליה, ואם המטרה גדולה מדי (כרטיס משרה) — מעליה בתחתית המסך */
function tourPlace(c,r,pad,below){const vh=innerHeight,m=12,gap=pad+14,h=Math.min(c.offsetHeight,vh-2*m);
  const tb=$('topbar'),top0=tb&&tb.offsetParent!==null?Math.max(0,tb.getBoundingClientRect().bottom-m+6):0;   // לא מתחת לסרגל העליון
  const fitB=vh-r.bottom-gap>=h+m,fitA=r.top-gap-top0>=h+m;let top,cls;
  if(fitB&&(below||!fitA)){top=r.bottom+gap;cls='below'}else if(fitA){top=r.top-gap-h;cls='above'}else{top=vh-h-m;cls='over'}
  /* מחשב: החלון ליד המטרה ולא באמצע המסך. אם יש מקום בצד — בצד, כדי לא להסתיר כפתורים (כרטיס משרה) */
  const vw=innerWidth,cw=Math.min(380,vw-2*m);
  if(vw>=1024){const side=r.left-gap-cw>=m?r.left-gap-cw:vw-r.right-gap-cw>=m?r.right+gap:null;
    if(side!==null&&cls!=='below'){c.style.left=side+'px';c.style.right='auto';c.style.margin='0';cls='side';top=r.top+Math.min(r.height,vh)/2-h/2}
    else{c.style.left=Math.max(m,Math.min(vw-cw-m,r.left+r.width/2-cw/2))+'px';c.style.right='auto';c.style.margin='0'}}
  c.style.top=Math.max(m+top0,Math.min(top,vh-h-m))+'px';c.className='tour-card '+cls;c.style.visibility=''}
