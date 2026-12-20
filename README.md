# CareerLens AI

Upload a CV and see which jobs it fits. CareerLens reads a CV (PDF, DOCX or plain text), predicts the job field, ranks matching openings from a fixed index of 13,842 postings, lists the skills you have against the ones you are missing, scores the CV, and matches a pasted job ad. No sign-up, and uploads are processed in memory and never stored.

**Live demo:** https://careerlens-ai-lilac.vercel.app (Vercel, Python function plus static site, same repo)

![Results overview](docs/screenshots/05_results_overview.png)

## My part

This was a five-person team project. I did the machine learning: the training and evaluation pipeline (`ml/train_evaluate.py`), the skill lexicon (`ml/skills.py`), the job index build (`ml/build_job_index.py`), the export to the numpy format the app loads, and the evaluation write-up (`docs/ML_REPORT.md`, in Arabic). The web app, the API, the UI and the deployment docs are the team's work.

## The model

- Task: 41-way classification of job ads into job fields, plus ranking of ads for a CV.
- Data: 141,897 English job postings from 2020 to 2023, about 10,900 companies. After cleaning and de-duplication, 141,886 ads in 41 classes, the largest class 118 times the smallest.
- Split: stratified and grouped by company, 101,260 train / 20,272 validation / 20,354 test, so no company appears in two splits.
- Model: TF-IDF (unigrams, sublinear tf, min_df 5, max_df 0.8) with SGD logistic regression, chosen on validation macro-F1 against ComplementNB and LinearSVC, with majority-class and keyword-overlap baselines.
- Test results: accuracy 79.5%, macro-F1 0.694 (95% CI 0.685 to 0.704), weighted-F1 0.794, top-3 accuracy 93.5%. The keyword-overlap baseline gets 50.0% accuracy and 0.440 macro-F1.
- Ranking: a hybrid of TF-IDF cosine and skill overlap. On 1,500 queries it reaches P@1 0.602, against 0.381 for keyword overlap and 4.8% for random ranking.
- Leakage check: the same model on a random split scores 0.709 macro-F1 but 5.9% of test ads have a near-duplicate in train; the company-grouped split scores 0.694 with 0.6%. The grouped split is the one used.

Full numbers and the reasoning: `docs/ML_REPORT.md`, plus `outputs/metrics.json`, `outputs/classification_report.csv` and the two plots.

## What is what

- `app/`, `api/`, `ui/`: the application. A service layer, a standard-library HTTP server for local and Docker use, a WSGI entry for Vercel, and a static single-page front end.
- `ml/`: training, evaluation, index building, the skill lexicon, and the export to the light numpy format.
- `outputs/`: the trained artifacts the app actually loads, `model_lite.npz`, `job_index_lite.npz` and `job_meta.json`, about 19 MB in total. The two scikit-learn files (`cv_classifier.joblib`, `job_index.joblib`) are training intermediates and are not in the repo: they need the training dataset, which is not redistributed here, and they would be 15 MB of dead weight. `ml/` rebuilds them from the dataset.
- `docs/`: architecture, API, deployment, user guide, ML report, market readiness, demo script.
- `tests/`, `tools/`: 33 unit and API tests, and a browser end-to-end check that also captures the screenshots.

## Run it locally

Python 3.12 was used here. The runtime needs only numpy and pypdf.

```bash
python -m venv venv && source venv/bin/activate     # Windows: venv\Scripts\activate
pip install -r requirements.txt
python -m app.server                                 # http://localhost:8000
```

Or with Docker: `docker compose up --build`.

The model files in `outputs/` are committed, so nothing has to be trained to run it.

## Tests

```bash
python -m unittest discover -s tests -v
```

## Deploy

Vercel is the intended target: `vercel.json` serves `ui/` as the site and `api/index.py` as the function, with the model files listed in `includeFiles`. Import the repo, keep the framework preset on "Other", deploy, then open `/api/health`. Docker and any container host work too. Details in `docs/DEPLOYMENT.md`.

## Limits

- The model learned from job ads, not from CVs, and its accuracy on real CVs has not been measured.
- English CVs work best. The skill list is mostly IT and business. Scanned PDFs are not supported.
- Job openings come from a fixed collection, not a live feed, and match strength measures relevance, not the chance of being hired.
- The 41 fields overlap (JavaScript against Node.js, QA against QA Automation), and most of the remaining errors come from those pairs.

## Screenshots

| Home | Results | Job ad check |
|---|---|---|
| ![](docs/screenshots/01_home.png) | ![](docs/screenshots/05_results_overview.png) | ![](docs/screenshots/11_job_ad_check.png) |

More: [upload and validation](docs/screenshots/02_upload_error.png) · [job matches](docs/screenshots/06_job_matches.png) · [job detail](docs/screenshots/07_job_detail.png) · [skill gaps](docs/screenshots/08_skill_gaps.png) · [CV health](docs/screenshots/09_cv_health.png) · [mobile](docs/screenshots/16_mobile_results.png)

## Team

Ahmed Ibrahim El-Sayed Ibrahim Shaaban · Ahmed Ibrahim Ahmed Ibrahim · Ibrahim Arafat Abdel Latif · Ahmed El-Sayed El-Sayed Embaby · Ahmed Ibrahim Mohamed Abdel Gawad

## Licence

MIT, see `LICENSE`. The training dataset has its own licence; check its source page before redistributing it.
