"""CV analysis with a numpy-only runtime: field prediction (trained model), skill extraction, job ranking (hybrid),
skill gaps, CV health and the job-ad check. The trained scikit-learn model is exported once by ml/export_lite.py;
tests/test_lite_equivalence.py proves this implementation gives the same answers as scikit-learn."""
import json, math, re
from collections import Counter
from pathlib import Path
import numpy as np
from ml.textproc import clean_text
from ml.skills import extract_skills
from app.config import MIN_JOB_WORDS, MIN_WORDS
from app.cvscore import score_cv
from app.extract import UserError
from app.resources import links_for

ROOT = Path(__file__).resolve().parent.parent
ALPHA = 0.3          # hybrid weight (skills) - tuned on the validation set for full-text queries
TOP_JOBS = 24
TOKEN = re.compile(r"(?u)\b\w\w+\b")       # the same token pattern as scikit-learn's TfidfVectorizer

EXP_YEARS = {"no_exp": 0, "1y": 1, "2y": 2, "3y": 3, "5y": 5}

def exp_fit(job_exp, years):
    """How the experience a job asks for compares with the years mentioned in the CV (None when unknown)."""
    need = EXP_YEARS.get(str(job_exp))
    if need is None or years is None: return None
    if years >= need + 4 and need: return {"label": "More experience than asked", "kind": ""}
    if years >= need: return {"label": "Fits your experience", "kind": "good"}
    if need - years == 1: return {"label": "Close to your level", "kind": ""}
    return {"label": f"Stretch: asks {need}+ years", "kind": "warn"}

