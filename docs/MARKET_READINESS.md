# Market readiness

## 1. Value proposition
**For** students, fresh graduates and early-career job seekers **who** do not know which jobs fit their CV, **CareerLens** is an AI web app **that** reads the CV, predicts the best job fields, ranks real job postings by match and shows exactly which skills are missing. **Unlike** CV scanners that need you to paste one job description at a time, CareerLens starts from your CV and finds the jobs for you, with every score explained and the model's test results published.

| Job to be done | What CareerLens gives | Evidence in the product |
|---|---|---|
| "Which jobs should I apply to?" | Top fields and 24 ranked postings | Overview and Job matches screens |
| "What am I missing?" | Missing skills per job and across matches | Job detail and Skill gaps |
| "Is my CV any good?" | CV health checklist with fixes | CV health screen |
| "Can I trust this?" | Plain-language explanation, public metrics, stated limits | "How to read these results", How it works, Why CareerLens |

## 2. Target users
Primary: university students and fresh graduates (the project's target group). Secondary: career advisors and university career centers, bootcamps, junior job seekers switching fields.

## 3. Competitor comparison
Information comes from public pages and reviews read in November 2026; prices change, so verify before quoting.

| | **CareerLens** | Jobscan | Teal | Resume Worded |
|---|---|---|---|---|
| Core idea | Start from the CV, find jobs and gaps | Match rate of a resume against one job description, ATS-oriented | Resume builder plus job tracker, keyword match for saved jobs | Resume score and targeted relevancy score |
| Needs a pasted job description | No | Yes | Yes (per saved job) | Yes (targeted scan) |
| Finds matching jobs for the user | Yes, from an indexed pool | No | No (tracks saved jobs) | No |
| Free tier | Fully free | Limited scans (reported 5 per month) | Free plan with tracker and builder | Limited free report |
| Paid plan (reported) | None yet | about $30 to $50 per month | about $29 per 30 days (other billing options exist) | about $49 per month |
| Line-by-line CV score and fixes | Yes (CV score) | Partly | Partly | Yes (core feature) |
| Learning links for missing skills | Yes (official guides) | No | No | No |
| Targeted check against a pasted job ad | Yes (Job ad check) | Yes (core feature) | Yes (per saved job) | Yes (targeted scan) |
| Method transparency | Open code, published metrics | Proprietary | Proprietary | Proprietary |
| Strengths | Discovery, explainability, privacy, cost | Mature ATS-focused tooling, integrations | Broad job-search toolkit | Detailed resume feedback |
| Weaknesses | Small job pool, English only, trained on postings not CVs, no ATS simulation, no CV builder | Price, match score is not a real ATS result | Advanced matching is paid | Detailed fixes are paid |

Sources: [Teal vs Resume Worded](https://www.tealhq.com/post/teal-vs-resume-worded), [Resume Worded review](https://www.tealhq.com/post/resume-worded-review), [Jobscan pricing overview](https://pitchmeai.com/blog/jobscan-pricing-plans), [Jobscan on G2](https://www.g2.com/products/jobscan), [Jobscan on Capterra](https://www.capterra.co.uk/software/1060858/jobscan), [Teal vs Jobscan](https://tealhq.com/post/teal-vs-jobscan). Some sources are vendor-written, so treat comparisons as indicative.

**Positioning:** we do not try to out-feature established tools. We are the free, transparent *discovery* step (what should I apply to?) that can feed those tools (how do I tailor my CV?).

## 4. Business and sustainability idea
This is a concept for the course, not a launched business; numbers marked *assumption* must be validated.

| Stream | Offer | Customer | Notes |
|---|---|---|---|
| Freemium | Free analysis and matches; premium adds live job feeds, alerts, CV history, Arabic and bilingual CV support | Students, graduates | Pricing hypothesis: low monthly fee suited to local purchasing power (*assumption*) |
| B2B2C | Career-center dashboard: cohort skill gaps, employer-demand view, bulk analysis | Universities, bootcamps | Annual license (*assumption*) |
| Partnerships | Clearly labeled partner job listings, employer branding | Employers, recruiters | Must stay separate from the ranking so results stay unbiased |
| API | Field prediction and skill extraction | Job boards, HR tools | Per-request pricing (*assumption*) |

**Cost structure (measured and assumed):** the model runs on CPU; measured about 220 MB RAM and 25 to 40 ms per analysis on one core, so one small instance can serve many users (hosting in the low single-digit to low double-digit dollars per month, *assumption*). No CVs are stored, which removes database, backup and most privacy-compliance cost. Main future costs: live job data, support, marketing.

**Why it can be sustainable:** low infrastructure cost; privacy by design; open and explainable method (trust with universities); a free tier that builds the user base; revenue from institutions that already pay for career services.

**Go-to-market:** pilot with one university career center, student communities and LinkedIn groups, demo days; collect feedback on accuracy with real CVs; publish improvements openly.

**Success metrics:** analyses completed, share of users who open a job detail, saved jobs per user, repeat visits, user-rated usefulness, accuracy on a labeled set of real CVs.

**Roadmap:** (1) evaluate on real CVs and fix domain shift; (2) live job feeds and larger pool; (3) Arabic and Egypt/MENA job data; (4) CV rewrite suggestions; (5) accounts and history (with consent); (6) institution dashboards.

**Risks and mitigations:** wrong or biased recommendations (explain scores, show limits, keep humans in the loop, test fairness across fields); data licensing of job postings (use licensed or partner feeds); competition (stay free, transparent, regional); privacy (no storage by default, clear consent if history is added).

## 5. Clearly stated limitations
1. The model learned from **job postings, not CVs**; its accuracy on real CVs is **not yet measured**.
2. **English only**; the skill lexicon covers mostly IT and business skills, so other fields get weaker skill analysis.
3. Jobs come from **13,842 postings (2020 to 2023) from one source**, not live listings.
4. Scores measure **relevance, not hiring probability**; there is **no ATS simulation**.
5. The ranking evaluation is a **proxy** (relevant = same job field), not human judgment.
6. Job fields overlap (for example JavaScript and Node.js), which limits accuracy (test macro-F1 0.694, not 1.0).
7. Scanned PDFs cannot be read; single-process in-memory server suits demos and light traffic.
8. Hyper-parameters were tuned lightly and the evaluation uses one fixed split.
These limitations are also shown to users in the app (*Why CareerLens* and *How it works*).
