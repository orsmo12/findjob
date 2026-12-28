/* ═════════ shell ═════════ */
const TITLES={main:'לוח בקרה',jobs:'משרות חדשות',apps:'הגשות',prep:'הכנה לראיון',linkedin:'LinkedIn',office:'המשרד',profile:'הפרופיל שלי',settings:'הגדרות'};
let curPg='main';
function goPage(id,anchor){
  track('page_'+id);if(id==='jobs'&&queue().length)track('jobs_seen');
  if(typeof offAnimId!=='undefined') cancelAnimationFrame(offAnimId);
  closeDrawer();closeSheet();if(chatOpen)toggleChat();
  curPg=id;document.body.dataset.pg=id;
  document.querySelectorAll('.pg').forEach(p=>p.classList.toggle('on',p.id==='pg-'+id));
  document.body.className=(document.body.className.replace(/\bpg-\w+/g,'').trim()+' pg-'+id).trim();
  $('tbTitle').innerHTML=id==='main'?'<span class="wordmark" aria-hidden="true">findjob</span><span class="vh">לוח בקרה</span>':escB(TITLES[id]);
  document.title=id==='main'?'findjob':`${TITLES[id]} · findjob`;
  document.querySelectorAll('.dr-item[data-pg]').forEach(b=>{const on=b.dataset.pg===id;b.classList.toggle('active',on);on?b.setAttribute('aria-current','page'):b.removeAttribute('aria-current')});
  $('topbar').classList.remove('scrolled');
  const sc=document.querySelector('#pg-'+id+' .scroll'); if(sc) sc.scrollTop=0;
  ({main:renderHome,jobs:renderJobs,apps:renderApps,prep:renderPrep,linkedin:renderLinkedIn,profile:renderProfile,settings:renderSettings})[id]?.();
  if(id==='office'){setTimeout(()=>{sizeOff();drawOff();},80);renderOffice();renderOfficeMsgs();}
  if(anchor) setTimeout(()=>$(anchor)?.scrollIntoView({behavior:'smooth',block:'start'}),60);
  syncChrome();
  if(typeof tourAbortFor==='function')tourAbortFor(id);
  if(typeof pageTip==='function'&&S.tourDone)pageTip(id);
}
/* הסריקה הקבועה הבאה (Vercel Schedules: 06:40 ו-14:40 שעון ישראל) */
function nextScan(){const il=new Date(new Date().toLocaleString('en-US',{timeZone:'Asia/Jerusalem'})),m=il.getHours()*60+il.getMinutes();
  return m<6*60+40?'היום בבוקר (06:40)':m<14*60+40?'היום אחר הצהריים (14:40)':'מחר בבוקר (06:40)'}
function syncChrome(){
  const q=queue().length, ap=S.apps.filter(appNeedsMe).length, li=hotPosts().length+fixesLeft().length;
  [['bdJobs',q],['bdApps',ap],['bdLi',li]].forEach(([i,n])=>{$(i).hidden=!n;$(i).textContent=n;$(i).setAttribute('aria-label',`${n} מחכים לך`)});
  $('menuDot').hidden=!(q||hotPosts().length);
  {const d=$('drDev');if(d)d.hidden=!(CLOUDM&&typeof isOwner==='function'&&isOwner())}
  document.title=(q?`(${q}) `:'')+document.title.replace(/^\(\d+\)\s*/,'');   // מספר המשרות החדשות בלשונית
  if(!DEMO)try{if('setAppBadge' in navigator)q?navigator.setAppBadge(q):navigator.clearAppBadge()}catch(e){}
  const iv=S.apps.find(a=>a.status==='interview'&&a.iv);
  // 14.12: מועד בשורה הראשית והחברה מתחת (בשורה אחת זה נשבר באמצע)
  $('drIv').hidden=!iv; if(iv) $('drIvTxt').innerHTML=`${iv.iv?'ראיון '+escB(iv.iv):'ראיון'}<span class="dr-iv-co" dir="auto">${escB(JOBS[iv.jobId].co)}</span>`;
  const ini=initials(prof().first||prof().name);
  ['tbAvatar','drAvatar'].forEach(i=>$(i).textContent=ini);
  $('drName').textContent=prof().name; $('drGoal').textContent=goalTxt();
}
function openIvShortcut(){const iv=S.apps.find(a=>a.status==='interview');if(iv)openPrep(iv.jobId)}
function toggleDrawer(){$('drawerOverlay').classList.contains('open')?closeDrawer():openDrawer()}
function openDrawer(){syncChrome();$('drawerOverlay').classList.add('open');document.body.classList.add('drawer-open');$('menuBtn').setAttribute('aria-expanded','true');$('menuBtn').setAttribute('aria-label','סגירת התפריט')}
function closeDrawer(){$('drawerOverlay').classList.remove('open');document.body.classList.remove('drawer-open');$('menuBtn').setAttribute('aria-expanded','false');$('menuBtn').setAttribute('aria-label','פתיחת התפריט')}
(function(){
  let sx=0,sy=0,mode=null;
  document.addEventListener('touchstart',e=>{
    const t=e.touches[0],appLeft=$('app').getBoundingClientRect().left;sx=t.clientX;sy=t.clientY;
    const open=$('drawerOverlay').classList.contains('open');
    mode=!open&&sx-appLeft<22&&curPg!=='jobs'?'open':open?'close':null;
  },{passive:true});
  document.addEventListener('touchmove',e=>{
    if(!mode)return;const dx=e.touches[0].clientX-sx,dy=Math.abs(e.touches[0].clientY-sy);
    if(dy>40){mode=null;return}
    if(mode==='open'&&dx>36){openDrawer();mode=null}
    if(mode==='close'&&dx<-40){closeDrawer();mode=null}
  },{passive:true});
})();
document.addEventListener('scroll',e=>{if(e.target.classList&&e.target.classList.contains('scroll'))$('topbar').classList.toggle('scrolled',e.target.scrollTop>4)},true);
document.addEventListener('keydown',e=>{
  if(e.key==='Escape'){if($('sheet').classList.contains('open'))closeSheet();else if(chatOpen)toggleChat();else closeDrawer()}
  const typing=/INPUT|TEXTAREA/.test(document.activeElement.tagName);
  if(curPg==='jobs'&&!$('sheet').classList.contains('open')&&!typing&&!$('onb').classList.contains('open')){
    if(e.key==='ArrowRight'){e.preventDefault();decide('save')} if(e.key==='ArrowLeft'){e.preventDefault();decide('skip')}
    if(e.key==='i'||e.key==='ן'){e.preventDefault();openJobInfo()}   // 14.12: גם במקלדת עברית
  }
});

let sheetReturn=null;
function openSheet(html){sheetReturn=document.activeElement;$('sheetBody').innerHTML=html;$('sheetBody').scrollTop=0;$('sheet').classList.add('open');setTimeout(()=>$('sheet').querySelector('.sheet-x')?.focus({preventScroll:true}),60)}
function closeSheet(){if(!$('sheet').classList.contains('open'))return;$('sheet').classList.remove('open');sheetReturn?.focus?.({preventScroll:true})}

