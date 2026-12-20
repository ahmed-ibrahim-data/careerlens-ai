"""Job-ad check (/api/match), CORS and proxy handling, on the local server and the Vercel entry."""
import io, json, sys, threading, unittest, urllib.request, urllib.error
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent; sys.path.insert(0, str(ROOT))
from app import server, service
from api.index import app as wsgi_app

CV = (ROOT / "samples" / "cv_python_developer.txt").read_text()
JD_PY = ("We are hiring a Python backend developer. Requirements: 3+ years experience with Python and Django, REST API design, PostgreSQL and SQL, "
         "Docker, Git, CI/CD pipelines, AWS. Nice to have: Kubernetes, Redis, Celery. You will build services, write unit tests and work in an agile team.")
JD_MK = ("Marketing manager needed to lead SEO, content marketing, email marketing and social media campaigns. Experience with Google Analytics, HubSpot, "
         "paid ads and brand strategy. You will manage budgets, a team of designers and report results to leadership each month.")

def post(base, path, body, headers=None):
    req = urllib.request.Request(base + path, data=json.dumps(body).encode(), headers={"Content-Type": "application/json", **(headers or {})}, method="POST")
    try:
        with urllib.request.urlopen(req) as r: return r.status, json.loads(r.read()), r.headers
    except urllib.error.HTTPError as e: return e.code, json.loads(e.read()), e.headers

class MatchTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.srv = server.make_server("127.0.0.1", 0); cls.base = f"http://127.0.0.1:{cls.srv.server_address[1]}"
        threading.Thread(target=cls.srv.serve_forever, daemon=True).start()
    @classmethod
    def tearDownClass(cls): cls.srv.shutdown(); cls.srv.server_close()
    def setUp(self): service._hits.clear()

    def test_python_ad_scores_higher_than_marketing_ad(self):
        s1, py, _ = post(self.base, "/api/match", {"cv_text": CV, "job_text": JD_PY})
        s2, mk, _ = post(self.base, "/api/match", {"cv_text": CV, "job_text": JD_MK})
        self.assertEqual((s1, s2), (200, 200)); self.assertGreater(py["score"], mk["score"] + 20)
        self.assertIn("python", py["skills_matched"]); self.assertIn("kubernetes", py["skills_missing"]); self.assertGreaterEqual(py["coverage"], 80)
        self.assertIn("seo", mk["skills_missing"]); self.assertTrue(py["advice"])
    def test_validation(self):
        s, d, _ = post(self.base, "/api/match", {"cv_text": "short", "job_text": JD_PY}); self.assertEqual(s, 400); self.assertIn("CV text", d["error"])
        s, d, _ = post(self.base, "/api/match", {"cv_text": CV, "job_text": "too short"}); self.assertEqual(s, 400); self.assertIn("job description", d["error"])
    def test_analyze_returns_cv_text_for_the_job_ad_check(self):
        s, d, _ = post(self.base, "/api/analyze", {"text": CV}); self.assertEqual(s, 200); self.assertIn("Django", d["cv_text"])

    def test_cors_headers_and_preflight(self):
        s, d, h = post(self.base, "/api/analyze", {"text": CV}, {"Origin": "http://localhost:5500"}); self.assertEqual(h["Access-Control-Allow-Origin"], "*")
        req = urllib.request.Request(self.base + "/api/analyze", method="OPTIONS", headers={"Origin": "http://localhost:5500", "Access-Control-Request-Method": "POST", "Access-Control-Request-Headers": "x-filename"})
        with urllib.request.urlopen(req) as r:
            self.assertEqual(r.status, 204); self.assertIn("X-Filename", r.headers["Access-Control-Allow-Headers"])
    def test_static_assets_and_config_are_served(self):
        for p in ("/assets/config.js", "/assets/app.js", "/assets/styles.css"):
            with urllib.request.urlopen(self.base + p) as r: self.assertEqual(r.status, 200)

class ProxyIp(unittest.TestCase):
    def test_client_ip(self):
        old = service.TRUST_PROXY
        try:
            service.TRUST_PROXY = False; self.assertEqual(service.client_ip("1.1.1.1", "9.9.9.9, 8.8.8.8"), "1.1.1.1")
            service.TRUST_PROXY = True; self.assertEqual(service.client_ip("1.1.1.1", "9.9.9.9, 8.8.8.8"), "9.9.9.9")
            self.assertEqual(service.client_ip("1.1.1.1", ""), "1.1.1.1")
        finally: service.TRUST_PROXY = old

class VercelEntryMatch(unittest.TestCase):
    def call(self, query, method="GET", body=b"", headers=None):
        env = {"REQUEST_METHOD": method, "QUERY_STRING": query, "PATH_INFO": "/api/index", "CONTENT_LENGTH": str(len(body)), "wsgi.input": io.BytesIO(body), "REMOTE_ADDR": "7.7.7.7",
               "CONTENT_TYPE": "application/json", **(headers or {})}
        out = {}
        def start(status, hdrs): out["status"] = int(status.split()[0]); out["headers"] = dict(hdrs)
        data = b"".join(wsgi_app(env, start)); return out["status"], (json.loads(data) if data else {}), out["headers"]
    def setUp(self): service._hits.clear()
    def test_match_and_preflight(self):
        s, d, h = self.call("route=match", "POST", json.dumps({"cv_text": CV, "job_text": JD_PY}).encode(), {"HTTP_ORIGIN": "https://site.example"})
        self.assertEqual(s, 200); self.assertGreater(d["score"], 20); self.assertEqual(h["Access-Control-Allow-Origin"], "*")
        s, d, h = self.call("route=analyze", "OPTIONS", b"", {"HTTP_ORIGIN": "https://site.example"}); self.assertEqual(s, 204)

if __name__ == "__main__": unittest.main()
