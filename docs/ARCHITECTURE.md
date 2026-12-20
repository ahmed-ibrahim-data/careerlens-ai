# Architecture

## Overview
CareerLens is a small, dependency-light web service: a single-page UI talks to a JSON API; the API runs a pre-trained scikit-learn pipeline and a pre-built job index fully in memory. There is no database and nothing is stored.

```mermaid
flowchart LR
  U[User browser<br/>ui/index.html + assets] -- "POST /api/analyze<br/>file or text" --> S[app/service.py<br/>validation + rate limit<br/>via api/index.py on Vercel<br/>or app/server.py in Docker]
  S --> E[app/extract.py<br/>PDF / DOCX / TXT to text]
  E --> A[app/analyzer.py]
  A --> M[(outputs/cv_classifier.joblib<br/>TF-IDF + SGD logistic)]
  A --> J[(outputs/job_index.joblib<br/>13,842 jobs + TF-IDF vectors)]
  A --> K[ml/skills.py<br/>skill lexicon]
  A -- "fields, jobs, gaps, health" --> S -- JSON --> U
```

## Components
| Component | File | Responsibility |
|---|---|---|
| UI | `ui/index.html`, `ui/assets/styles.css`, `ui/assets/app.js` | Home, upload, results dashboard, job detail, how it works, FAQ, privacy. Client-side validation, hash routing, saved jobs (localStorage). Always uses the real API; shows an error if it is unreachable |
| Service layer | `app/service.py`, `app/config.py`, `app/security.py` | Transport-independent logic: validation, size limit (4 MB), rate limit (30/min/IP), security headers, model loaded once per process |
| Vercel entry | `api/index.py` | WSGI function used on Vercel; `vercel.json` rewrites `/api/*` to it |
| HTTP server | `app/server.py` | Local and Docker server: static UI, routes, JSON logs, `/api/docs`, graceful shutdown |
| Extraction | `app/extract.py` | Validates upload and extracts text (pypdf for PDF, zip+XML for DOCX); raises `UserError` with friendly messages |
| Analyzer | `app/analyzer.py` | Field prediction, skill extraction, hybrid job ranking, skill gaps, CV health |
| Text cleaning | `ml/textproc.py` | Stateless cleaning shared with training (a test keeps it identical to `train_evaluate.py`) |
| Skill lexicon | `ml/skills.py` | Hand-written skill to alias dictionary (about 180 aliases) |
| Training | `ml/train_evaluate.py` | Cleaning, company-grouped split, baselines, model selection, evaluation, leakage experiment, retrieval evaluation |
| Index builder | `ml/build_job_index.py` | Samples up to 350 postings per field, vectorizes with the trained TF-IDF |

## Request flow (`POST /api/analyze`)
1. Rate-limit and size checks. 2. File to text (or JSON text). 3. Clean text; reject if under 50 words.
4. `predict_proba` gives the 41 field probabilities (top 5 returned). 5. Extract skills with the lexicon.
6. Score all indexed jobs: `score = 0.7 * cosine(TF-IDF) + 0.3 * Jaccard(skills)` (the 0.3 weight was tuned on a validation set).
7. Take the top 24 distinct jobs; compute matched and missing skills and coverage. 8. Aggregate the most frequent missing skills. 9. Run the CV health checklist. Typical latency: 25 to 40 ms; memory about 220 MB.

## Machine learning design
- **Data**: 141,886 real English job postings, 41 fields (4 fields with one posting each removed).
- **Split**: stratified and grouped by company (72 / 14 / 14), so reposts by one company never appear in train and test.
- **Features**: TF-IDF unigrams (25,207 terms) fitted on the training set only.
- **Models compared on validation**: majority baseline, keyword-overlap baseline, ComplementNB, LinearSVC, SGD logistic regression (chosen).
- **Test (one-time)**: accuracy 0.795, macro-F1 0.694 (95% CI 0.685 to 0.704), top-3 0.935.
- **Ranking**: hybrid cosine + skills; P@5 0.575 vs 0.316 for keyword overlap (proxy evaluation).
Full details: [ML_REPORT.md](ML_REPORT.md).

## Design decisions
- **Standard-library server** instead of a framework: zero extra dependencies, small image, easy to read; the API contract is described in OpenAPI so a FastAPI port is straightforward.
- **No database**: privacy by design and trivial deployment. Saved jobs live in the browser.
- **Pinned dependencies**: pickled models are only guaranteed to load with the library versions used for training.
- **Separate runtime and training requirements**: the web image does not need pandas or matplotlib (enforced by a test).

## Security and privacy
Uploads are processed in memory and discarded; request size and rate are limited; responses carry `X-Content-Type-Options`, `X-Frame-Options`, `Referrer-Policy` and a Content-Security-Policy; the container runs as a non-root user; all user-derived text is HTML-escaped in the UI.

## Known technical limitations
The server is single-process and in-memory (fine for a demo and light traffic; for scale, run several replicas behind a load balancer). The rate limiter is per process. A leading dot is dropped by the cleaner, so `.NET` is not detected as a skill.


## Version 1.1 additions
- **Job ad check** (`POST /api/match`): the CV and one pasted job description are vectorized with the trained TF-IDF and compared with the same hybrid score (70% cosine, 30% skill overlap). The response also lists the ad's highest-weight terms that the CV uses or lacks.
- **Hosting modes**: the page works (1) served by the CareerLens server, (2) as a static site that calls an API set in `ui/assets/config.js`, (3) opened as a file or from a static dev server while the API runs on `localhost:8000` (auto-discovery). The API enables CORS and answers preflight requests.
- **Diagnostics**: the UI probes `/api/health`, and the banner states whether the API is missing (HTTP 404), failing (HTTP 5xx) or unreachable.
- **Proxy awareness**: with `TRUST_PROXY=1` the rate limiter uses `X-Forwarded-For`, so users behind a proxy are not counted together.
- **Two transports, one logic**: `app/service.py` holds the API logic; `app/server.py` (local and Docker) and `api/index.py` (Vercel) are thin adapters.

- **Numpy-only runtime**: the trained TF-IDF + logistic-regression model and the job index are exported by `ml/export_lite.py` (vocabulary, idf, weights, CSR matrix). `app/analyzer.py` re-implements the transform and prediction with numpy, so the deployed bundle needs no scikit-learn or scipy (about 74 MB of libraries instead of about 265 MB). `tests/test_lite_equivalence.py` compares it with scikit-learn: identical predicted field on 1,978 of 1,978 texts, probabilities within 4e-7.
- **CV score** (`app/cvscore.py`): transparent rules, not a model. Impact (share of lines with numbers and action verbs), Structure (contact details, sections, length), Skills (detected skills) and Style (weak phrases, first-person pronouns, very long sentences). It returns the exact lines to fix.
- **Learning links** (`app/resources.py`) map 71 skills to official documentation. **Experience fit** compares the years in the CV with each job's required level.