function toast(msg,{undo,chips,ms=3600}={}){
  $('toasts').querySelectorAll('.toast').forEach(t=>t.remove());
  const el=document.createElement('div');el.className='toast';
  el.innerHTML=`<div class="toast-row"><span>${escB(msg)}</span>${undo?'<button class="undo">ביטול</button>':''}</div>${chips?`<div class="toast-chips">${chips.map((c,i)=>`<button data-i="${i}">${escB(c.t)}</button>`).join('')}</div>`:''}`;
  const kill=()=>{el.classList.add('out');setTimeout(()=>el.remove(),220)};
  if(undo) el.querySelector('.undo').onclick=()=>{undo();kill()};
  let tm;
  if(chips) el.querySelectorAll('.toast-chips button').forEach(b=>b.onclick=()=>{const c=chips[b.dataset.i];
    if(!c.other){c.fn();kill();return}
    clearTimeout(tm);const box=el.querySelector('.toast-chips');
    box.innerHTML='<form class="toast-other"><input maxlength="60" placeholder="במילה או שתיים..." aria-label="סיבה אחרת"><button>שמירה</button></form>';
    const f=box.querySelector('form'),i=f.querySelector('input');i.focus();
    f.onsubmit=e=>{e.preventDefault();const v=i.value.trim();if(!v){i.focus();return}c.fn(v);kill()}});
  $('toasts').appendChild(el); tm=setTimeout(kill,ms);
}
function face(cv,idx,state){if(cv) drawFace(cv,idx,state||CAREER.agents[idx].state)}
/* הלוגו האמיתי של החברה (מ-LinkedIn/Indeed, או סמל האתר שלה) על ריבוע לבן; אם אין או שלא נטען — ראשי תיבות בצפחה */
function logo(j){const tile=`<span class="logo-tile" aria-hidden="true" style="background:linear-gradient(140deg,${j.c[0]},${j.c[1]})">${escB(j.ini)}</span>`;
  /* 21.12: לוגו, ואם פג או לא נטען — סמל האתר, ורק אז ראשי תיבות */
  const fav=j.site?`https://www.google.com/s2/favicons?domain=${encodeURIComponent(j.site)}&sz=128`:'',src=j.logo||fav,f2=j.logo&&fav?fav:'';
  if(!src)return tile;
  return `<span class="logo-tile logo-img" aria-hidden="true"><img src="${escB(src)}" alt="" loading="lazy" referrerpolicy="no-referrer" onerror="const p=this.parentNode;if(p.dataset.f2){this.src=p.dataset.f2;p.dataset.f2=''}else p.outerHTML=p.dataset.f" onload="if(this.naturalWidth<24)this.onerror()"></span>`.replace('class="logo-tile logo-img"',`class="logo-tile logo-img" data-f="${escB(tile)}" data-f2="${escB(f2)}"`)}
const pav=n=>`<span class="pav" aria-hidden="true">${escB([...n.trim()][0]||'?')}</span>`;
const ICO={
  li:'<svg viewBox="0 0 24 24"><rect x="3" y="3" width="18" height="18" rx="4"/><path d="M8 10v6M8 7.5v.01M12 16v-3.5a2 2 0 014 0V16M12 10v6"/></svg>',
  cal:'<svg viewBox="0 0 24 24"><rect x="3" y="5" width="18" height="16" rx="3"/><path d="M3 10h18M8 3v4M16 3v4"/></svg>',
  jobs:'<svg viewBox="0 0 24 24"><rect x="5" y="3" width="14" height="18" rx="3"/><path d="M9 8h6M9 12h6M9 16h3"/></svg>',
  mail:'<svg viewBox="0 0 24 24"><rect x="3" y="5" width="18" height="14" rx="3"/><path d="M4 7l8 6 8-6"/></svg>',
  send:'<svg viewBox="0 0 24 24"><path d="M22 2L11 13"/><path d="M22 2l-7 20-4-9-9-4z"/></svg>',
  spark:'<svg viewBox="0 0 24 24"><path d="M9 18h6M10 21h4M12 3a6 6 0 00-3.5 10.9c.6.5 1 1.2 1 2V16h5v-.1c0-.8.4-1.5 1-2A6 6 0 0012 3z"/></svg>',   // נורה (במקום ניצוץ ✨)
  sync:'<svg viewBox="0 0 24 24"><path d="M20 12a8 8 0 01-14.3 4.9M4 12a8 8 0 0114.3-4.9M18 3v4h-4M6 21v-4h4"/></svg>',
  copy:'<svg viewBox="0 0 24 24"><rect x="9" y="9" width="12" height="12" rx="2.5"/><path d="M5 15V5a2 2 0 012-2h10"/></svg>',
  open:'<svg viewBox="0 0 24 24"><path d="M14 4h6v6M20 4l-9 9"/><path d="M18 14v5a1 1 0 01-1 1H5a1 1 0 01-1-1V7a1 1 0 011-1h5"/></svg>',
};

