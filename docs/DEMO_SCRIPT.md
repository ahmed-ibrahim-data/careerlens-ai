# Final demo script (5 to 7 minutes)

## Before you start (10 minutes earlier)
- Open the live URL and `/api/health` (wakes sleeping hosts). Keep a local copy running as backup (`docker compose up` or `python -m app.server`).
- Keep these files ready: `samples/cv_python_developer.pdf`, `samples/cv_marketing_manager.txt`, a wrong file (any `.png`).
- Open tabs: the app, `/api/docs`, `docs/screenshots/`, `outputs/confusion_matrix.png`.

## Flow
1. **Problem and value (45 s)**: job seekers cannot tell which jobs fit their CV; other tools need a pasted job description, CareerLens finds the jobs. Show **Why CareerLens** (comparison, business idea).
2. **Validation (45 s)**: upload the `.png`, show the clear error; upload an empty file; paste 3 words.
3. **Live analysis (90 s)**: upload `cv_python_developer.pdf`, show the progress steps, then **Overview**: field Python 93%, detected skills, CV health. Open **How to read these results**.
4. **Jobs (90 s)**: **Job matches**, filter by field, open a job, show score breakdown, matched and missing skills, save it, show **Saved jobs**.
5. **Job ad check (60 s)**: open **Job ad check**, paste a job description (for example a Python backend ad), show the match, the shared and missing skills and the key terms to add. Paste a marketing ad to show a low match.
6. **Skill gaps and CV health (45 s)**: priorities and fixes.
6. **Second CV (30 s)**: `cv_marketing_manager.txt` gives Marketing; the model separates fields.
7. **Phone view (20 s)**: resize the window or open on a phone.
8. **Under the hood (60 s)**: architecture diagram, `/api/docs`, Docker, tests, CI, the model numbers (macro-F1 0.694 vs 0.440 baseline).
9. **Limitations and next steps (30 s)**: trained on job postings not CVs, English, proxy evaluation; next: real CV evaluation, live job feeds, Arabic.

## If something fails
| Problem | Fallback |
|---|---|
| Live URL sleeping or slow | Switch to the local copy |
| Internet down | Local copy works offline (fonts fall back to system fonts) |
| Upload fails | Use **Use a sample CV** or paste text |
| Everything fails | Show `docs/screenshots/` and `outputs/confusion_matrix.png` |

## Likely questions
See [ML_REPORT.md](ML_REPORT.md) (section on questions). Every member should be able to explain any step.
