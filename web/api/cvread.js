// findjob — קריאת קורות החיים בהעלאה (9.12): מה שאפשר לדעת מהם ממולא מראש במסך האישור, כדי לא לשאול שוב.
// האפליקציה שולחת את רשימות התשובות האפשריות של השאלון; מוחזרות רק תשובות מתוך הרשימות, וכל השאר ריק = "לא מצאנו".
// שום דבר לא נשמר כאן. ברירת מחדל: המפתח האישי של המשתמש, ואם אין — המשותף.
const SB = 'https://cavfthbkwosnwqdqkmap.supabase.co';
const PK = 'sb_publishable_kTXa--U7akPkHozrbkw0Xg_w4_u5iOH';
const LLM = require('./_llm');
const clean = v => String(v || '').trim().replace(/^GROQ_API_KEY=/, '').replace(/^["']|["']$/g, '').trim();
const ONE = ['exp', 'study', 'work', 'english', 'mgmt'], MANY = ['domains', 'army', 'locs'];

const PROMPT = (cv, opts) => `Read this CV and fill what it states. Use ONLY the allowed values, copied exactly. Leave a field empty ("" or [])
when the CV does not state it clearly. Do not guess.

Fields:
- domains (list, 1-2, main field first): ${JSON.stringify(opts.domains || [])}. If none fits, put the field's name in Hebrew in "domain_other".
- title: the current or most recent job title, copied from the CV (short, in the CV's language). Empty if none.
- exp (one): years of paid work in the field the person works in now: ${JSON.stringify(opts.exp || [])}. Military service does not count, unless it was a technical role in the same field.
- study (one): ${JSON.stringify(opts.study || [])}
- work (one): ${JSON.stringify(opts.work || [])}
- mgmt (one, only if the CV shows managing people): ${JSON.stringify(opts.mgmt || [])}
- army (list, Israeli service only): ${JSON.stringify(opts.army || [])}
- english (one, only if stated): ${JSON.stringify(opts.english || [])}
- locs (list, where the person lives, as region): ${JSON.stringify(opts.locs || [])}

Return JSON only: {"domains":[],"domain_other":"","title":"","exp":"","study":"","work":"","mgmt":"","army":[],"english":"","locs":[]}

CV:
${cv}`;

// רק ערכים מתוך הרשימות. כל השאר נזרק (גם המצאות של המודל)
function pick(d, opts) {
  const out = {};
  for (const k of ONE) if (typeof d[k] === 'string' && (opts[k] || []).includes(d[k])) out[k] = d[k];
  for (const k of MANY) {
    const v = (Array.isArray(d[k]) ? d[k] : []).filter(x => (opts[k] || []).includes(x));
    if (v.length) out[k] = [...new Set(v)].slice(0, k === 'domains' ? 2 : 4);
  }
  const t = String(d.title || '').replace(/\s+/g, ' ').trim();
  if (t && t.length <= 80) out.title = t;
  const o = String(d.domain_other || '').trim();
  if (o && o.length <= 40 && !out.domains) out.domain_other = o;
  return out;
}

async function handler(req, res) {
  if (req.method !== 'POST') return res.status(405).json({ error: 'method' });
  const { cv = '', opts = {}, token = '' } = req.body || {};
  const key = clean(process.env.GROQ_API_KEY);
  if (!key) return res.status(500).json({ error: 'no_key' });
  const text = String(cv).slice(0, 9000);
  if (text.trim().length < 80) return res.status(400).json({ error: 'short' });
  const u = await fetch(SB + '/auth/v1/user', { headers: { apikey: PK, Authorization: 'Bearer ' + token } });
  const ud = await u.json().catch(() => null);
  if (!u.ok || !ud || !ud.id) return res.status(401).json({ error: 'auth' });
  const pr = await fetch(`${SB}/rest/v1/profiles?select=state&user_id=eq.${ud.id}`, { headers: { apikey: PK, Authorization: 'Bearer ' + token } });
  const own = String((((await pr.json().catch(() => []))[0] || {}).state || {}).ai_key || '').trim();
  try {
    const raw = await LLM.complete(own, key, [{ role: 'user', content: PROMPT(text, opts) }], { temperature: 0, max_tokens: 400 });
    const d = JSON.parse((String(raw).match(/\{[\s\S]*\}/) || ['{}'])[0]);
    return res.status(200).json(pick(d, opts));
  } catch (e) { return res.status(200).json({}); }
}
module.exports = handler;
module.exports.pick = pick;   // לבדיקה (tests/test_cvread.py)