/* ═════════ לוח בקרה ═════════ */
const byFit=(x,y)=>((JOBS[y.jobId]||{}).fit||0)-((JOBS[x.jobId]||{}).fit||0);
function nextSteps(){
  const out=[],hp=hotPosts(),q=queue();
  if(hp.length&&(CLOUDM||!REAL)) out.push({ic:ICO.li,c:'i-amber',b:hp.length===1?'פוסט ששווה להגיב עליו':`${hp.length} פוסטים ששווה להגיב עליהם`,s:CLOUDM?'תגובות מוכנות להעתקה':`הראשון פורסם לפני ${Math.min(...hp.map(p=>p.mins))} דק׳`,w:CLOUDM?null:['עכשיו','w-urgent'],go:"goPage('linkedin')"});
  S.apps.filter(a=>a.status==='interview').forEach(a=>out.push({ic:ICO.cal,c:'i-amber',b:`ראיון ב-${JOBS[a.jobId].co}${a.iv?', '+a.iv:''}`,s:'ההכנה מוכנה',w:['השבוע','w-soon'],go:`openPrep('${a.jobId}')`}));
  S.apps.filter(a=>a.status==='screening').forEach(a=>out.push({ic:ICO.cal,c:'i-sky',b:`שיחה ראשונה עם ${JOBS[a.jobId].co}`,s:'ההכנה מחכה לך',go:`openPrep('${a.jobId}')`}));
  /* 28.12: משרה טובה ששמרת ומחכה יומיים עולה למעלה (עד 2). קודם השמורות היו בסוף ונחתכו אחרי 5 שורות */
  const saved=S.apps.filter(a=>a.status==='saved').sort(byFit),hot=saved.filter(a=>JOBS[a.jobId].fit>=4&&daysSince(a.date)>=2).slice(0,2);
  const svStep=a=>({ic:ICO.send,c:'i-green',b:`${JOBS[a.jobId].co}: שמרת ועוד לא הגשת`,s:`התאמה ${JOBS[a.jobId].fit} · נשמרה ${agoTxt(daysSince(a.date))}${lettered(JOBS[a.jobId])?' · המכתב מוכן':''}`,go:`openApp('${a.id}','letter')`});
  hot.forEach(a=>out.push(svStep(a)));
  if(q.length) out.push({ic:ICO.jobs,c:'i-green',b:q.length===1?'משרה חדשה מחכה לך':`${q.length} משרות חדשות מחכות לך`,s:q.slice(0,2).map(id=>JOBS[id].co).join(', ')+(q.length>2?` ועוד ${q.length-2}`:''),go:"goPage('jobs')"});
  S.apps.filter(followDue).forEach(a=>out.push({ic:ICO.mail,c:'i-teal',b:`${JOBS[a.jobId].co} לא ענו ${daysSince(a.date)} ימים`,s:'הודעת המשך מוכנה',go:`openApp('${a.id}','details')`}));
  saved.filter(a=>!hot.includes(a)).forEach(a=>out.push(svStep(a)));
  const fl=(REAL&&!CLOUDM)?0:fixesLeft().length; if(fl) out.push({ic:ICO.spark,c:'i-teal',b:fl===1?'שיפור אחד לפרופיל LinkedIn':`${fl} שיפורים לפרופיל LinkedIn`,s:'טקסט מוכן להעתקה',go:"goPage('linkedin','liFixes')"});
  return out;
}
/* הבריף של שי: רק מה שחדש או השתנה. לא חוזר על "הצעדים הבאים" */
const BR_IC={hunter:'jobs',researcher:'spark',assistant:'mail',coach:'cal',linkedin:'li',strategist:'spark'};
/* הבריף הישן (רשימת הודעות): רק אם עוד אין סיכום יומי של שי */
function oldBrief(brief){return `<section class="brief" aria-labelledby="brH"><div class="brief-top"><h2 id="brH">מה חדש</h2><span>${escB(N('assistant'))} · ב-24 השעות האחרונות</span></div>
      ${brief.length?`<ul class="br-list">${brief.map((x,i)=>`<li${i>2?' class="br-more" hidden':''}${x.go?` class="br-go" onclick="${x.go}"`:''}><span class="br-ic" aria-hidden="true">${x.ic}</span><span class="br-t">${escB(x.t)}</span></li>`).join('')}</ul>
      ${brief.length>3?`<button class="br-toggle" onclick="const L=this.previousElementSibling,open=L.classList.toggle('all');L.querySelectorAll('.br-more').forEach(l=>l.hidden=!open);this.textContent=open?'פחות':'עוד ${brief.length-3}'">עוד ${brief.length-3}</button>`:''}`
      :`<p>אין חדש מאז הבוקר. הצעדים הבאים מחכים למטה.</p>`}</section>`}
/* ═════════ "מה חדש": הסיכום היומי של שי (agent_core/brief.py, AI עם בדיקת אמת) + מה שקרה מאז, בקוד ═════════ */
const BR_TONE={new:['חדש','tn-new'],update:['עדכון','tn-upd'],wait:['בדרך','tn-wait'],bg:['ברקע','tn-bg']};
const BR_GO={apps:"goPage('apps')",jobs:"goPage('jobs')",linkedin:"goPage('linkedin')",prep:"goPage('prep')",profile:"goPage('profile')"};
function shaiToday(){const r=(typeof RUNS!=='undefined'&&RUNS||[]).filter(x=>x.stats&&x.stats.brief_ai).sort((a,b)=>b.created_at.localeCompare(a.created_at))[0];
  return r&&Date.now()-new Date(r.created_at)<30*36e5?r:null}
/* מאז הסיכום: רק דברים קריטיים, בקוד (בלי עוד קריאת AI) */
function sinceBrief(t0){const out=[],seen=new Set();
  for(const r of (typeof RUNS!=='undefined'&&RUNS||[])){const m=(r.stats||{}).msg||'';if(!m||new Date(r.created_at)<=t0)continue;
    let it=null;
    if(r.agent==='hunter'&&/משרות חדשות/.test(m))it={t:m.replace(/^.*?:\s*/,''),tone:'new',go:'jobs'};
    else if(r.agent==='assistant'&&/מכתב פנייה מוכן/.test(m))it={t:m.split('.')[0],tone:'update',go:'apps'};
    else if(/נסגרה למועמדים/.test(m))it={t:m.split('.')[0],tone:'update',go:''};
    if(it&&!seen.has(it.t)){seen.add(it.t);it.at=r.created_at;out.push(it)}}
  return out.slice(0,4)}
function brLi(x,i,hide){const [lbl,cls]=BR_TONE[x.tone]||BR_TONE.update/* act ישן → עדכון */,go=BR_GO[x.go];
  return `<li class="b2-i ${cls}${hide?' b2-more':''}"${hide?' hidden':''}>${go?`<button onclick="${go}">`:'<div>'}<span class="b2-tag">${lbl}</span><span class="b2-t">${escB(x.t)}</span>${go?'<span class="b2-go" aria-hidden="true">‹</span></button>':'</div>'}</li>`}
/* "שי מעדכן אותך": 3 שורות קצרות (עד 2 שורות טקסט כל אחת), השאר ב"עוד" שנפתח במקום. מכתבים מאוחדים לשורה אחת */
function brShort(t){t=String(t||'');const parts=t.split(/;\s*/);   // רשימת משרות ארוכה באנגלית → מספר + שמות החברות בלבד
  if(parts.length>1){const cos=[...new Set(parts.map(x=>((/\sב-(.+?)(?:\.\s.*)?$/.exec(x)||[])[1]||'').trim()).filter(Boolean))];if(cos.length)return`${parts.length} משרות חדשות: ${cos.slice(0,3).join(', ')}${cos.length>3?` ועוד ${cos.length-3}`:''}`}
  return t}
/* הסיכום נכתב פעם ביום, אבל המספרים בו נבדקים מול מה שיש עכשיו: משרות שכבר עברת עליהן לא "מחכות".
   שורה שחוזרת על הכותרת (אותן משרות חדשות) לא מוצגת פעמיים */
function brLive(head,list){const q=typeof queue==='function'?queue():[],n=q.length,JR=/משר(?:ות|ה)\s+חדש/;
  /* שורת משרות חדשות נבנית מחדש ממה שבאמת עוד מחכה (מספר + חברות), לא מהטקסט של הבוקר */
  const isJ=x=>x.go==='jobs'||(x.tone==='new'&&JR.test(x.t||'')),hadJobs=JR.test(head)||list.some(isJ);
  const cos=[...new Set(q.map(id=>(JOBS[id]||{}).co).filter(Boolean))];
  const now=n===1?`משרה חדשה: ${(JOBS[q[0]]||{}).title||''} ב-${(JOBS[q[0]]||{}).co||''}`:`${n} משרות חדשות: ${cos.slice(0,3).join(', ')}${cos.length>3?` ועוד ${cos.length-3}`:''}`;
  let done=false;const items=[];
  for(const x of list){if(!isJ(x)){items.push(x);continue}
    if(n&&!done&&!JR.test(head)){items.push(Object.assign({},x,{t:now,go:'jobs',tone:'new'}));done=true}}
  if(JR.test(head))head=n?head.replace(/\d+(?=\s*משרות\s+חדשות)/,String(n)):'';
  if(hadJobs&&!n)items.unshift({t:'עברת על כל המשרות החדשות ✓',tone:'update',go:''});
  return {head,items}}
