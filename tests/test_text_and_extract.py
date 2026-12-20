import sys, unittest
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent; sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / "ml"))
from ml.textproc import clean_text
from ml.skills import extract_skills
from app.extract import UserError, extract_text

SAMPLES = ROOT / "samples"

class TextTests(unittest.TestCase):
    def test_clean_keeps_tech_tokens(self):
        t = clean_text("Senior C++/C# dev, Node.js & .NET, CI/CD! mail me@x.com http://a.b")
        for tok in ("c++", "c#", "node.js", "ci/cd"): self.assertIn(tok, t)
        self.assertIn(" net ", " " + t + " ")            # known limitation: a leading dot is dropped (".net" -> "net")
        self.assertNotIn("me@x.com", t); self.assertNotIn("http", t)
    def test_same_as_training_script(self):
        try: import train_evaluate as te
        except ImportError: self.skipTest("training dependencies (pandas, matplotlib) not installed")
        for s in ["Python/Django, SQL; 3+ years.", "Looking for C++ & .NET engineer (remote) www.site.com", "  Mixed   CASE \n lines  "]:
            self.assertEqual(clean_text(s), te.clean_text(s))
    def test_skills(self):
        s = extract_skills("Python/Django, docker, ci/cd and .NET with React Native")
        self.assertTrue({"python", "django", "docker", "ci/cd", ".net", "react native"} <= s)

class ExtractTests(unittest.TestCase):
    def test_txt_docx_pdf_give_text(self):
        for f in ("cv_python_developer.txt", "cv_python_developer.docx", "cv_python_developer.pdf"):
            txt = extract_text(f, (SAMPLES / f).read_bytes())
            self.assertGreater(len(txt.split()), 50, f); self.assertIn("Django", txt, f)
    def test_errors(self):
        for name, data, msg in [("a.png", b"abc", "not a PDF"), ("a.pdf", b"", "empty"), ("a.pdf", b"not a pdf", "could not open"),
                                ("a.docx", b"not a zip", "could not open"), ("a.txt", b"x" * (4 * 1024 * 1024 + 1), "larger than 4 MB")]:
            with self.assertRaises(UserError) as c: extract_text(name, data)
            self.assertIn(msg, str(c.exception))

if __name__ == "__main__": unittest.main()
