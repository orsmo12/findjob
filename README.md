# findjob

**A team of AI agents that runs a job search end to end, matched to your level and field, and is only allowed to say true things.**

<p align="center"><a href="https://findjob-web.vercel.app/?demo"><img src="docs/demo.gif" width="680" alt="findjob in 19 seconds: an office of six agents scans job boards, shows why a job fits, prepares the application kit and tracks every application"></a></p>

<p align="center"><a href="https://findjob-web.vercel.app/?demo"><b>Try the demo</b></a> (no sign-up) · <a href="https://findjob-web.vercel.app">Open the app</a> · <a href="#the-agents">The agents</a> · <a href="#how-ranking-works">How ranking works</a> · <a href="#architecture">Architecture</a></p>

<sub>Animated demo with sample jobs and companies. The interface is in Hebrew.</sub>

findjob reads your CV and a short questionnaire, then a team of six agents searches jobs twice a day, ranks them against your CV, researches the companies you save, writes tailored cover letters, prepares you for interviews and suggests CV and LinkedIn improvements. Every generated sentence is checked against its source (your CV, the job ad, or a cited web page) before you see it, and nothing happens in your accounts without you: the agents draft, you approve and act.

Built by **Or Smolarchik** (B.Sc. Computer Science, HIT). Hebrew-first mobile web app · Python agents · free API tiers only.

**Live app:** https://findjob-web.vercel.app (sign in with Google). Demo with sample jobs, no sign-up: https://findjob-web.vercel.app/?demo

## What it does

- **Twice a day, new jobs that fit.** ~190 jobs per scan from LinkedIn, Indeed and company career boards, filtered by your level, field and region, then rated against your CV with reasons and gaps.
- **Save a job, get the work done.** A tailored cover letter, a company brief with sources, interview questions and real take-home tasks, and CV lines for that role.
- **Track every application.** Stages, a timeline, "what is the next step?", a reminder to ask "did you hear from X?", and paste a company email to have it classified (rejection, call, task, interview, offer).
- **A daily update.** Shai sums up the last 24 hours in three short lines.
- **Learns from you.** Skipping a job with a reason ("not my field", "missing requirement X") changes what the agents look for next.
- **The office.** A live view of the agents at work and what they hand to each other.

---

## The agents

| Agent | Role | What it actually does |
|---|---|---|
| **Yoav** (`strategist`) | Manager | Turns the CV + questionnaire into a search plan (roles, levels, regions, target companies). Runs a **weekly review**: reads real stats from past scans, retires search queries that stopped producing results, adds companies that keep producing good matches, and proposes new roles for you to approve. |
| **Doron** (`hunter`) | Job hunter | Collects ~190 jobs per scan from LinkedIn and Indeed (via JobSpy) and directly from company career boards (Greenhouse, Lever, Ashby, Comeet, Workday, SmartRecruiters). Discovers each company's board automatically, dedupes, filters by seniority, rates fit, and checks that saved jobs are still open. |
| **Gil** (`researcher`) | Company research | Searches public sources about a saved job's company and writes a brief where every fact carries its source link. |
| **Shai** (`assistant`) | Writer & chat | Writes a short cover letter per saved job; answers questions in the in-app chat and proposes actions (save, skip, add a note…) that run only after you confirm. |
| **Maya** (`coach`) | Interview coach | Interview questions from the ad, two real take-home assignments (with source and solution), and **skill cards** for gaps that keep appearing in jobs that fit you. |
| **Kobi** (`linkedin`) | CV & LinkedIn | Weekly post ideas and comment drafts, LinkedIn profile fixes from your PDF export, and CV lines backed by your public GitHub repos (read-only). |

## How ranking works

1. **No title-only guesses.** If the full ad can't be read (LinkedIn rate-limits cloud IPs), the job is retried next scan instead of being rated on its title.
2. **LLM extraction, code scoring.** The model turns the ad into structured JSON: every *core* requirement (met / not met by the CV), how many *nice-to-have* items are missing, required years, wrong field. The score is then computed in code — `1 + 4 × (core met / core total)`, minus at most 0.3 for missing nice-to-haves — so rankings stay stable across runs and across models.
3. **Seniority is enforced in code**, from the required years the model read and a regex over the ad (that ignores things like "for over 50 years, organizations have trusted…").
4. **Rejected jobs are remembered**, so the AI budget goes to new jobs every scan.