function brMerge(list){const out=[],cos=[];list.forEach(x=>{const m=/^(?:מכתב פנייה מוכן ל-|הוכנו מכתבים חדשים ל-|מכתבים חדשים הוכנו:\s*)(.+)$/.exec(x.t||'');
    if(m)cos.push(...m[1].split(/,\s*/));else out.push(x)});
  if(cos.length){const u=[...new Set(cos.map(c=>c.trim()).filter(Boolean))];out.unshift({t:`מכתבי פנייה מוכנים: ${u.slice(0,3).join(', ')}${u.length>3?` ועוד ${u.length-3}`:''}`,tone:'update',go:'apps'})}
  return out}
function shaiBrief(){const r=shaiToday();if(!r)return '';const b=r.stats.brief_ai,t0=new Date(r.created_at);
  const items=b.items||[],bg=items.filter(x=>x.tone==='bg'),SHOW=3;
  const lv=brLive(b.headline||'',brMerge([...sinceBrief(t0),...items.filter(x=>x.tone!=='bg')]).map(x=>Object.assign({},x,{t:brShort(x.t)}))),all=lv.items;
  const when=t0.toLocaleTimeString('he-IL',{hour:'2-digit',minute:'2-digit'}),more=all.length-SHOW+(bg.length?1:0);
  return `<section class="brief b2" aria-labelledby="brH">
    <div class="b2-head"><span class="b2-av" aria-hidden="true">${escB((N('assistant')||'ש').slice(0,1))}</span><div><h2 id="brH">${escB(N('assistant'))} מעדכן אותך</h2><span>הסיכום של היום · ${escB(when)}</span></div></div>
    ${lv.head?`<p class="b2-hl">${escB(lv.head)}</p>`:''}
    ${all.length?`<ul class="b2-list">${all.map((x,i)=>brLi(x,i,i>=SHOW)).join('')}${bg.length?`<li class="b2-more b2-bg" hidden>${bg.map(x=>escB(x.t)).join(' · ')}</li>`:''}</ul>
      ${more>0?`<button class="br-toggle b2-tog" aria-expanded="false" onclick="const L=this.previousElementSibling,o=L.classList.toggle('all');L.querySelectorAll('.b2-more').forEach(l=>l.hidden=!o);this.setAttribute('aria-expanded',o);this.textContent=o?'פחות ▴':'עוד ${more} ▾'">עוד ${more} ▾</button>`:''}`
      :'<p class="b2-quiet">יום שקט. אין משהו שדורש ממך פעולה.</p>'}
  </section>`}
function briefItems(closed,sug){
  const out=[],day=Date.now()-864e5,seen=new Set();
  ((typeof RUNS!=='undefined'&&RUNS)||[]).forEach(r=>{const st=r.stats||{};
    if(!st.msg||st.memory||st.failures||st.usage_report||new Date(r.created_at)<day)return;
    if(r.agent==='hunter'&&st.shown!=null)return;   // "מצאתי X משרות" כבר בצעדים הבאים
    if(r.agent==='key_bad'){if(typeof keyBad==='function'&&keyBad()&&!seen.has('kb')){seen.add('kb');out.unshift({ic:ICO.spark,t:`${N('assistant')}: המפתח האישי שלך ל-AI לא עובד. בינתיים עובדים במכסה המשותפת.`,go:"goPage('settings')"})}return}
    const t=st.msg.split(/(?<=\.)\s/)[0];if(seen.has(t))return;seen.add(t);
    out.push({ic:ICO[BR_IC[r.agent]||'spark'],t:`${N(r.agent||'assistant')}: ${t}`})});
  closed.forEach(h=>out.unshift({ic:ICO.jobs,t:`${h.title} ב-${h.co} נסגרה למועמדים ועברה להיסטוריה.`}));
  const q=typeof queue==='function'?queue():[];   // משרות חדשות: תמיד ראשונות
  if(q.length)out.unshift({ic:ICO.jobs,t:`${N('hunter')}: ${q.length===1?'משרה חדשה אחת מחכה לך':q.length+' משרות חדשות מחכות לך'}.`,go:"goPage('jobs')"});
  if(sug.length)out.push({ic:ICO.spark,t:`${N('strategist')} מציע תפקיד חדש לחיפוש: ${sug.map(x=>x.value).join(', ')}.`});
  return out}
