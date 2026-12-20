import json, sys, threading, unittest, urllib.request, urllib.error
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent; sys.path.insert(0, str(ROOT))
from app import server

SAMPLES = ROOT / "samples"

def call(base, path, data=None, headers=None, method=None):
    req = urllib.request.Request(base + path, data=data, headers=headers or {}, method=method or ("POST" if data is not None else "GET"))
    try:
        with urllib.request.urlopen(req) as r: return r.status, json.loads(r.read() or b"{}"), r.headers
    except urllib.error.HTTPError as e: return e.code, json.loads(e.read() or b"{}"), e.headers

class ApiTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.srv = server.make_server("127.0.0.1", 0); cls.base = f"http://127.0.0.1:{cls.srv.server_address[1]}"
        threading.Thread(target=cls.srv.serve_forever, daemon=True).start()
    @classmethod
    def tearDownClass(cls): cls.srv.shutdown(); cls.srv.server_close()
    def setUp(self): server._hits.clear()

    def test_health_and_version(self):
        s, d, h = call(self.base, "/api/health"); self.assertEqual(s, 200)
        self.assertTrue(d["ok"]); self.assertGreater(d["jobs_indexed"], 10000)
        for leaked in ("macro_f1", "accuracy", "top3", "model", "postings"): self.assertNotIn(leaked, d)   # no model internals in the public API
        self.assertEqual(h["X-Content-Type-Options"], "nosniff")
        self.assertEqual(call(self.base, "/api/version")[1]["version"], server.VERSION)
    def test_ui_and_docs_served(self):
        for p in ("/", "/assets/app.js", "/assets/styles.css", "/api/docs", "/api/openapi.json"):
            with urllib.request.urlopen(self.base + p) as r: self.assertEqual(r.status, 200)
        self.assertEqual(call(self.base, "/nope")[0], 404)
        self.assertEqual(call(self.base, "/assets/../app/server.py")[0], 404)   # no path traversal

    def _analyze_file(self, name):
        return call(self.base, "/api/analyze", (SAMPLES / name).read_bytes(), {"X-Filename": name})
    def test_python_cv_all_formats(self):
        results = []
        for f in ("cv_python_developer.txt", "cv_python_developer.docx", "cv_python_developer.pdf"):
            s, d, _ = self._analyze_file(f); self.assertEqual(s, 200, f); results.append(d)
            self.assertEqual(d["fields"][0]["name"], "Python"); self.assertGreater(d["fields"][0]["prob"], 0.5)
            self.assertEqual(len(d["jobs"]), 24); self.assertIn("python", d["skills"])
            scores = [j["score"] for j in d["jobs"]]; self.assertEqual(scores, sorted(scores, reverse=True))
            self.assertTrue(all(0 <= j["score"] <= 100 for j in d["jobs"]))
            self.assertAlmostEqual(sum(f["prob"] for f in d["fields"]) <= 1.0001, True)
            self.assertTrue(0 <= d["health"]["score"] <= 100)
        self.assertEqual(results[0]["fields"], results[1]["fields"]); self.assertEqual(results[0]["fields"], results[2]["fields"])
    def test_marketing_cv_json(self):
        text = (SAMPLES / "cv_marketing_manager.txt").read_text()
        s, d, _ = call(self.base, "/api/analyze", json.dumps({"text": text}).encode(), {"Content-Type": "application/json"})
        self.assertEqual(s, 200); self.assertEqual(d["fields"][0]["name"], "Marketing")
    def test_validation_errors(self):
        cases = [(b"abc", {"X-Filename": "a.png"}, "not a PDF"), (b"", {"X-Filename": "a.pdf"}, "empty"),
                 (b"junk", {"X-Filename": "a.pdf"}, "could not open")]
        for data, h, msg in cases:
            s, d, _ = call(self.base, "/api/analyze", data, h); self.assertEqual(s, 400); self.assertIn(msg, d["error"])
        s, d, _ = call(self.base, "/api/analyze", b'{"text": "too short python"}', {"Content-Type": "application/json"})
        self.assertEqual(s, 400); self.assertIn("fewer than 50 words", d["error"])
        s, d, _ = call(self.base, "/api/analyze", b"not json", {"Content-Type": "application/json"}); self.assertEqual(s, 400)
        s, d, _ = call(self.base, "/api/analyze", b"x" * (4 * 1024 * 1024 + 2048), {"X-Filename": "big.pdf"}); self.assertEqual(s, 400)
    def test_rate_limit(self):
        body = json.dumps({"text": "short"}).encode(); h = {"Content-Type": "application/json"}
        codes = [call(self.base, "/api/analyze", body, h)[0] for _ in range(server.RATE_LIMIT + 2)]
        self.assertEqual(codes.count(429), 2)

if __name__ == "__main__": unittest.main()
