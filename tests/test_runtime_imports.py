"""The deployed web app needs only numpy and pypdf: no pandas, matplotlib, scikit-learn, scipy or joblib (small bundle for Vercel)."""
import subprocess, sys, unittest
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent

class RuntimeImports(unittest.TestCase):
    def test_no_training_dependencies(self):
        code = "import sys\nfor m in ('pandas','matplotlib','pyarrow','sklearn','scipy','joblib'): sys.modules[m]=None\nimport app.server\nprint('OK')"
        r = subprocess.run([sys.executable, "-c", code], cwd=ROOT, capture_output=True, text=True)
        self.assertEqual(r.stdout.strip(), "OK", r.stderr)

if __name__ == "__main__": unittest.main()
