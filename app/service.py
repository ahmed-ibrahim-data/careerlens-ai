"""Transport-independent API logic shared by the local/Docker server (app/server.py) and Vercel (api/index.py)."""
import collections, json, threading, time
from app.analyzer import Analyzer
from app.config import MAX_BYTES, RATE_LIMIT, RATE_WINDOW, TRUST_PROXY, VERSION
from app.extract import UserError, extract_text

_hits, _lock = collections.defaultdict(collections.deque), threading.Lock()
_analyzer = None

def get_analyzer() -> Analyzer:
    """Load the trained model once per process (cold start), then reuse it."""
    global _analyzer
    if _analyzer is None:
        _analyzer = Analyzer()
    return _analyzer

def rate_ok(ip: str) -> bool:
    now = time.time()
    with _lock:
        q = _hits[ip]
        while q and now - q[0] > RATE_WINDOW: q.popleft()
        if len(q) >= RATE_LIMIT: return False
        q.append(now); return True

def client_ip(remote: str, forwarded: str = "") -> str:
    """Behind a proxy every request comes from the proxy, so the real client is the first X-Forwarded-For entry."""
    return (forwarded.split(",")[0].strip() or remote) if TRUST_PROXY else remote

def health() -> dict:
    a = get_analyzer()
    return {"ok": True, "status": "ready", "version": VERSION, "jobs_indexed": len(a.jobs)}

def analyze(body: bytes, content_type: str, filename: str, ip: str):
    """Returns (http_status, payload dict)."""
    try:
        if not rate_ok(ip): return 429, {"error": "Too many requests. Wait a minute and try again."}
        if len(body) > MAX_BYTES + 1024:
            raise UserError(f"This file is larger than {MAX_BYTES // 1048576} MB. Compress it or remove images.")
        if (content_type or "").startswith("application/json"):
            try: raw = str(json.loads(body).get("text", ""))
            except (ValueError, AttributeError): raise UserError('The request body must be JSON like {"text": "..."}.')
        else:
            raw = extract_text(filename, body)
        return 200, get_analyzer().analyze(raw)
    except UserError as e:
        return 400, {"error": str(e)}
    except Exception as e:                                   # never leak internals to the browser
        import sys; print("ERROR", repr(e), file=sys.stderr, flush=True)
        return 500, {"error": "The analysis did not finish. Your file was not saved. Try again."}

def match(body: bytes, ip: str):
    """POST /api/match  {"cv_text": "...", "job_text": "..."}  ->  (http_status, payload)"""
    try:
        if not rate_ok(ip): return 429, {"error": "Too many requests. Wait a minute and try again."}
        if len(body) > 2 * 1048576: raise UserError("The text is too long. Paste only the job description.")
        try: d = json.loads(body); cv, jd = str(d.get("cv_text", "")), str(d.get("job_text", ""))
        except (ValueError, AttributeError): raise UserError('The request body must be JSON like {"cv_text": "...", "job_text": "..."}.')
        return 200, get_analyzer().match(cv, jd)
    except UserError as e:
        return 400, {"error": str(e)}
    except Exception as e:
        import sys; print("ERROR", repr(e), file=sys.stderr, flush=True)
        return 500, {"error": "The match did not finish. Try again."}
