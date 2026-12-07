// findjob — קיצור קורות חיים לעמוד אחד: ה-AI מחזיר רק מספרי שורות להוריד (הכי פחות חשובות למשרה).
// האפליקציה מורידה את השורות בעצמה ומראה אותן לפני השמירה, כך שאי אפשר להוסיף או לשנות מילה. שום דבר לא נשמר כאן.
const SB = 'https://cavfthbkwosnwqdqkmap.supabase.co';
const PK = 'sb_publishable_kTXa--U7akPkHozrbkw0Xg_w4_u5iOH';
const LLM = require('./_llm');
const clean = v => String(v || '').trim().replace(/^GROQ_API_KEY=/, '').replace(/^["']|["']$/g, '').trim();

const PROMPT = (numbered, over, job) => `A CV is about ${over} printed lines too long to fit on one page.
Job: ${job.title} at ${job.co}.
Job ad (excerpt): ${job.ad}

Below are the CV's bullet points and paragraphs, numbered. Choose the fewest lines to remove so the CV fits on one page:
remove the lines least relevant to this job (duplicates, generic soft skills, unrelated old details first). Long lines free more space.
Never remove the only line that proves a requirement of the job ad.
Return JSON only: {"drop": [line numbers]}

${numbered}`;

module.exports = async (req, res) => {
  if (req.method !== 'POST') return res.status(405).json({ error: 'method' });
  const { lines = [], over = 3, job = {}, token = '' } = req.body || {};
  const key = clean(process.env.GROQ_API_KEY);
  if (!key) return res.status(500).json({ error: 'no_key' });
  if (!Array.isArray(lines) || lines.length < 2 || lines.length > 120) return res.status(400).json({ error: 'lines' });
  const u = await fetch(SB + '/auth/v1/user', { headers: { apikey: PK, Authorization: 'Bearer ' + token } });
  const ud = await u.json().catch(() => null);
  if (!u.ok || !ud || !ud.id) return res.status(401).json({ error: 'auth' });
  const pr = await fetch(`${SB}/rest/v1/profiles?select=state&user_id=eq.${ud.id}`, { headers: { apikey: PK, Authorization: 'Bearer ' + token } });
  const own = String((((await pr.json().catch(() => []))[0] || {}).state || {}).ai_key || '').trim();
  const numbered = lines.map((l, i) => `${i}: ${String(l).slice(0, 300)}`).join('\n');
  const j = { title: String(job.title || '').slice(0, 120), co: String(job.co || '').slice(0, 80), ad: String(job.ad || '').slice(0, 1500) };
  try {
    const raw = await LLM.complete(own, key, [{ role: 'user', content: PROMPT(numbered, Math.max(1, Math.min(60, +over || 3)), j) }], { temperature: 0, max_tokens: 300 });
    const d = JSON.parse((String(raw).match(/\{[\s\S]*\}/) || ['{}'])[0]);
    return res.status(200).json({ drop: Array.isArray(d.drop) ? d.drop.map(Number) : [] });
  } catch (e) { return res.status(200).json({ drop: [] }); }
};
