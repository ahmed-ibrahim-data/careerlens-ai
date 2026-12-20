"""Reference implementation with scikit-learn, used only by tests to prove the numpy-only Analyzer gives identical results."""
import json, re
from pathlib import Path
import joblib, numpy as np
from ml.textproc import clean_text
from ml.skills import extract_skills
from app.config import MIN_JOB_WORDS, MIN_WORDS
from app.extract import UserError

ROOT = Path(__file__).resolve().parent.parent
ALPHA = 0.3          # hybrid weight (skills) - tuned on the validation set for full-text queries
TOP_JOBS = 24

def health(raw: str, skills: set) -> dict:
    low, words = raw.lower(), len(raw.split())
    checks = [
        ("Email address", bool(re.search(r"[\w.+-]+@[\w-]+\.[\w.]+", raw)), "Add a professional email address at the top."),
        ("Phone number", bool(re.search(r"\+?\d[\d\s().-]{7,}\d", raw)), "Add a phone number recruiters can call."),
        ("LinkedIn or GitHub link", bool(re.search(r"linkedin\.com|github\.com", low)), "Add your LinkedIn or GitHub profile link."),
        ("Education section", bool(re.search(r"\beducation\b|\bbachelor|\bb\.?sc\b|university|college", low)), "Add an Education section."),
        ("Experience or projects", bool(re.search(r"\bexperience\b|\bprojects?\b|\binternship", low)), "Add Experience or Projects with what you built."),
        ("Skills section", bool(re.search(r"\bskills\b|technologies|tools", low)), "Add a Skills section listing your tools."),
        ("Enough detected skills (8+)", len(skills) >= 8, "List more tools and technologies you actually used (8 or more)."),
        ("Measurable results", len(re.findall(r"\d+\s?%|\b\d{2,}\b", raw)) >= 3, "Add numbers: users, speed-ups, percentages, team size."),
        ("Good length (250 to 1000 words)", 250 <= words <= 1000, "Aim for 1 to 2 pages (about 250 to 1000 words)."),
    ]
    items = [{"name": n, "ok": ok, "tip": t} for n, ok, t in checks]
    return {"score": round(100 * sum(i["ok"] for i in items) / len(items)), "items": items, "words": words}

class ReferenceAnalyzer:
    def __init__(self, models_dir: Path = ROOT / "outputs"):
        self.model = joblib.load(models_dir / "cv_classifier.joblib")
        self.tf = self.model.named_steps["tfidf"]
        idx = joblib.load(models_dir / "job_index.joblib")
        self.jobs, self.X = idx["jobs"], idx["X"]
        self.job_skills = [set(j["skills"]) for j in self.jobs]

    def analyze(self, raw: str) -> dict:
        text = clean_text(raw)
        if len(text.split()) < MIN_WORDS:
            raise UserError("We found fewer than 50 words. If your PDF is a scan, upload a text-based PDF or DOCX.")
        p = self.model.predict_proba([text])[0]; p = p / p.sum(); top = np.argsort(-p)[:5]
        fields = [{"name": str(self.model.classes_[i]), "prob": round(float(p[i]), 4)} for i in top]
        skills = extract_skills(text)
        cos = np.asarray(self.X @ self.tf.transform([text]).T.todense(), dtype=np.float32).ravel()
        jac = np.array([len(skills & s) / max(len(skills | s), 1) for s in self.job_skills], dtype=np.float32)
        score = (1 - ALPHA) * cos + ALPHA * jac
        jobs, seen = [], set()
        for i in np.argsort(-score):
            j = self.jobs[i]; key = (j["title"].lower(), j["company"])
            if key in seen: continue
            seen.add(key); js = self.job_skills[i]; matched = sorted(skills & js); missing = sorted(js - skills)
            jobs.append({"id": int(i), "title": j["title"], "company": j["company"], "field": j["field"], "exp": j["exp"],
                         "snippet": j["snippet"], "score": round(float(score[i]) * 100), "text_sim": round(float(cos[i]) * 100),
                         "skill_sim": round(float(jac[i]) * 100), "matched": matched, "missing": missing,
                         "coverage": round(100 * len(matched) / len(js)) if js else None})
            if len(jobs) == TOP_JOBS: break
        gap = {}
        for j in jobs:
            for s in j["missing"]: gap[s] = gap.get(s, 0) + 1
        gaps = [{"skill": s, "jobs": c, "pct": round(100 * c / len(jobs))} for s, c in sorted(gap.items(), key=lambda x: -x[1])[:10]]
        yrs = [int(x) for x in re.findall(r"(\d{1,2})\+?\s*(?:years|yrs)", raw.lower())]
        return {"fields": fields, "skills": sorted(skills), "jobs": jobs, "gaps": gaps, "health": health(raw, skills),
                "years_detected": max(yrs) if yrs else None, "words": len(raw.split()), "cv_text": raw[:40000]}

    def match(self, cv_raw: str, job_raw: str) -> dict:
        """Targeted match: how well one CV fits one pasted job description (same scoring idea as the job ranking)."""
        cv, jd = clean_text(cv_raw), clean_text(job_raw)
        if len(cv.split()) < MIN_WORDS: raise UserError("Your CV text is missing or too short. Analyze your CV first or paste it here (at least 50 words).")
        if len(jd.split()) < MIN_JOB_WORDS: raise UserError("Paste the full job description (at least 30 words).")
        a, b = self.tf.transform([cv]), self.tf.transform([jd])
        cos = float((a @ b.T).toarray()[0, 0]); cs, js = extract_skills(cv), extract_skills(jd)
        jac = len(cs & js) / max(len(cs | js), 1); score = (1 - ALPHA) * cos + ALPHA * jac
        names, row = self.tf.get_feature_names_out(), b.tocoo(); cv_words = set(cv.split())
        top = [str(names[row.col[i]]) for i in np.argsort(-row.data)[:40]]
        have, need = sorted(cs & js), sorted(js - cs)
        kw_have = [k for k in top if k in cv_words][:12]; kw_need = [k for k in top if k not in cv_words and k not in "".join(need)][:12]
        advice = []
        if need: advice.append("If you have used " + ", ".join(need[:4]) + ", add it with a project or a result. If not, treat it as a skill to learn.")
        if kw_need: advice.append("Mirror the job's wording where it is true for you. Its key terms missing from your CV: " + ", ".join(kw_need[:6]) + ".")
        advice.append("Put the most relevant skills near the top of your CV and add numbers to your results.")
        return {"score": round(score * 100), "text_sim": round(cos * 100), "skill_sim": round(jac * 100),
                "coverage": round(100 * len(have) / len(js)) if js else None, "skills_matched": have, "skills_missing": need,
                "keywords_matched": kw_have, "keywords_missing": kw_need, "advice": advice}
