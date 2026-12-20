"""CV score, learning links, experience fit and the new response fields."""
import re, sys, unittest
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent; sys.path.insert(0, str(ROOT))
from app.analyzer import Analyzer, exp_fit
from app.cvscore import score_cv, content_lines
from app.resources import LINKS, links_for
from ml.skills import SKILLS

CV = (ROOT / "samples" / "cv_python_developer.txt").read_text()
WEAK_CV = ("John Smith\n" + "Responsible for various tasks in the team. I worked on many things and helped customers every day etc.\n" * 6 +
           "I am a hard worker and a team player with references available on request, looking for a new job in my area.\n" * 3)

class CvScore(unittest.TestCase):
    def test_structure_of_the_report(self):
        h = score_cv(CV, {"python", "docker", "sql"})
        self.assertEqual([c["name"] for c in h["categories"]], ["Impact", "Structure", "Skills", "Style"])
        self.assertTrue(all(0 <= c["score"] <= 100 for c in h["categories"])); self.assertEqual(h["score"], round(sum(c["score"] for c in h["categories"]) / 4))
        self.assertEqual(len(h["items"]), 9)
    def test_weak_cv_is_flagged_and_scores_lower(self):
        weak, good = score_cv(WEAK_CV, set()), score_cv(CV, {"python", "docker", "sql", "git", "aws", "django", "redis", "flask"})
        reasons = " ".join(f["reason"] for f in weak["flags"]); self.assertIn("Weak phrase", reasons)
        self.assertLess(weak["score"], good["score"]); self.assertLess(dict((c["name"], c["score"]) for c in weak["categories"])["Style"], 60)
        self.assertTrue(all(len(f["line"]) <= 170 and f["tip"] for f in weak["flags"]))
    def test_single_paragraph_is_split_into_sentences(self):
        self.assertGreaterEqual(len(content_lines("Built a data pipeline that cut report time by 40% for the finance team. " * 5)), 4)
    def test_empty_text_does_not_crash(self):
        h = score_cv("", set()); self.assertEqual(h["stats"]["lines"], 0); self.assertTrue(0 <= h["score"] <= 100)

class Links(unittest.TestCase):
    def test_all_links_are_https_and_for_known_skills(self):
        for skill, url in LINKS.items():
            self.assertIn(skill, SKILLS, skill); self.assertRegex(url, r"^https://[a-z0-9.-]+\.[a-z]{2,}(/\S*)?$", skill)
    def test_links_for(self): self.assertEqual(list(links_for(["docker", "nope", "git"])), ["docker", "git"])

class ExperienceFit(unittest.TestCase):
    def test_labels(self):
        self.assertIsNone(exp_fit("3y", None)); self.assertIsNone(exp_fit("weird", 3))
        self.assertEqual(exp_fit("3y", 3)["kind"], "good"); self.assertEqual(exp_fit("5y", 4)["label"], "Close to your level")
        self.assertEqual(exp_fit("5y", 1)["kind"], "warn"); self.assertIn("More experience", exp_fit("1y", 6)["label"]); self.assertEqual(exp_fit("no_exp", 0)["kind"], "good")

class AnalyzeFields(unittest.TestCase):
    @classmethod
    def setUpClass(cls): cls.r = Analyzer().analyze(CV)
    def test_new_fields(self):
        r = self.r
        self.assertEqual(r["years_detected"], 4); self.assertIn(r["typical_experience"], ("1y", "2y", "3y", "5y", "no_exp"))
        self.assertTrue(all("exp_fit" in j for j in r["jobs"])); self.assertTrue(any(j["exp_fit"] for j in r["jobs"]))
        needed = {g["skill"] for g in r["gaps"]} | {m for j in r["jobs"] for m in j["missing"]}
        self.assertEqual(set(r["links"]), {s for s in needed if s in LINKS}); self.assertTrue(r["links"])
        self.assertIn("categories", r["health"]); self.assertIn("flags", r["health"])

if __name__ == "__main__": unittest.main()
