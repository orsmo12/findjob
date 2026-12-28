/* ערכת צבעים: בהיר (ברירת מחדל) / כהה / לפי המכשיר. נשמר במכשיר, נקבע לפני הציור הראשון */
(()=>{let t='light';try{t=localStorage.getItem('fj_theme')||'light'}catch(e){}if(t==='auto')document.documentElement.removeAttribute('data-theme');else document.documentElement.setAttribute('data-theme',t)})();
function setTheme(t){try{localStorage.setItem('fj_theme',t)}catch(e){}if(t==='auto')document.documentElement.removeAttribute('data-theme');else document.documentElement.setAttribute('data-theme',t);if(typeof renderSettings==='function'&&curPg==='settings')renderSettings()}

/* ═════════ helpers ═════════ */
const $=id=>document.getElementById(id);
const esc=s=>String(s??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
// keep numeric ranges (18–21, ₪12–16K, 1–2) in reading order inside RTL text
const BIDI_RNG=/([₪$]?\d[\d.,]*K?\s*[–-]\s*[₪$]?\d[\d.,]*K?)/g;
const _esc=esc; window.escB=x=>_esc(x).replace(BIDI_RNG,'\u2066$1\u2069');
/* 10.12: C++ ו-C# בשורה בעברית יוצאים "++C". בידוד כיוון רק בטקסט לתצוגה (לא בשדות קלט, כדי שלא יישמרו תווים נסתרים) */
window.escT=x=>escB(x).replace(/(^|[^A-Za-z0-9])([A-Za-z][A-Za-z0-9.]*[+#]+)/g,'$1\u2066$2\u2069');
const LS={
  get(k,d){try{const v=localStorage.getItem('findjob_'+k);return v?JSON.parse(v):d}catch(e){return d}},
  set(k,v){try{localStorage.setItem('findjob_'+k,JSON.stringify(v))}catch(e){}},
  clear(){try{Object.keys(localStorage).filter(k=>k.startsWith('findjob_')).forEach(k=>localStorage.removeItem(k))}catch(e){}}
};
const DAY=864e5;
const daysAgoISO=n=>new Date(Date.now()-n*DAY).toISOString();
const daysSince=iso=>Math.max(0,Math.floor((Date.now()-new Date(iso).getTime())/DAY));
const agoTxt=n=>n==null?'תאריך לא ידוע':n===0?'היום':n===1?'אתמול':n===2?'לפני יומיים':`לפני ${n} ימים`;
const IC={
  arrow:'<svg viewBox="0 0 24 24"><path d="M15 18l-6-6 6-6"/></svg>',
  check:'✓'
};

/* ═════════ data — agents (single registry shared with the Office) ═════════ */
// index → Office character. key → backend node in agent_core.
const AGD=(what,does,gives,to)=>`<p class="agd-what">${what}</p><ul class="agd-list">${does.map(x=>`<li>${x}</li>`).join('')}</ul>`
  +`<div class="agd-row"><b>מה אתה מקבל</b><span>${gives}</span></div>`+(to?`<div class="agd-row"><b>עובד עם</b><span>${to}</span></div>`:'');
const TEAM_DEFAULT=[
  {key:'strategist',name:'יואב',role:'מנהל הצוות',state:'working',sched:'לפני כל סריקה ואחריה (מחלק משימות) · ישיבת צוות פעם בשבוע',
   desc:AGD('בונה את תוכנית החיפוש ומוביל את הצוות.',[
     'מתרגם את קורות החיים והשאלון לתפקידים, אזורים, רמה וחברות יעד, בהתאם לתחום שלך',
     'מנהל ישיבה שבועית: בודק מה הביא משרות ומה לא, ומתקן',
     'מוריד חיפושים שלא מביאים כלום ומוסיף חברות שמביאות משרות מתאימות',
     'מציע תפקידים חדשים שמתאימים לך, לאישורך'],
     'תוכנית חיפוש שקופה בפרופיל, דוח ישיבה במשרד והצעות לאישור','דורון (מה לחפש), מאיה (אילו כישורים חסרים)')},
  {key:'hunter',name:'דורון',role:'צייד משרות',state:'working',sched:'פעמיים ביום: 06:40 ו-14:40 · בודק משרות שמורות בבוקר',
   desc:AGD('מוצא משרות ומדרג אותן מול קורות החיים שלך.',[
     'אוסף מ-LinkedIn ו-Indeed ומדפי הקריירה של חברות היעד',
     'קורא כל מודעה במלואה ומסנן משרות שדורשות יותר ניסיון ממה שיש לך',
     'מדרג 1–5 לפי דרישות החובה שעמדת בהן, עם סיבות ומה חסר',
     'בודק שמשרות ששמרת עדיין פתוחות, ומעביר משרה שנסגרה להיסטוריה'],
     'משרות חדשות עם ציון, סיבות ומה חסר','יואב (תוכנית), שי, גיל ומאיה (משרות ששמרת)')},
  {key:'researcher',name:'גיל',role:'חוקר חברות',state:'idle',sched:'לפי משימות: משרה ששמרת או משרה בציון גבוה מאוד',
   desc:AGD('מכין סקירה על כל חברה ששמרת.',[
     'מחפש מידע ציבורי: מה החברה עושה, שלב, טכנולוגיות וחדשות',
     'כל עובדה עם קישור למקור. מה שאין לו מקור לא נכתב',
     'מכין חיפושים מוכנים ב-LinkedIn לאנשים שיכולים להמליץ עליך'],
     'סקירת חברה עם מקורות בכל הגשה','שי (המכתב), מאיה (ההכנה)')},
  {key:'coach',name:'מאיה',role:'מאמנת ראיונות וכישורים',state:'idle',sched:'לפי משימות: משרה ששמרת או משרה בציון גבוה מאוד',
   desc:AGD('מכינה אותך לראיון ומחזקת כישורים שחסרים.',[
     'שאלות צפויות לפי דרישות המודעה, עם רמז איך לענות מהניסיון שלך',
     'מטלות בית לדוגמה ממקורות ציבוריים, עם פתרון. אפשר לבקש אחרת',
     'כרטיס לכל כישור שחסר שוב ושוב: מה זה, איך מכניסים לפרויקט שלך, ושני מקורות לימוד'],
     'מסך הכנה לכל ראיון וכרטיסי כישורים','יואב (הפערים מהישיבה), קובי (פרויקטים לקורות החיים)')},
  {key:'linkedin',name:'קובי',role:'קורות חיים ו-LinkedIn',state:'sleeping',sched:'לפי משימות (קורות חיים למשרה) · פוסטים וקורות חיים פעם בשבוע',
   desc:AGD('אחראי על איך שאתה נראה למגייסים.',[
     'עובר על הריפוזיטוריז הציבוריים שלך ב-GitHub ומציע שורות לקורות החיים, רק מעובדות שבקוד',
     'מציע שיפורים לפרופיל ה-LinkedIn מתוך ה-PDF שהעלית',
     'מוצא פוסטים מהשבוע, מכין שתי הצעות תגובה וטיוטת פוסט שבועית'],
     'הצעות לקורות חיים (אתה מאשר, ומקבל PDF), שיפורי פרופיל ותגובות מוכנות. אתה זה שמפרסם','מאיה (כישורים), שי (המכתבים)')},
  {key:'assistant',name:'שי',role:'עוזר אישי',state:'working',sched:'לפי משימות (מכתבים) · בוקר: בריף · בצ׳אט בכל רגע',
   desc:AGD('כותב בשבילך ומחזיק את התמונה המלאה.',[
     'מכתב פנייה קצר לכל משרה ששמרת, רק מתוך קורות החיים והמודעה',
     'בריף בלוח הבקרה: מה חדש ומה הצעד הבא',
     'בצ׳אט: עונה על שאלות ומציע פעולות שמתבצעות רק אחרי שאתה מאשר'],
     'מכתבים מוכנים, בריף וצ׳אט','כל הצוות')},
];
// index → Office character (palette/desk). key → backend agent in agent_core.
const CAREER={id:'career',icon:'💼',lbl:'קריירה',color:'#0F8A64',lt:'#E6F4EE',desc:'חיפוש עבודה',prog:72,workflow:[],
  agents:TEAM_DEFAULT.map(a=>({...a}))};
const AG=key=>CAREER.agents.find(a=>a.key===key)||CAREER.agents[0];
const N=key=>AG(key).name;
function buildWorkflow(){
  const n=k=>N(k);
  if(typeof CLOUDM!=='undefined'&&CLOUDM&&window.__runsReady){CAREER.workflow=realWorkflow(n);return}
  CAREER.workflow=[
    {cmd:`${n('hunter')}.חיפוש לילה`,out:'41 משרות נאספו · 6 עברו את הסף · 3 סוננו כבכירות מדי',tag:'הושלם',state:'idle'},
    {cmd:`${n('researcher')}.מחקר`,out:'Mobileye: תקציר חברה וממליצים אפשריים',tag:'עובד',state:'working'},
    {cmd:`${n('assistant')}.מכתב`,out:'מכתב פנייה ל-Mobileye, לפי קורות החיים בלבד',tag:'ממתין',state:'idle'},
    {cmd:`${n('coach')}.הכנה`,out:'ראיון ב-Monday.com: 5 שאלות ומבנה תשובה',tag:'הושלם',state:'idle'},
    {cmd:`${n('linkedin')}.רדאר`,out:'3 פוסטים רלוונטיים מהיומיים האחרונים',tag:'עובד',state:'working'},
    {cmd:`${n('strategist')}.תכנון`,out:'יעד השבוע: 5 הגשות טובות · 5 תגובות · פוסט אחד',tag:'מתוזמן',state:'idle'},
  ];
}
/* תהליך העבודה: היומן החי של הסוכנים — מה כל אחד עושה, ומה הוא מעביר למי. החדש למעלה */
function realWorkflow(n){
  const ago=t=>{const d=new Date(t),now=new Date(),hm=d.toLocaleTimeString('he-IL',{hour:'2-digit',minute:'2-digit',hour12:false});
    const day=x=>new Date(x.getFullYear(),x.getMonth(),x.getDate()).getTime(),diff=Math.round((day(now)-day(d))/864e5);
    return diff===0?hm:diff===1?`אתמול ${hm}`:`${d.getDate()}.${d.getMonth()+1} ${hm}`};
  const logs=RUNS.filter(r=>r.stats&&r.stats.log).slice(0,60);
  if(!logs.length)return[{cmd:`${n('strategist')}.ממתין`,out:'כאן תראה בזמן אמת מה כל סוכן עושה. הסריקה הבאה: 07:00 או 15:00.',tag:'מתוזמן',state:'idle'}];
  const live=Date.now()-new Date(logs[0].created_at)<4*6e4;
  return logs.map((r,i)=>({cmd:`${n(r.agent||'hunter')}.${r.stats.to?'← '+n(r.stats.to):''}`.replace(/\.$/,''),out:r.stats.log,
    tag:ago(r.created_at),state:live&&i===0?'working':'idle'}));
}
// The Office engine reads DOMS[selDom]; findjob has exactly one domain.
const DOMS=[CAREER]; let selDom=0, selAg=0;

/* ═════════ data — jobs ═════════ */
const DEMO_JOBS={
  'j-mobileye':{co:'Mobileye',ini:'Me',c:['#0E7C86','#19A7A6'],title:'Computer Vision Student',loc:'ירושלים · משרת סטודנט',fit:4.5,
    reasons:['OpenCV ו-TensorFlow — אותו stack של AI Smart Crosswalk','משרת סטודנט, מתאים לשנה ג׳','צוות מחקר שעובד עם Python ו-C++'],
    gaps:['C++ מודרני (17/20) מופיע כדרישה'],tags:['Python','OpenCV','Deep Learning'],src:'אתר החברה',posted:1,salary:'₪60–75 לשעה',
    desc:'הצטרפות לצוות אלגוריתמים בתחום זיהוי אובייקטים בזמן אמת. 24 שעות שבועיות לפחות, גמישות בתקופת מבחנים.',deck:true},
  'j-guardz':{co:'Guardz',ini:'Gz',c:['#2B2D42','#4A4E78'],title:'Junior Software Engineer',loc:'תל אביב',fit:4.4,
    reasons:['Python ו-Backend הם הליבה של המשרה','מוגדרת לג׳וניורים, ללא דרישת שנות ניסיון','סטארט-אפ סייבר בצמיחה עם צוות קטן'],
    gaps:['Kubernetes — יתרון, לא חובה'],tags:['Python','AWS','REST'],src:'LinkedIn',posted:2,salary:'',
    desc:'פיתוח שירותי backend לפלטפורמת אבטחה לעסקים קטנים. עבודה צמודה עם צוות המוצר.',deck:true},
  'j-riskified':{co:'Riskified',ini:'Rf',c:['#3B5BDB','#5C7CFA'],title:'Junior Backend Engineer',loc:'תל אביב · היברידי',fit:4.1,
    reasons:['Python ו-SQL מופיעים בראש הדרישות','תוכנית קליטה מסודרת לג׳וניורים'],
    gaps:['Kafka','מערכות מבוזרות'],tags:['Python','SQL','Microservices'],src:'Greenhouse',posted:3,salary:'₪18–22K',
    desc:'צוות Data Platform מחפש מהנדס backend לבניית pipelines של עיבוד עסקאות בזמן אמת.',deck:true},
  'j-vhive':{co:'vHive',ini:'vH',c:['#F08C00','#FFA94D'],title:'Full Stack Developer',loc:'פתח תקווה',fit:4.0,
    reasons:['React ו-Socket.IO — כמו המערכות בזמן אמת שבנית','Computer Vision ברחפנים, מתחבר לפרויקט שלך'],
    gaps:['Docker','בסיסי נתונים גאוגרפיים'],tags:['React','Node.js','Real-time'],src:'Indeed',posted:4,salary:'',
    desc:'פיתוח ממשק ניהול לצי רחפנים אוטונומיים, מהשרת ועד התצוגה.',deck:true},
  'j-checkpoint':{co:'Check Point',ini:'CP',c:['#C2255C','#E64980'],title:'Software Engineer Student',loc:'תל אביב · משרת סטודנט',fit:3.9,
    reasons:['C++ ו-Linux מהקורסים ומהפרויקטים','משרת סטודנט עם מסלול להמשך'],
    gaps:['Networking','Reversing — יתרון'],tags:['C++','Linux'],src:'Comeet',posted:5,salary:'₪55–65 לשעה',
    desc:'פיתוח רכיבי אבטחה בצוות Threat Prevention. נדרשות 20 שעות שבועיות.',deck:true},
  'j-earnix':{co:'Earnix',ini:'Ex',c:['#2F9E44','#51CF66'],title:'Automation Engineer',loc:'רמת גן',fit:3.6,
    reasons:['Python לאוטומציה ובדיקות'],gaps:['CI/CD','Selenium / Playwright'],tags:['Python','QA Automation'],src:'Indeed',posted:6,salary:'',
    desc:'בניית תשתית בדיקות אוטומטיות למערכת תמחור ביטוחית.',deck:true},
  'j-monday':{co:'Monday.com',ini:'mo',c:['#6741D9','#9775FA'],title:'Full-Stack Developer',loc:'תל אביב · היברידי',fit:4.6,
    reasons:['React ו-TypeScript','צוות פלטפורמה עם Node.js'],gaps:['GraphQL'],tags:['React','TypeScript','Node.js'],src:'Greenhouse',posted:12,salary:'',
    desc:'פיתוח full-stack בצוות פלטפורמה של Work OS.',deck:false},
  'j-wix':{co:'Wix',ini:'Wx',c:['#1C1C1C','#495057'],title:'Frontend Engineer',loc:'תל אביב · היברידי',fit:4.2,
    reasons:['React ו-TypeScript','רכיבי drag & drop מורכבים'],gaps:['בדיקות E2E'],tags:['React','TypeScript'],src:'אתר החברה',posted:14,salary:'',
    desc:'פיתוח רכיבי עורך מתקדמים בצוות Editor.',deck:false},
};
/* משרות אמיתיות: אם נבנה עם קובץ התוצאות של דורון (memory/feed/jobs.json), רק הן מוצגות */
const CLOUDM=typeof CLOUD!=='undefined'&&!!CLOUD;   // גרסת הענן: משתמש מחובר, נתונים ב-Supabase
let FEEDD=(typeof FEED!=='undefined'&&FEED)?FEED:null;
const REAL=CLOUDM||!!(FEEDD&&Array.isArray(FEEDD.jobs));
const PALETTE=[['#2F4858','#4A7084'],['#3B5A6C','#5C7F92'],['#34505F','#56788A'],['#2B4250','#4E6C7D'],['#3E5C6A','#6A8B9A'],['#294352','#47697B']];   // גווני צפחה (ה-30%). צבע רק למבטא
function coIni(n){const w=String(n||'?').replace(/[^A-Za-z0-9\u0590-\u05FF ]/g,'').trim().split(/\s+/);return (w.length>1?w[0][0]+w[1][0]:w[0].slice(0,2))||'?'}
/* כמו hunter.gap_text: "חסר" = שם הדרישה בלבד (גם למשרות שדורגו לפני 22.11) */
const GAP_LEAD=/^\s*(?:חסר[:\s]+|חוסר\s+|אין\s+(?:ל[וה]\s+)?|(?:קורות החיים|קו"ח|הקודמת|המועמד(?:ת)?|היא|הוא|לא)\s+(?:לא\s+|אינ[והם]\s+)?(?:מציינ\S*|מרא\S*|מזכיר\S*|כולל\S*|מפרט\S*|מופיע\S*)\s+(?:על\s+)?)/;
/* 9.12: כמו hunter.fix_gaps — גם למשרות שכבר נשמרו. בלי כישורים רכים, בלי מיומנות שכתובה בקורות החיים, בעברית, בלי כפילויות.
   בדיקה: tests/test_gaps_fix.py (אותן דוגמאות) */
const SOFT_GAP=/interpersonal|communication skills|team ?player|self.?motivat|proactive|fast learner|quick learner|detail.?oriented|passion|can.?do|positive attitude|work ethic|problem.?solving|תקשורת בין.?אישית|יחסי אנוש|עבודת צוות|מוטיבציה|יוזמה|תודעת שירות|ראש גדול|יכולת למידה|למידה מהירה|יכולת ביטוי|מיומנויות תקשורת|כישורי תקשורת|תשוקה|פתרון בעיות|חשיבה יצירתית|עצמאות/i,
  GAP_GEN=/\b(experience|knowledge|years?|degree|background|understanding|familiarity|skills?|proven|hands[- ]on|professional|industry|domain|ability|working|strong|solid)\b/i,
  GAP_ADJ="(?:proven |hands[- ]on |professional |industry |practical |strong |solid |relevant |previous |prior )*",
  gAnd=x=>x.replace(/^[\s.,:;-]+|[\s.,:;-]+$/g,'').replace(/\s+and\s+/g,' ו-'),
  gRole=(x,p)=>{x=x.replace(/^[\s.,:;-]+|[\s.,:;-]+$/g,'');if(/^(?:a\s+)?(?:related|relevant|similar)\s+(?:role|position)$/i.test(x))return' בתפקיד דומה';return(String(p||'').toLowerCase()==='as'?' כ-':' ב-')+gAnd(x)},
  GAP_DEG=/^(?:a |an )?(bachelor'?s?|master'?s?|(?:b\.?sc|m\.?sc|b\.?a|m\.?a|ph\.?d)\.?)(?![a-z])(?:\s+degree)?\s*(?:in\s+)?(.*)$/i,
  GAP_HE=[[new RegExp("^(\\d+)\\+?\\s*(?:years?|yrs?)\\b(?:\\s+of)?\\s*"+GAP_ADJ+"(?:experience|background)?\\s*(in|with|as|of|on)?\\s*(?:an?\\s+)?(.*?)\\s*(?:experience|background)?$","i"),m=>(m[1]==='1'?'שנת ניסיון':`${m[1]}+ שנות ניסיון`)+(m[3].trim()?gRole(m[3],m[2]):'')],
    [/^(.+?)\s+domain knowledge$/i,m=>`ידע בתחום ${gAnd(m[1])}`],
    [new RegExp("^"+GAP_ADJ+"(?:experience|background)\\s+(in|with|as|of|on)\\s+(?:an?\\s+)?(.+)$","i"),m=>'ניסיון'+gRole(m[2],m[1])],
    [/^(?:knowledge|understanding|familiarity)\s+(?:of|in|with)\s+(.+)$/i,m=>`ידע ב-${gAnd(m[1])}`],
    [new RegExp("^"+GAP_ADJ+"(.+?)\\s+(?:experience|background)$","i"),m=>`ניסיון ב-${gAnd(m[1])}`],
    [/^(.+?)\s+(?:knowledge|skills?)$/i,m=>`ידע ב-${gAnd(m[1])}`]];
function gapHe(g){if(/[֐-׿]/.test(g))return g;let m=g.trim().match(GAP_DEG);
  if(m){let d=m[1].trim();d=/^bachelor/i.test(d)?'ראשון':/^master/i.test(d)?'שני':d;return`תואר ${d}`+(m[2].trim()?` ב-${gAnd(m[2])}`:'')}
  if(!GAP_GEN.test(g))return g;for(const[rx,fn]of GAP_HE){m=g.trim().match(rx);if(m)return fn(m)}return g}
function gapFix(gs){const cv=String((typeof prof==='function'&&prof().cv)||'').toLowerCase(),out=[];
  for(const g of gs){if(SOFT_GAP.test(g))continue;const t=g.match(/[A-Za-z][A-Za-z0-9+#.\-]{2,}/g)||[];
    if(cv&&t.length&&!/[֐-׿]/.test(g)&&!GAP_GEN.test(g)&&!/\d/.test(g)&&g.split(/\s+/).length<=3&&t.every(w=>cv.includes(w.toLowerCase().replace(/^[.\-,;:()]+|[.\-,;:()]+$/g,''))))continue;
    const h=gapHe(g);if(!out.some(x=>x.toLowerCase()===h.toLowerCase()))out.push(h)}return out}
function gapTxt(g){g=String(g||'').trim().replace(/\.$/,'');for(let k=0;k<3;k++){const n=g.replace(GAP_LEAD,'').trim();if(n===g)break;g=n}return g}
/* 28.12: שם המקור נקבע לפי הכתובת שהכפתור באמת פותח, לא לפי המקום שבו הסוכן מצא את המשרה */
function srcName(j){let h='';try{h=new URL(j.url).hostname}catch(e){}
  return /(^|\.)linkedin\.com$/.test(h)?'LinkedIn':/(^|\.)indeed\.com$/.test(h)?'Indeed':h==='t.me'?'Telegram':h&&/^(linkedin|indeed|google jobs|telegram|comeet|workday|smartrecruiters)$/i.test(j.src||'')?'אתר החברה':j.src||''}
function adAt(j){const n=srcName(j);return n==='אתר החברה'?' באתר החברה':/^(LinkedIn|Indeed|Telegram)$/.test(n)?` ב-${n}`:''}
/* 28.12: "עד שנתיים" / "0–2 שנים" מתקיים גם בלי ניסיון. תצוגה בלבד (הציון לא משתנה), ורק כשהסוכן קבע שהניסיון מתאים לרמה.
   TODO: להעביר ל-hunter.computed_fit אחרי calibrate, כשהכלי לא ידפיס שמות משרות ביומן הציבורי */
const ZERO_YRS=/(^|[^\d])0\s*(?:-|–|to|עד)\s*\d|\bup to (?:\d+|one|two|three) years?|עד (?:שנה|שנתיים|\d+ שנ)/i;
function zeroYrs(d){if(!d||d.level!=='ok'||!Array.isArray(d.req))return d||null;const req=d.req.map(r=>r[1]||!ZERO_YRS.test(r[0])?r:[r[0],1]);
  return Object.assign({},d,{req,gn:d.gn||req.every(r=>r[1])})}
function fromFeed(f){const o={};f.jobs.forEach((j,i)=>{let h=0;for(const ch of j.co)h=(h*31+ch.charCodeAt(0))>>>0;
  o[j.id]={co:j.co,ini:coIni(j.co),c:PALETTE[h%PALETTE.length],title:j.title,loc:j.loc,fit:j.fit,reasons:j.reasons||[],gaps:gapFix((j.gaps||[]).map(gapTxt).filter(Boolean)).filter(g=>!(j.dims&&j.dims.level==='ok'&&ZERO_YRS.test(g))),
    partial:!!j.partial,tags:j.tags||[],src:j.src,posted:j.posted_days,salary:j.salary||'',desc:String(j.desc||'').replace(/[*#_`>\\]/g,'').replace(/\s+/g,' ').trim(),url:j.url,logo:j.logo||'',site:j.site||'',letter:j.letter||null,brief:j.brief||null,prep:j.prep||null,tailor:j.tailor||null,about:j.about||null,lvl:j.level_gap||'',dims:zeroYrs(j.dims),check:j.check||null,closed_at:j.closed_at||null,warn:j.warn||'',deck:true}});return o}
let JOBS=CLOUDM?{}:FEEDD?fromFeed(FEEDD):DEMO_JOBS;
function feedWhen(){if(!FEEDD||!FEEDD.generated_at)return'';const d=new Date(FEEDD.generated_at),h=Math.round((Date.now()-d)/36e5);
  return h<1?'מהשעה האחרונה':h<24?`מלפני ${h===1?'שעה':h===2?'שעתיים':h+' שעות'}`:`מ-${d.toLocaleDateString('he-IL')}`}
let DECK=Object.keys(JOBS).filter(k=>JOBS[k].deck);
let FILTERED_OUT=REAL?((FEEDD&&FEEDD.stats&&FEEDD.stats.too_senior)||0):3;
function setFeed(f){FEEDD=f;JOBS=fromFeed(f);DECK=Object.keys(JOBS);FILTERED_OUT=(f.stats&&f.stats.too_senior)||0}

