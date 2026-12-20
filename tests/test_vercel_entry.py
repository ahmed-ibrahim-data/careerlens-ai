"""The Vercel serverless entry (api/index.py) must serve the same real analysis as the Docker server."""
import io, json, sys, unittest
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent; sys.path.insert(0, str(ROOT))
from api.index import app
from app import service

def call(query, method="GET", body=b"", headers=None):
    env = {"REQUEST_METHOD": method, "QUERY_STRING": query, "PATH_INFO": "/api/index", "CONTENT_LENGTH": str(len(body)),
           "wsgi.input": io.BytesIO(body), "REMOTE_ADDR": "9.9.9.9", **{("HTTP_" + k.upper().replace("-", "_") if k != "Content-Type" else "CONTENT_TYPE"): v for k, v in (headers or {}).items()}}
    out = {}
    def start(status, hdrs): out["status"] = int(status.split()[0]); out["headers"] = dict(hdrs)
    data = json.loads(b"".join(app(env, start)))
    return out["status"], data, out["headers"]

class VercelEntry(unittest.TestCase):
    def setUp(self): service._hits.clear()
    def test_health_has_no_model_internals(self):
        s, d, h = call("route=health"); self.assertEqual(s, 200); self.assertTrue(d["ok"])
        for k in ("macro_f1", "accuracy", "top3", "model", "postings"): self.assertNotIn(k, d)
        self.assertEqual(h["X-Content-Type-Options"], "nosniff")
    def test_real_analysis_through_rewrite_query(self):
        raw = (ROOT / "samples" / "cv_python_developer.pdf").read_bytes()
        s, d, _ = call("route=analyze", "POST", raw, {"X-Filename": "cv.pdf"})
        self.assertEqual(s, 200); self.assertEqual(d["fields"][0]["name"], "Python"); self.assertEqual(len(d["jobs"]), 24)
    def test_docs_routes(self):
        env = lambda q: {"REQUEST_METHOD": "GET", "QUERY_STRING": q, "PATH_INFO": "/api/index", "CONTENT_LENGTH": "0", "wsgi.input": io.BytesIO(b""), "REMOTE_ADDR": "9.9.9.9"}
        for q, ctype in (("route=docs", "text/html"), ("route=openapi", "application/json")):
            out = {}
            body = b"".join(app(env(q), lambda s, h: out.update(status=int(s.split()[0]), headers=dict(h))))
            self.assertEqual(out["status"], 200); self.assertTrue(out["headers"]["Content-Type"].startswith(ctype)); self.assertIn(b"CareerLens", body)
    def test_errors(self):
        self.assertEqual(call("route=analyze", "POST", b"abc", {"X-Filename": "a.png"})[0], 400)
        self.assertEqual(call("route=nope")[0], 404)
        self.assertEqual(call("route=analyze")[0], 404)       # GET on analyze is not allowed

if __name__ == "__main__": unittest.main()
