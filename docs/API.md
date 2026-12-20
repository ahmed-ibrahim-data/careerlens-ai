# API documentation

Base URL: `http://localhost:8000` (or your deployed URL). All responses are JSON unless noted. Machine-readable spec: [`openapi.json`](openapi.json) (also served at `/api/openapi.json`; human-readable page at `/api/docs`).

## Endpoints
| Method | Path | Purpose |
|---|---|---|
| GET | `/api/health` | Liveness check (use it as the platform health check) |
| GET | `/api/version` | API version |
| POST | `/api/analyze` | Analyze a CV |
| GET | `/api/docs`, `/api/openapi.json` | Documentation |
| GET | `/` | The web UI |

## `GET /api/health`
```json
{"ok": true, "status": "ready", "version": "1.2.0", "jobs_indexed": 13842}
```

## `POST /api/analyze`
Send **one** of:
- **A file**: raw bytes as the body and the header `X-Filename: cv.pdf` (extension decides the parser: `pdf`, `docx`, `txt`). Max 4 MB.
- **Text**: `Content-Type: application/json` and body `{"text": "..."}` (at least 50 words).

Limits: 30 analyses per minute per IP.

```bash
curl -X POST http://localhost:8000/api/analyze -H "X-Filename: cv.pdf" --data-binary @samples/cv_python_developer.pdf
curl -X POST http://localhost:8000/api/analyze -H "Content-Type: application/json" -d '{"text": "<your CV text>"}'
```
```python
import requests
r = requests.post("http://localhost:8000/api/analyze", data=open("cv.pdf", "rb"), headers={"X-Filename": "cv.pdf"})
print(r.json()["fields"][0])
```

### Response (real output, trimmed)
```json
{
  "fields": [
    {
      "name": "Python",
      "prob": 0.9345
    },
    {
      "name": "Golang",
      "prob": 0.0127
    },
    {
      "name": "Node.js",
      "prob": 0.0105
    }
  ],
  "skills": [
    "agile",
    "aws",
    "ci/cd",
    "django",
    "docker",
    "etl",
    "flask",
    "git",
    "jenkins",
    "machine learning",
    "networking",
    "pandas",
    "python",
    "redis",
    "rest api",
    "sql"
  ],
  "jobs": [
    {
      "id": 8180,
      "title": "Middle/Senior Python Developer",
      "company": "A-listware",
      "field": "Python",
      "exp": "3y",
      "snippet": "Required experience and skills: 3+ years experience with Python 3; Familiarity w...",
      "score": 34,
      "text_sim": 25,
      "skill_sim": 53,
      "matched": [
        "aws",
        "ci/cd",
        "django",
        "docker",
        "flask",
        "python",
        "redis",
        "rest api",
        "sql"
      ],
      "missing": [
        "jira"
      ],
      "coverage": 90
    }
  ],
  "gaps": [
    {
      "skill": "linux",
      "jobs": 7,
      "pct": 29
    },
    {
      "skill": "kubernetes",
      "jobs": 7,
      "pct": 29
    }
  ],
  "health": {
    "score": 89,
    "items": [
      {
        "name": "Email address",
        "ok": true,
        "tip": "Add a professional email address at the top."
      },
      {
        "name": "Phone number",
        "ok": true,
        "tip": "Add a phone number recruiters can call."
      }
    ],
    "words": 132
  },
  "years_detected": 4,
  "words": 132
}
```

| Field | Meaning |
|---|---|
| `fields` | Top 5 predicted job fields; `prob` is the model probability (sums to 1 over all fields) |
| `skills` | Skills found in the CV (from the lexicon) |
| `jobs` | Top 24 postings. `score` = hybrid relevance 0 to 100 (70% text cosine + 30% skill Jaccard); `text_sim`, `skill_sim` are its parts; `coverage` = % of the job's skills found in the CV (`null` if the job lists none) |
| `gaps` | Skills missing most often across the returned jobs (`pct` = share of jobs) |
| `health` | CV checklist: `score` 0 to 100 and one item per check |
| `years_detected` | Largest "N years" found in the CV, or `null` |

### Errors
Errors return `{"error": "<message for the user>"}`.
| Status | When |
|---|---|
| 400 | Wrong file type, empty or unreadable file, over 4 MB, fewer than 50 words, invalid JSON |
| 404 | Unknown path |
| 429 | Rate limit exceeded |
| 500 | Unexpected failure (details are logged server-side, not returned) |

## Logging
Every request writes one JSON line to stdout: `{"t": ..., "ip": ..., "m": "POST", "p": "/api/analyze", "s": 200, "ms": 31}`. CV content is never logged.


## `POST /api/match` (job ad check)
Compares one CV with one pasted job description.
```bash
curl -X POST http://localhost:8000/api/match -H "Content-Type: application/json" \
  -d '{"cv_text": "<CV text, at least 50 words>", "job_text": "<job ad, at least 30 words>"}'
```
Response fields: `score`, `text_sim`, `skill_sim`, `coverage`, `skills_matched`, `skills_missing`, `keywords_matched`, `keywords_missing`, `advice`. The CV text can be taken from the `cv_text` field of the `/api/analyze` response. Errors: 400 (text too short), 429 (rate limit).

## CORS and hosting the website separately
The API sends `Access-Control-Allow-Origin` (default `*`; set `CORS_ORIGINS` to a comma-separated list to restrict it) and answers `OPTIONS` preflight requests, so the website can live on another host (for example Vercel) and call the API on Render. Put the API address in `ui/assets/config.js`.
