# Deployment guide

CareerLens needs **no database, no GPU and no secrets**. Uploaded files are processed in memory and never stored. The running app needs only **numpy and pypdf** plus the exported model files in `outputs/` (`model_lite.npz`, `job_index_lite.npz`, `job_meta.json`, about 19 MB).

## 0. Put the code on GitHub
```bash
git init && git add . && git commit -m "feat: initial CareerLens AI"
git branch -M main && git remote add origin https://github.com/<user>/careerlens-ai.git && git push -u origin main
```
`data/*.parquet` is git-ignored. The exported model files are small and are committed.

## 1. Deploy on Vercel (recommended)
`vercel.json` serves `ui/` as the website and sends `/api/health`, `/api/version`, `/api/analyze`, `/api/match`, `/api/docs` and `/api/openapi.json` to the Python function `api/index.py`.

1. Go to https://vercel.com, sign up with GitHub, then **Add New > Project** and import `careerlens-ai`.
2. **Framework Preset = Other**, Root Directory = `./`. Leave Build Command, Output Directory and Install Command empty (they come from `vercel.json`). No environment variables are required.
3. Click **Deploy** and wait one or two minutes.
4. Open `https://<project>.vercel.app/api/health`. It must show `{"ok": true, "status": "ready", ...}`.
5. Open the home page and choose **Use a sample CV** to check the whole flow. Put the URL in `README.md`.
6. Later changes: push to `main`; Vercel redeploys. Logs: project > **Deployments** > the deployment > **Logs**.

**Check before you deploy** (no Vercel account needed):
```bash
python tools/check_vercel_bundle.py
```
It builds the exact file set Vercel would upload (applying `.vercelignore`), checks that every needed file and route is present, estimates the size (about 91 MB of the 250 MB limit) and runs the API from that bundle with scikit-learn, scipy, joblib and pandas blocked.

**Good to know on Vercel**
- Uploads are limited to 4 MB (Vercel's request limit is 4.5 MB).
- The first request after idle time is a little slower (cold start).
- The rate limit (30 analyses per minute per IP) is counted per running instance, so it is a soft limit on serverless.

| Problem | Fix |
|---|---|
| `/api/health` is 404 | `vercel.json` is not at the repository root, or Root Directory is wrong |
| `/api/health` shows `FUNCTION_INVOCATION_FAILED` / HTTP 500 | Open the function logs. Check that `requirements.txt` is at the root and `outputs/model_lite.npz`, `job_index_lite.npz`, `job_meta.json` are committed |
| Build says a module is missing | Keep `.python-version` = 3.12 and `requirements.txt` = numpy + pypdf |
| The website loads but shows the red banner | Read the banner; it names the cause (section 4) |

## 2. Run with Docker (any container host, or locally)
```bash
docker compose up --build        # http://localhost:8000
curl http://localhost:8000/api/health
```
The image installs only `requirements.txt` and runs as a non-root user with a health check. Any platform that runs a Dockerfile (Render, Railway, Fly.io, a VPS) works: set the platform port to `PORT` and the health check to `/api/health`. Behind a proxy set `TRUST_PROXY=1`.

## 3. Run without Docker
```bash
python -m venv venv && source venv/bin/activate     # Windows: venv\Scripts\activate
pip install -r requirements.txt
python -m app.server                                 # http://localhost:8000
```

## 4. If the website cannot reach the API
The page shows a red banner that names the cause:
| Banner says | Meaning | Fix |
|---|---|---|
| "You opened the page as a file" | `index.html` was double-clicked | Run `python -m app.server` and open http://localhost:8000 |
| "This website has no analysis API (HTTP 404)" | The page is on a static host without `/api` | Deploy the whole repo on Vercel, or set the API address in `ui/assets/config.js` |
| "The analysis service returned an error (HTTP 5xx)" | The function failed or is starting | Wait a minute and retry; read the logs |
| "Cannot connect to the analysis service" | Wrong address, stopped server or no internet | Start the server and check `config.js` |

To host the website separately from the API, set `window.CAREERLENS_API = "https://your-api.example.com";` in `ui/assets/config.js` and add that address to `connect-src` in `vercel.json`. CORS is enabled on the API (`CORS_ORIGINS`, default `*`).

## 5. Configuration
| Variable | Default | Meaning |
|---|---|---|
| `PORT` / `HOST` | 8000 / 0.0.0.0 | Used by the Docker and local server |
| `TRUST_PROXY` | 0 | Set to `1` behind a proxy so the rate limit uses the real client IP |
| `CORS_ORIGINS` | `*` | Allowed website origins, comma-separated |
| `MAX_UPLOAD_MB`, `RATE_LIMIT`, `RATE_WINDOW` | see `app/config.py` | Limits |

## 6. Updating the model
Retrain (`ml/train_evaluate.py`), rebuild the index (`ml/build_job_index.py`), export (`ml/export_lite.py`), run `python -m unittest discover -s tests` and commit `outputs/`. `tests/test_lite_equivalence.py` proves the exported model gives the same answers as the trained scikit-learn model.

## 7. Pre-demo checklist
Open the live URL and `/api/health`; analyze `samples/cv_python_developer.pdf`; check Job ad check and CV score; keep a local copy running (`python -m app.server`) as a fallback.
