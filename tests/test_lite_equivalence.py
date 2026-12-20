"""The numpy-only runtime must give the same answers as the scikit-learn model that was trained and evaluated."""
import sys, unittest
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent; sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / "tests"))
try:
    import joblib, sklearn  # noqa: F401
    from reference_analyzer import ReferenceAnalyzer
    HAVE_SK = True
except ImportError:
    HAVE_SK = False
from app.analyzer import Analyzer

JD = ("We are hiring a Python backend developer. Requirements: 3+ years experience with Python and Django, REST API design, PostgreSQL and SQL, "
      "Docker, Git, CI/CD pipelines, AWS. Nice to have: Kubernetes, Redis, Celery. You will build services, write unit tests and work in an agile team.")

@unittest.skipUnless(HAVE_SK, "scikit-learn not installed (only needed to run this comparison)")
class Equivalence(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.lite, cls.ref = Analyzer(), ReferenceAnalyzer()
        cls.texts = [(ROOT / "samples" / f).read_text() for f in ("cv_python_developer.txt", "cv_marketing_manager.txt")]
        cls.texts += [j["title"] + " . " + j["snippet"] * 3 for j in cls.lite.jobs[::1500][:8]]      # varied real-world text
    def test_field_probabilities_and_jobs_are_identical(self):
        for t in self.texts:
            if len(t.split()) < 50: t = t + " " + t
            a, b = self.lite.analyze(t), self.ref.analyze(t)
            self.assertEqual([f["name"] for f in a["fields"]], [f["name"] for f in b["fields"]])
            for fa, fb in zip(a["fields"], b["fields"]): self.assertAlmostEqual(fa["prob"], fb["prob"], delta=2e-4)
            self.assertEqual([j["id"] for j in a["jobs"]], [j["id"] for j in b["jobs"]])
            for ja, jb in zip(a["jobs"], b["jobs"]): self.assertLessEqual(abs(ja["score"] - jb["score"]), 1)
            self.assertEqual(a["skills"], b["skills"]); self.assertEqual(a["gaps"], b["gaps"])
    def test_job_ad_match_is_identical(self):
        a, b = self.lite.match(self.texts[0], JD), self.ref.match(self.texts[0], JD)
        for k in ("score", "text_sim", "skill_sim", "coverage", "skills_matched", "skills_missing"):
            if isinstance(a[k], int): self.assertLessEqual(abs(a[k] - b[k]), 1, k)
            else: self.assertEqual(a[k], b[k], k)
        self.assertEqual(set(a["keywords_matched"]), set(b["keywords_matched"]))

if __name__ == "__main__": unittest.main()