function renderHome(){
  const h=new Date().getHours();
  const hi=h<5?'לילה טוב':h<12?'בוקר טוב':h<17?'צהריים טובים':h<21?'ערב טוב':'לילה טוב';
  const date=new Date().toLocaleDateString('he-IL',{weekday:'long',day:'numeric',month:'long'});
  const steps=nextSteps(), q=queue(), iv=S.apps.find(a=>a.status==='interview'), fu=S.apps.filter(followDue);
  const saved=S.apps.filter(a=>a.status==='saved'&&JOBS[a.jobId]&&!JOBS[a.jobId].closed_at),ready=saved.filter(a=>JOBS[a.jobId].letter);
  const sug=(typeof pendingSuggestions==='function')?pendingSuggestions():[],sk=(typeof lastSkills==='function')?lastSkills():null;
  const posts=(typeof LI!=='undefined'&&LI.posts)||[],closed=(S.history||[]).filter(h=>h.reason==='closed'&&h.date&&Date.now()-new Date(h.date)<3*864e5);
  const brief=briefItems(closed,sug);
  const shown=steps.slice(0,5);
  $('homeScroll').innerHTML=`
    <div class="greet"><h2 class="greet-h">${hi}${prof().first?', '+escB(prof().first):''}</h2><p>${escB(date)}</p></div>
    ${typeof akHomeCard==='function'?akHomeCard():''}
    ${prof().cv&&typeof cvMixed==='function'&&cvMixed(prof().cv)?`<section class="cv-redo" aria-labelledby="cvRedoH"><h2 id="cvRedoH">כדאי להעלות שוב את קורות החיים</h2>
      <p>הקובץ שלך נקרא בסדר לא נכון, כנראה בגלל עמודות. מאז שיפרנו את הקריאה. העלאה מחדש תשפר את המכתבים ואת ההתאמות למשרות, וזה לוקח דקה.</p>
      <label for="cvFile" class="btn btn-primary btn-sm">להעלות קובץ</label></section>`:''}
    ${REAL?(FEEDD&&FEEDD.generated_at&&CLOUDM?'':`<div class="notice">${FEEDD&&FEEDD.generated_at?`המשרות אמיתיות, מהחיפוש של ${N('hunter')} ${escB(feedWhen())}.`:prof().cv?`${N('hunter')} יחפש לך משרות בסריקה הקרובה (07:00 או 15:00).`:`כדי ש${N('hunter')} יתחיל לחפש, צריך קורות חיים. <button class="link" style="color:var(--brand);font-weight:600" onclick="goPage('profile')">להעלאה</button>`} ${CLOUDM?'':'מסכי LinkedIn וההכנה לראיונות עוד מציגים דוגמאות.'}</div>`):prof().key?'':`<div class="notice">מוצגות דוגמאות עד חיבור הסוכנים. <button class="link" style="color:var(--brand);font-weight:600" onclick="goPage('settings')">לחיבור</button></div>`}
    ${shaiBrief()||oldBrief(brief)}
    <section class="next glass" aria-labelledby="nxH"><div class="next-h"><h2 id="nxH">הצעדים הבאים</h2>${steps.length>5?`<span>5 מתוך ${steps.length}</span>`:''}</div>
      ${shown.length?shown.map(x=>`<button class="nx" onclick="${x.go}"><span class="ic ${x.c}" aria-hidden="true">${x.ic}</span><span class="tx"><b>${escB(x.b)}</b><span>${escB(x.s)}</span></span>${x.w?`<span class="when ${x.w[1]}">${x.w[0]}</span>`:''}<span class="chev" aria-hidden="true"></span></button>`).join('')
        :'<p style="padding:6px 16px 14px;color:var(--ink2);font-size:14px">אין צעדים פתוחים כרגע. הסוכנים ממשיכים לעבוד ויעדכנו אותך.</p>'}
    </section>
    ${S.apps.some(a=>a.status!=='saved')?funnelHtml():''}
    <button class="today glass" id="qCard" onclick="openQuestions()"></button>
    <section class="todo glass" id="todoBox" aria-label="המשימות שלי"></section>`;
  renderQCard();renderTodo();if(typeof askFromHash==='function')setTimeout(askFromHash,0);
}
function renderQCard(){
  const el=$('qCard');if(!el)return;const {done,total}=qProgress();
  if(done>=total){el.remove();return}
  el.innerHTML=`<span class="qc-ring" style="--p:${Math.round(done/total*100)}" aria-hidden="true"><b class="num">${done}/${total}</b></span>
    <span class="today-txt"><b>ספר לסוכנים עוד עליך</b><span>${done?`נשארו ${total-done} שאלות קצרות. ממשיכים מאיפה שעצרת`:`${total} שאלות קצרות, אחת בכל מסך`}</span></span><span class="go-round" aria-hidden="true">${IC.arrow}</span>`;
}
function renderTodo(){
  const all=S.todos, left=all.filter(t=>!t.done).length, show=S.todoOpen?all:all.slice(0,4);
  $('todoBox').innerHTML=`
    <div class="todo-head"><h2>המשימות שלי</h2><span class="num">${left?`${left} פתוחות`:'הכל בוצע'}</span></div>
    <div id="todoList" role="list">${show.map(t=>`
      <div class="todo-item" role="listitem" data-id="${t.id}">
        <button class="tcheck${t.done?' done':''}" role="checkbox" aria-checked="${t.done}" aria-label="${escB(t.text)}" onclick="toggleTodo('${t.id}')"></button>
        <span class="ttext${t.done?' done':''}">${escB(t.text)}</span>
        <button class="thandle" aria-label="גרירה לשינוי הסדר" tabindex="-1"><svg viewBox="0 0 24 24"><circle cx="9" cy="6" r="1.6"/><circle cx="15" cy="6" r="1.6"/><circle cx="9" cy="12" r="1.6"/><circle cx="15" cy="12" r="1.6"/><circle cx="9" cy="18" r="1.6"/><circle cx="15" cy="18" r="1.6"/></svg></button>
      </div>`).join('')}</div>
    <div class="todo-foot"><label for="todoIn" class="vh">משימה חדשה</label><input id="todoIn" placeholder="משימה חדשה" enterkeyhint="done" onkeydown="if(event.key==='Enter')addTodo()"><button class="btn btn-sm btn-ghost" onclick="addTodo()">הוסף</button>${all.length>4?`<button class="todo-more" onclick="S.todoOpen=!S.todoOpen;save();renderTodo()">${S.todoOpen?'פחות':`הכל (${all.length})`}</button>`:''}</div>`;
  $('todoBox').querySelectorAll('.thandle').forEach(bindTodoDrag);
}
function toggleTodo(id){const t=S.todos.find(x=>x.id===id);t.done=!t.done;save();renderTodo()}
function addTodo(){const v=$('todoIn').value.trim();if(!v){$('todoIn').focus();return}S.todos.unshift({id:'t'+Date.now(),text:v,done:false});save();renderTodo();$('todoIn').focus();toast('המשימה נוספה')}
function bindTodoDrag(h){
  h.addEventListener('pointerdown',e=>{
    const item=h.closest('.todo-item'),list=$('todoList');item.classList.add('dragging');h.setPointerCapture(e.pointerId);
    const mv=ev=>{const others=[...list.querySelectorAll('.todo-item:not(.dragging)')];const nxt=others.find(o=>{const r=o.getBoundingClientRect();return ev.clientY<r.top+r.height/2});nxt?list.insertBefore(item,nxt):list.appendChild(item)};
    const up=()=>{item.classList.remove('dragging');h.removeEventListener('pointermove',mv);h.removeEventListener('pointerup',up);h.removeEventListener('pointercancel',up);
      const ids=[...list.querySelectorAll('.todo-item')].map(n=>n.dataset.id);S.todos=[...ids.map(id=>S.todos.find(t=>t.id===id)),...S.todos.filter(t=>!ids.includes(t.id))];save()};
    h.addEventListener('pointermove',mv);h.addEventListener('pointerup',up);h.addEventListener('pointercancel',up);
  });
}

/* ═════════ משרות חדשות ═════════ */
/* סריקה בלי משרות חדשות: הסבר אמיתי מהמספרים של הסריקה, במקום מסך ריק */
function lastScanWhy(){const s=(typeof FEEDD!=='undefined'&&FEEDD&&FEEDD.stats)||{};if(s.shown||!s.collected)return'';
  const no=(s.too_senior||0)+(s.off_field||0);
  return `<p class="scan-why">בסריקה האחרונה ${escB(N('hunter'))} בדק ${s.collected} משרות: ${s.already_seen||0} כבר ראית${no?`, ${no} לא מתאימות לרמה או לתחום`:''}. מהשאר לא נמצאה משרה חדשה שמתאימה לך.</p>`}
