# Requirements checklist (final evaluation)

Status key: **Done** = implemented and verified here · **Your action** = must be done by the team on your accounts/machines.

## 1. UI/UX
| Requirement | Status | Evidence |
|---|---|---|
| Clear user flow | Done | Progress stepper (Upload, Analyze, Results), side menu for results, 12 screens: `docs/screenshots/` |
| Consistent design | Done | Shared design tokens, components, light and dark themes (`ui/index.html`) |
| Usability and responsiveness | Done | Keyboard focus, skip link, 44 px targets; browser test checks no horizontal scroll at 390 px; mobile screenshots 14 to 16 |
| Input validation and error handling | Done | Client checks (type, size, empty, 50 words) and server checks with friendly messages; 22 automated tests; screenshots 02 and 13 |
| User-facing explanation of results | Done | "How to read these results" panel, score breakdown, How it works, Why CareerLens |

## 2. Deployment
| Requirement | Status | Evidence |
|---|---|---|
| Live working URL | **Your action** | Not deployed from here (no hosting account or network). Follow `docs/DEPLOYMENT.md` (about 15 minutes on Render), then write the URL in `README.md` |
| Stable backend or API | Done (verify after deploy) | Validation, rate limit, size limit, security headers, health check, JSON logs, graceful shutdown, 12 tests |
| Reproducible setup | Done (Docker build: **Your action** to run once) | Pinned `requirements*.txt`, `Dockerfile`, `docker-compose.yml`, `render.yaml`, CI. The image's file set and health check were verified without Docker; run `docker compose up --build` once to confirm on your machine |

## 3. Market readiness
| Requirement | Status | Evidence |
|---|---|---|
| Value proposition | Done | `docs/MARKET_READINESS.md` section 1; app screen *Why CareerLens* |
| Competitor comparison | Done | Section 3 with sources (Jobscan, Teal, Resume Worded); same table in the app |
| Business or sustainability idea | Done | Section 4; app screen |
| Clearly stated limitations | Done | Section 5; README; app screens |

## 4. GitHub and documentation
| Requirement | Status | Evidence |
|---|---|---|
| README (install, run, screenshots) | Done | `README.md` |
| Organized, readable code | Done | `app/`, `ml/`, `ui/`, `tests/`, `tools/`; docstrings; Makefile |
| Project documentation | Done | `docs/ARCHITECTURE.md`, `USER_GUIDE.md`, `API.md` + `openapi.json` |
| Regular commits from all team members | **Your action** | Cannot be created for you: commits must be real. Use `docs/GIT_WORKFLOW.md` (roles, open tasks, branch and review rules) and check `git shortlog -sn` |

## 5. Final demo
| Requirement | Status | Evidence |
|---|---|---|
| Working live demo | Done locally, **Your action** for the public URL | Works with `docker compose up` or `python -m app.server`; `docs/DEMO_SCRIPT.md` has the flow and fallbacks |

## Verification performed
22 unit and API tests pass; a 17-check browser test passes (upload, validation, results, filters, detail, save, all screens, mobile overflow, no JavaScript errors); PDF, DOCX and TXT give identical results; the web app imports without pandas or matplotlib.


## Update (version 1.1): connection fix and new feature
- **Fixed "could not reach the analysis service"**: the website now works when served by the CareerLens server, as a static site with the API address in `ui/assets/config.js`, opened as a file, or from a dev server while the API runs on port 8000. The banner names the exact cause. Tested in a real browser in four hosting modes plus the failure modes.
- **API**: CORS and preflight, `POST /api/match`, proxy-aware rate limit; 22 tests pass (including the Vercel entry).
- **New feature**: *Job ad check* (match a pasted job description), as on Jobscan-style tools; the example report card replaced the sample CV on the home page.
- **Still on you**: the public URL (deploy on Vercel, see DEPLOYMENT.md) and the team's commits.

## Update (Vercel-ready runtime)
- The API now runs on numpy and pypdf only (bundle about 93 MB), so it fits Vercel's function limit. The numpy runtime was checked against the trained scikit-learn model: same predicted field on 1,978 of 1,978 texts.
- 25 tests pass, including the Vercel entry (docs, health, analyze, match, CORS) and a check that scikit-learn, scipy and joblib are not needed at run time.
- A Vercel-style emulator (same `vercel.json` rewrites, heavy libraries blocked) served the real website and API correctly. The real deployment is still your action.

## Update (version 1.2): professional features and cleanup
- Added: CV score with line-level fixes, learning plan with official links, experience fit, CSV export, dark mode toggle. 33 tests pass.
- `tools/check_vercel_bundle.py` checks the exact Vercel upload (33 files, about 91 MB with libraries) and smoke-tests the API from it.
- Removed: `render.yaml`, `ml/predict_cv.py` (the web app replaces it) and the study files.