## Grounding ("only true things")

- A **reason** a job fits must name only things written in the CV; a **gap** must appear in the ad.
- **Cover letters**: every name and number is checked against CV + ad + job title; anything unsupported triggers a rewrite, then removal.
- **Company briefs**: each fact is tied to a numbered source; facts without a source are dropped.
- **CV suggestions** may use only facts found in that repo's files.
- **Learning links** come only from real search results on known sites.
- A test (`tests/test_no_account_actions.py`) fails if any code tries to act in a user's account (post, apply, write to GitHub…).

## Architecture

```
            GitHub Actions (cron)                         Vercel
 ┌──────────────────────────────────────┐   ┌──────────────────────────────┐
 │ nightly.yml  every 12h               │   │ web/index.html  (mobile PWA)  │
 │   re-rate → plan → career boards →   │   │ api/chat.js     chat + actions│
 │   search → rate → still-open check → │   │ api/addjob.js   add by link   │
 │   LinkedIn → weekly meeting          │   │ api/domain.js   field kit     │
 │ letters.yml  every 2h                │   └──────────────┬───────────────┘
 │   letters, briefs, prep, skills, CV  │                  │
 └──────────────────┬───────────────────┘                  │
                    │        Supabase (Postgres + Auth, Row-Level Security)
                    └──────► profiles · jobs · runs (messages, work log, agent memory) ◄┘
```

- **LLM router** (`agent_core/llm_router.py`): discovers the models available on Groq at runtime, routes by task tier, waits out per-minute limits, backs off on daily limits and defers work to the next run — the whole system runs on free tiers.
- **Field kits**: software and mechanical engineering are built in; for any other field, Yoav builds a kit (roles → job-ad titles, Hebrew search phrases, tools) from the CV.
- **Activity log**: every agent writes what it is doing and what it hands to whom; the app shows it live in "the office".

## Tech stack

| Layer | Tools |
|---|---|
| Agents | Python 3, httpx, LangGraph (letter editor loop), JobSpy |
| AI | Groq (free tier) through a router with model discovery and limits; users may add their own Gemini, Claude or OpenAI key for the chat |
| App | Vanilla JS + CSS, built into one HTML file; PWA with Web Push |
| Server | Vercel serverless functions (Node) |
| Data | Supabase: Postgres, Auth (Google / email), Row-Level Security |
| Runs | GitHub Actions on a schedule, plus developer tools (end-to-end test, shadow run, calibration, health) |
| Tests | 223 tests without keys (`python tests/run_all.py`), Playwright for screenshots and the end-to-end check |

## Repository layout

```
agent_core/            Python agents and shared code
  agents/              hunter, ats (career boards), live (still open?), letters, research,
                       prep, tasks, growth (skills + CV), linkedin_coach, meeting
  llm_router.py        model discovery, limits, retries
  profile.py           search plan, field kits, target companies
  cloud_store.py       Supabase REST
scripts/               nightly.py, assistant_job.py (entry points for Actions)
prototype/src/         the app source (built into one HTML file by build.py)
web/                   deployed app + Vercel serverless functions
tests/                 223 tests: python tests/run_all.py
```

## Running

```bash
pip install python-jobspy groq httpx python-dotenv ddgs
python tests/run_all.py                     # tests, no keys needed
GROQ_API_KEY=… SUPABASE_URL=… SUPABASE_SERVICE_KEY=… python scripts/nightly.py
```

Build the app: `cd prototype/src && python build.py --cloud <SUPABASE_URL> <PUBLISHABLE_KEY> ../../web/index.html`.

---

## License

Copyright © 2026 Or Smolarchik. All rights reserved. The code is published for viewing only. See [LICENSE](LICENSE).