let lastAct=null, busy=false;
function renderJobs(){
  $('addJobBtn').hidden=!CLOUDM;
  const q=queue(),done=DECK.length-q.length,saved=DECK.filter(id=>S.decisions[id]==='save').length;
  const skipped=DECK.filter(id=>S.decisions[id]&&S.decisions[id]!=='save').length;
  $('jobsCount').innerHTML=q.length?`<b>${q.length===1?'נשארה משרה אחת':`נשארו ${q.length} משרות`}</b><span>מתוך ${DECK.length}</span>`:DECK.length?`<b>עברת על כל ${DECK.length} המשרות</b>`:'';
  $('jobsFiltered').textContent=!DECK.length?'':[saved&&`${saved} נשמרו`,skipped&&`${skipped} דילגת`,FILTERED_OUT&&`${FILTERED_OUT} סוננו כבכירות`].filter(Boolean).join(' · ');
  $('deckProg').innerHTML=`<span class="dp-fill" style="width:${DECK.length?Math.round(done/DECK.length*100):0}%"></span>`;
  $('deckProg').setAttribute('aria-hidden','true');
  const deck=$('deck');
  if(!q.length){
    $('deckActions').style.display='none';
    const sv=S.apps.filter(a=>a.status==='saved').length,scanning=typeof _prep!=='undefined'&&_prep&&_prep.scan;
    /* שלושה מצבים שונים: הסריקה הראשונה רצה / עוד לא היו משרות / באמת עברת על הכל */
    if(!DECK.length&&CLOUDM&&(prof().cv||'').trim().length<CV_MIN){deck.innerHTML=`<div class="empty"><div class="empty-ic">📄</div><h3>חסרים קורות חיים</h3>
      <p>בלעדיהם ${escB(N('hunter'))} לא יכול לחפש ולדרג משרות בשבילך. לוקח דקה.</p><button class="btn btn-primary" onclick="goPage('profile')">להעלות קורות חיים</button></div>`;return}
    if(scanning&&!DECK.length){deck.innerHTML=`<div class="empty" role="status"><div class="empty-ld">${LD('ld-l')}</div><h3>${escB(N('hunter'))} מחפש לך משרות ראשונות</h3>
      <p>בדרך כלל 10–15 דקות. אפשר להמשיך להסתובב באפליקציה, המשרות יופיעו כאן לבד.</p>${skelHtml(2)}</div>`;return}
    if(!DECK.length){deck.innerHTML=`<div class="empty"><div class="empty-ic">🔍</div><h3>עוד אין כאן משרות</h3>
      <p>${escB(N('hunter'))} מחפש פעמיים ביום. הסריקה הבאה: ${escB(nextScan())}.</p>${CLOUDM?`${prepBtn('scan','לחפש עכשיו','btn btn-primary')}`:''}</div>`;return}
    deck.innerHTML=`<div class="empty"><div class="empty-ic">✓</div><h3>עברת על כל המשרות החדשות</h3>${lastScanWhy()}<p>${escB(N('hunter'))} יחפש שוב ${escB(nextScan())}.${scanning?' הוא כבר מחפש עכשיו.':''}${sv?(sv===1?' בינתיים משרה אחת ששמרת מחכה להגשה.':` בינתיים ${sv} משרות ששמרת מחכות להגשה.`):''}</p>${sv?`<button class="btn btn-primary" onclick="goPage('apps')">להגשות</button>`:`<button class="btn btn-ghost" onclick="goPage('main')">ללוח הבקרה</button>`}</div>`;
    return;
  }
  $('deckActions').style.display='';
  deck.innerHTML=q.slice(0,3).reverse().map((id,ri,arr)=>{
    const pos=arr.length-1-ri;const j=JOBS[id];
    return`<article class="jcard${pos===1?' behind':pos===2?' behind2':''}" data-id="${id}" ${pos?'aria-hidden="true"':`aria-label="${escB(j.title)} ב-${escB(j.co)}, התאמה ${j.fit} מתוך 5"`}>${cardInner(j)}${pos===0?'<span class="stamp save" aria-hidden="true">שמור</span><span class="stamp skip" aria-hidden="true">דלג</span>':''}</article>`;
  }).join('');
  bindSwipe(deck.querySelector('.jcard:not(.behind):not(.behind2)'));
}
function fitLbl(f,j){return j&&j.lvl?j.lvl:f>=4.3?'התאמה חזקה':f>=4?'התאמה טובה':'שווה בדיקה'}
/* פירוק הציון לשני ממדים (ברוח Jobright): כישורים (מפרויקטים, קורסים ועבודה) ורמת ניסיון (רק עבודה בתשלום) */
/* דרישות המודעה (רק מה שהמודעה כותבת, לא ניחושים): חסר קודם. משרות שדורגו לפני השינוי: כמו קודם, "X מתוך Y" */
/* 9.12: דרישה בשורה משלה (כמו "למה זה מתאים"), כי הדרישות בעברית ארוכות מדי לענן תגיות. מה שיש קודם, אחר כך מה שחסר */
function rqList(xs){return[...xs].sort((a,b)=>b[1]-a[1]).map(([t,m])=>{const h=typeof gapHe==='function'?gapHe(String(t)):String(t);   // "QA automation experience" → "ניסיון ב-QA automation"
  return`<div class="jc-r rq-r"><span class="ic ${m?'ok':'gap'}" aria-hidden="true">${m?'✓':'!'}</span><span dir="auto">${escT(h)}</span><span class="vh">${m?'יש':'חסר'}</span></div>`}).join('')}
function dimsHtml(j){const d=j.dims;if(!d)return'';const [m,n]=String(d.skills||'0/0').split('/'),rq=Array.isArray(d.req)&&d.req.length;
  return`${rq?`<div class="rq"><div class="rq-h">דרישות חובה</div><div class="rq-l">${rqList(d.req)}</div>${(d.nice||[]).length?`<div class="rq-h">יתרון</div><div class="rq-l">${rqList(d.nice)}</div>`:''}</div>`:''}<div class="dims">${rq?'':`<span><b>כישורים</b> ${m} מתוך ${n} דרישות</span>`}<span class="${d.level==='ok'?'ok':'gap'}"><b>ניסיון</b> ${d.level==='ok'?'מתאים לרמה שלך':escB(j.lvl||'דורשת יותר ניסיון')}</span></div>`}