class Analyzer:
    def __init__(self, models_dir: Path = ROOT / "outputs"):
        m = np.load(models_dir / "model_lite.npz", allow_pickle=False)
        self.terms, self.idf, self.coef, self.bias = m["terms"], m["idf"], m["coef"], m["intercept"]
        self.classes = [str(c) for c in m["classes"]]
        self.vocab = {t: i for i, t in enumerate(self.terms.tolist())}; self.n_terms = len(self.vocab)
        j = np.load(models_dir / "job_index_lite.npz", allow_pickle=False)
        self.data, self.indices, self.indptr = j["data"], j["indices"], j["indptr"]; self.nnz_rows = np.diff(self.indptr)
        self.jobs = json.loads((models_dir / "job_meta.json").read_text())
        self.job_skills = [set(x["skills"]) for x in self.jobs]

    # ---- text -> TF-IDF (same maths as TfidfVectorizer: sublinear tf, idf, l2 norm)
    def vectorize(self, text: str):
        counts = Counter(t for t in TOKEN.findall(text.lower()) if t in self.vocab)
        if not counts: return np.zeros(0, np.int64), np.zeros(0, np.float32)
        idx = np.fromiter((self.vocab[t] for t in counts), np.int64, len(counts))
        tf = np.fromiter((1.0 + math.log(c) for c in counts.values()), np.float64, len(counts))
        w = (tf * self.idf[idx]).astype(np.float32); n = float(np.sqrt((w * w).sum()))
        return idx, (w / n if n else w)

    def probabilities(self, idx, w):
        """One-vs-rest logistic scores normalised to sum to 1 (what SGDClassifier.predict_proba returns)."""
        z = self.coef[:, idx] @ w + self.bias; p = 1.0 / (1.0 + np.exp(-z.astype(np.float64)))
        return p / p.sum()

    def similarities(self, idx, w):
        """Cosine of one vector with every job (job rows are already l2-normalised)."""
        q = np.zeros(self.n_terms, np.float32); q[idx] = w
        prod = np.append(self.data * q[self.indices], np.float32(0)); sums = np.add.reduceat(prod, self.indptr[:-1])
        sums[self.nnz_rows == 0] = 0; return sums.astype(np.float32)

    def analyze(self, raw: str) -> dict:
        text = clean_text(raw)
        if len(text.split()) < MIN_WORDS:
            raise UserError("We found fewer than 50 words. If your PDF is a scan, upload a text-based PDF or DOCX.")
        idx, w = self.vectorize(text); p = self.probabilities(idx, w); top = np.argsort(-p)[:5]
        fields = [{"name": self.classes[i], "prob": round(float(p[i]), 4)} for i in top]
        skills = extract_skills(text)
        cos = self.similarities(idx, w)
        jac = np.array([len(skills & s) / max(len(skills | s), 1) for s in self.job_skills], dtype=np.float32)
        score = (1 - ALPHA) * cos + ALPHA * jac
        yrs = [int(x) for x in re.findall(r"(\d{1,2})\+?\s*(?:years|yrs)", raw.lower())]; years = max(yrs) if yrs else None
        jobs, seen = [], set()
        for i in np.argsort(-score):
            j = self.jobs[i]; key = (j["title"].lower(), j["company"])
            if key in seen: continue
            seen.add(key); js = self.job_skills[i]; matched = sorted(skills & js); missing = sorted(js - skills)
            jobs.append({"id": int(i), "title": j["title"], "company": j["company"], "field": j["field"], "exp": j["exp"],
                         "snippet": j["snippet"], "score": round(float(score[i]) * 100), "text_sim": round(float(cos[i]) * 100),
                         "skill_sim": round(float(jac[i]) * 100), "matched": matched, "missing": missing,
                         "coverage": round(100 * len(matched) / len(js)) if js else None, "exp_fit": exp_fit(j["exp"], years)})
            if len(jobs) == TOP_JOBS: break
        gap = {}
        for j in jobs:
            for s in j["missing"]: gap[s] = gap.get(s, 0) + 1
        gaps = [{"skill": s, "jobs": c, "pct": round(100 * c / len(jobs))} for s, c in sorted(gap.items(), key=lambda x: -x[1])[:10]]
        exps = Counter(j["exp"] for j in jobs if j["exp"] in EXP_YEARS)
        return {"fields": fields, "skills": sorted(skills), "jobs": jobs, "gaps": gaps, "health": score_cv(raw, skills),
                "years_detected": years, "typical_experience": exps.most_common(1)[0][0] if exps else None,
                "links": links_for([x["skill"] for x in gaps] + [m for j in jobs for m in j["missing"]]),
                "words": len(raw.split()), "cv_text": raw[:40000]}

    def match(self, cv_raw: str, job_raw: str) -> dict:
        """Targeted match: how well one CV fits one pasted job description (same scoring idea as the job ranking)."""
        cv, jd = clean_text(cv_raw), clean_text(job_raw)
        if len(cv.split()) < MIN_WORDS: raise UserError("Your CV text is missing or too short. Analyze your CV first or paste it here (at least 50 words).")
        if len(jd.split()) < MIN_JOB_WORDS: raise UserError("Paste the full job description (at least 30 words).")
        (ci, cw), (ji, jw) = self.vectorize(cv), self.vectorize(jd)
        q = np.zeros(self.n_terms, np.float32); q[ci] = cw
        cos = float((q[ji] * jw).sum()); cs, js = extract_skills(cv), extract_skills(jd)
        jac = len(cs & js) / max(len(cs | js), 1); score = (1 - ALPHA) * cos + ALPHA * jac
        cv_words = set(cv.split()); top = [str(self.terms[ji[i]]) for i in np.argsort(-jw)[:40]]
        have, need = sorted(cs & js), sorted(js - cs)
        kw_have = [k for k in top if k in cv_words][:12]; kw_need = [k for k in top if k not in cv_words and k not in "".join(need)][:12]
        advice = []
        if need: advice.append("If you have used " + ", ".join(need[:4]) + ", add it with a project or a result. If not, treat it as a skill to learn.")
        if kw_need: advice.append("Mirror the job's wording where it is true for you. Its key terms missing from your CV: " + ", ".join(kw_need[:6]) + ".")
        advice.append("Put the most relevant skills near the top of your CV and add numbers to your results.")
        return {"score": round(score * 100), "text_sim": round(cos * 100), "skill_sim": round(jac * 100),
                "coverage": round(100 * len(have) / len(js)) if js else None, "skills_matched": have, "skills_missing": need,
                "keywords_matched": kw_have, "keywords_missing": kw_need, "advice": advice, "links": links_for(need)}