function pills(f){const full=Math.floor(f),part=f-full;return`<div class="pills" aria-hidden="true">${[0,1,2,3,4].map(i=>`<i>${i<full?'<b></b>':i===full&&part>0?`<b style="right:${((1-part)*100).toFixed(0)}%"></b>`:''}</i>`).join('')}</div>`}
function cardInner(j){
  return`<div class="jc-top">${logo(j)}<div style="flex:1;min-width:0"><div class="jc-title" dir="${dirOf(j.title)||'auto'}" style="text-align:right">${escB(j.title)}</div><div class="jc-co">${escB(j.co)} · ${escB(j.loc)}</div></div></div>
    <div class="fit"><div class="fit-num num">${j.fit.toFixed(1)}<small>/5</small></div><div class="fit-right"><div class="fit-lbl">${fitLbl(j.fit,j)}</div>${pills(j.fit)}</div></div>
    <div class="jc-reasons">${j.reasons.slice(0,2).map(r=>`<div class="jc-r"><span class="ic ok" aria-hidden="true">✓</span><span>${escT(r)}</span></div>`).join('')}${j.gaps.slice(0,1).map(g=>`<div class="jc-r"><span class="ic gap" aria-hidden="true">!</span><span>חסר${j.dims&&j.dims.gn?' (יתרון)':''}: ${escB(g)}</span></div>`).join('')}</div>
    <div class="jc-desc" dir="auto">${escT(j.about&&j.about.role?[j.about.role,j.about.company].filter(Boolean).join(" "):j.desc)}</div>
    <div class="jc-tags">${j.tags.map(t=>`<span class="chip" lang="en">${escB(t)}</span>`).join('')}</div>
    <div class="jc-foot"><span>${escB(srcName(j))} · ${agoTxt(j.posted)}</span>${j.salary?`<span>${escB(j.salary)}</span>`:''}</div>`;
}
function bindSwipe(card){
  if(!card)return;
  let sx=0,dx=0,on=false;
  const st=card.querySelector('.stamp.save'),sk=card.querySelector('.stamp.skip');
  card.addEventListener('pointerdown',e=>{if(busy)return;on=true;sx=e.clientX;dx=0;card.setPointerCapture(e.pointerId);card.style.transition='none'});
  card.addEventListener('pointermove',e=>{if(!on)return;dx=e.clientX-sx;card.style.transform=`translateX(${dx}px) rotate(${dx*.05}deg)`;st.style.opacity=Math.max(0,Math.min(1,dx/90));sk.style.opacity=Math.max(0,Math.min(1,-dx/90))});
  const end=()=>{if(!on)return;on=false;
    if(Math.abs(dx)>90) decide(dx>0?'save':'skip');
    else if(Math.abs(dx)<6){card.style.transform='';openJobInfo()}
    else{card.style.transition='transform .4s cubic-bezier(.2,.9,.3,1.25)';card.style.transform='';st.style.opacity=0;sk.style.opacity=0}};
  card.addEventListener('pointerup',end);card.addEventListener('pointercancel',end);
}
function decide(kind){
  const q=queue();if(!q.length||busy)return;
  const id=q[0],j=JOBS[id],card=$('deck').querySelector(`.jcard[data-id="${id}"]`);
  track('job_'+kind,{fit:j&&j.fit?Math.round(j.fit*10)/10:null,src:j&&j.src||''});busy=true;
  if(card){card.classList.add('fly');card.style.transform=`translateX(${kind==='save'?130:-130}%) rotate(${kind==='save'?14:-14}deg)`;card.style.opacity='0';}
  S.decisions[id]=kind;
  if(kind==='save'&&!S.apps.find(a=>a.jobId===id)) S.apps.unshift({id:'a-'+id,jobId:id,status:'saved',date:new Date().toISOString(),letter:REAL?'':letterFor(j)});
  save();lastAct={id,kind};
  setTimeout(()=>{busy=false;renderJobs();syncChrome()},340);
  if(kind==='save') toast(`${j.co} נשמרה בהגשות`,{undo:undoLast});
  else toast('למה זה לא מתאים?',{undo:undoLast,ms:6500,chips:[{t:'המשרה נסגרה',fn:()=>jobClosedSkip(id)},...whyChips(id,j,'',t=>t==='לא עומד בדרישות'?askReq(id,j):toast('הבנתי. אציג פחות משרות כאלה'))]});
}
/* "המשרה נסגרה" בדילוג: לא סיבה שמלמדת טעם. רק מסמנים סגורה (גם בענן, כדי שהסוכנים לא יעבדו עליה) */
function jobClosedDeck(id){if(queue()[0]!==id)return;const j=JOBS[id],card=$('deck').querySelector(`.jcard[data-id="${id}"]`);
  if(card){card.classList.add('fly');card.style.transform='translateX(-130%) rotate(-14deg)';card.style.opacity='0'}
  busy=true;jobClosedSkip(id);lastAct=null;setTimeout(()=>{busy=false;renderJobs();syncChrome()},340)}
function jobClosedSkip(id){const j=JOBS[id];if(!j)return;track('job_closed_skip');j.closed_at=new Date().toISOString();S.decisions[id]=S.decisions[id]||'skip';
  save();closeInCloud(id,j.closed_at);toast('סימנתי שהמשרה נסגרה')}
/* סיבות לדילוג ולהסרה מההגשות (אותה רשימה). "אחר…" = טקסט חופשי קצר. נשמר בענן: דורון לומד מזה (agent_core/taste.py) */
const WHY=['לא עומד בדרישות','בכירה מדי','לא התחום שלי','מיקום','החברה','לא מעניין'];
function skipWhy(id,j,t,x,from){S.skipReasons[id]=t;S.skip=S.skip||{};
  S.skip[id]={r:t,t:(j&&j.title||'').slice(0,90),co:j&&j.co||'',loc:(j&&j.loc||'').slice(0,40),at:new Date().toISOString().slice(0,10)};
  if(x)S.skip[id].x=x.slice(0,60);if(from)S.skip[id].from=from;
  const ks=Object.keys(S.skip);if(ks.length>150)ks.sort((a,b)=>(S.skip[a].at||'').localeCompare(S.skip[b].at||'')).slice(0,ks.length-150).forEach(k=>delete S.skip[k]);
  track(from?'remove_reason':'skip_why',{r:t});save()}
/* "לא עומד בדרישות" → איזו דרישה (מהדרישות שהסוכן המדרג קרא מהמודעה). דורון לומד מה המשתמש לא עומד בו */
function askReq(id,j){const rq=((j.dims||{}).req||[]).slice().sort((a,b)=>b[1]-a[1]).map(r=>r[0]).filter(Boolean).slice(0,5);
  if(!rq.length){toast('הבנתי. אציג פחות משרות כאלה');return}
  const pick=x=>{if(S.skip&&S.skip[id]){S.skip[id].q=String(x).slice(0,40);save()}track('skip_req');toast('תודה, דורון יבדוק את זה טוב יותר')};
  setTimeout(()=>toast('איזו דרישה?',{ms:9000,chips:[...rq.map(t=>({t,fn:()=>pick(t)})),{t:'אחר…',other:true,fn:x=>pick(x)}]}),60)}
function whyChips(id,j,from,done){return[...WHY.map(t=>({t,fn:()=>{skipWhy(id,j,t,'',from);done(t)}})),
  {t:'אחר…',other:true,fn:x=>{skipWhy(id,j,'אחר',x,from);done('אחר')}}]}
function undoLast(){
  if(!lastAct)return;const{id,kind}=lastAct;delete S.decisions[id];delete S.skipReasons[id];if(S.skip)delete S.skip[id];
  if(kind==='save') S.apps=S.apps.filter(a=>!(a.jobId===id&&a.status==='saved'));
  save();lastAct=null;renderJobs();syncChrome();
}
/* 9.12: תקציר במקום העתקה של תחילת המודעה. כשיש קישור — המודעה המלאה נפתחת רק מהכפתור למטה (בלי כפתור כפול).
   בלי קישור — הטקסט המלא נפתח כאן. משרה שעוד אין לה תקציר: תחילת המודעה, מקוצרת */
function aboutHtml(j){const a=j.about,full=!j.url&&j.desc?`<details class="ab-full"><summary>להציג את כל המודעה</summary><p dir="auto">${escB(j.desc)}</p></details>`:'';
  if(!a)return`<p class="ab-co" dir="auto">${escB(String(j.desc||'').slice(0,280))}${String(j.desc||'').length>280?'…':''}</p>${full}`;
  const tags=(a.highlights||[]).filter(x=>/[\u0590-\u05FF]/.test(x));   // 10.12: תגית באנגלית (משרות שדורגו לפני הכלל) לא מוצגת
  return`${a.role?`<p class="ab-role">${escT(a.role)}</p>`:''}${a.company?`<p class="ab-co">${escT(a.company)}</p>`:''}
    ${tags.length?`<div class="ab-tags">${tags.map(x=>`<span>${escB(x)}</span>`).join('')}</div>`:''}${full}`}
function openJobInfo(id){
  id=id||queue()[0];if(!id)return;const j=JOBS[id];const inDeck=queue()[0]===id;
  openSheet(`<div style="display:flex;gap:13px;align-items:center">${logo(j)}<div style="min-width:0"><h3 id="sheetTitle" dir="${dirOf(j.title)||'auto'}" style="text-align:right">${escB(j.title)}</h3><div class="sheet-sub">${escB(j.co)} · ${escB(j.loc)}</div></div></div>
    <div class="fit" style="margin:16px 0 0"><div class="fit-num num">${j.fit.toFixed(1)}<small>/5</small></div><div class="fit-right"><div class="fit-lbl">${fitLbl(j.fit,j)}</div>${pills(j.fit)}</div></div>${dimsHtml(j)}
    ${j.reasons.length?`<div class="s-sec"><h4>למה זה מתאים לך</h4>${j.reasons.map(r=>`<div class="jc-r" style="margin-bottom:7px"><span class="ic ok" aria-hidden="true">✓</span><span>${escT(r)}</span></div>`).join('')}</div>`:''}
    ${j.warn?`<div class="s-sec"><p style="font-size:13px;color:var(--warn,#b7791f)">⚠ דורון קרא שוב את המודעה המלאה: ${escB(j.warn)}. שמרת אותה, אז היא נשארת אצלך.</p></div>`:''}
    ${j.partial?`<div class="s-sec"><p style="font-size:13px;color:var(--ink3)">לא היה תיאור מלא של המשרה, אז הדירוג לפי הכותרת בלבד ולא נכתב מה חסר.</p></div>`:''}
    ${j.gaps.length?`<div class="s-sec"><h4>מה חסר</h4>`:'<div hidden>'}${j.gaps.map(g=>`<div class="jc-r" style="margin-bottom:7px"><span class="ic gap" aria-hidden="true">!</span><span>${escT(g)}</span></div>`).join('')}</div>
    <div class="s-sec"><h4>על המשרה</h4>${aboutHtml(j)}</div>
    <div class="s-sec"><h4>פרטים</h4><div class="kv"><span>שכר</span><b>${escB(salaryTxt(j))}</b></div><div class="kv"><span>פורסם</span><b>${[escB(agoTxt(j.posted)),escB(adAt(j).trim())].filter(Boolean).join(', ')}</b></div></div>
    ${j.url?`<a class="btn btn-ghost" style="margin-top:14px;width:100%" href="${escB(j.url)}" target="_blank" rel="noopener">למודעה המלאה${escB(adAt(j))} ↗</a>`:''}
    ${CLOUDM?`<button class="btn btn-ghost" style="margin-top:8px;width:100%" onclick="askAboutJob('${id}')">לשאול את ${escB(N('assistant'))} על המשרה</button>`:''}
    <div class="field" style="margin-top:14px"><label for="jNote">הערה שלך למשרה</label><input id="jNote" value="${escB((S.jnotes||{})[id]||'')}" placeholder="למשל: יש לי מכר שם, לשאול על משמרות" onchange="S.jnotes=S.jnotes||{};S.jnotes['${id}']=this.value.trim();save()"></div>
    ${inDeck?`<div class="duo" style="margin-top:20px"><button class="btn btn-ghost" onclick="closeSheet();decide('skip')">דלג</button><button class="btn btn-primary" style="flex:2" onclick="closeSheet();decide('save')">שמור</button></div>
      <button class="btn btn-ghost btn-block" style="margin-top:8px" onclick="closeSheet();jobClosedDeck('${id}')">המשרה כבר נסגרה למועמדים</button>`:''}`);
}

/* ═════════ כיוון טקסט בכל המסכים: עברית או טקסט משולב — מימין לשמאל; אנגלית — משמאל לימין ═════════ */
const HEB_RE=/[\u0590-\u05FF]/,LAT_RE=/[A-Za-z]/;
const BIDI_SEL='textarea,.msg,.copybox,.post-text,.jc-desc,.jc-r>span:last-child,.hint,.wf-out,.task p,.task li>span,.q .qtxt,.om-tx p,.s-sec p,.card-sub,.hist-row b,.act-card>span,.src-list span,.toast-row>span';
const BIDI_HEAD='.sheet-sub,.app-sub,.jc-co,.wf-agent,.jc-title,.app-title,#sheetTitle,.prep-jobs b';  // כותרות: כיוון לפי התוכן, יישור נשאר לימין
function dirOf(t){return HEB_RE.test(t)?'rtl':LAT_RE.test(t)?'ltr':''}
function applyDir(el,head){const d=dirOf(el.tagName==='TEXTAREA'?el.value:el.textContent);if(!d)return;
  el.dir=d;el.style.direction=d;if(!head)el.style.textAlign=d==='ltr'?'left':'right';else el.style.textAlign='right'}
function fixDirs(root){if(!root||!root.querySelectorAll)return;
  if(root.matches){if(root.matches(BIDI_SEL))applyDir(root);else if(root.matches(BIDI_HEAD))applyDir(root,true)}
  root.querySelectorAll(BIDI_SEL).forEach(e=>applyDir(e));root.querySelectorAll(BIDI_HEAD).forEach(e=>applyDir(e,true))}
let _bidiQ=new Set(),_bidiT=0;
new MutationObserver(ms=>{ms.forEach(m=>m.addedNodes.forEach(n=>{if(n.nodeType===1)_bidiQ.add(n);else if(n.parentElement)_bidiQ.add(n.parentElement)}));
  if(!_bidiT)_bidiT=requestAnimationFrame(()=>{_bidiT=0;_bidiQ.forEach(fixDirs);_bidiQ.clear()})}).observe(document.body,{childList:true,subtree:true});
document.addEventListener('input',e=>{if(e.target.tagName==='TEXTAREA')applyDir(e.target)});
