"""CareerLens AI web server for local use and Docker (standard library only).
   python -m app.server  ->  http://localhost:8000      Environment: HOST (default 0.0.0.0), PORT (default 8000).
On Vercel the same logic runs through api/index.py instead."""
import json, mimetypes, os, signal, sys, threading, time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from app import service
from app.analyzer import ROOT
from app.config import MAX_BYTES, RATE_LIMIT, VERSION
from app.docs import OPENAPI, docs_page
from app.security import SECURITY_HEADERS, cors_headers

UI = ROOT / "ui"
ANALYZER = None            # kept for tests / backwards compatibility
_hits = service._hits

class Handler(BaseHTTPRequestHandler):
    server_version = "CareerLens/" + VERSION
    def _send(self, code, body, ctype="application/json", cache="no-store"):
        b = body if isinstance(body, bytes) else json.dumps(body).encode()
        self.send_response(code); self._status = code
        for k, v in (("Content-Type", ctype), ("Content-Length", str(len(b))), ("Cache-Control", cache), *SECURITY_HEADERS.items(), *cors_headers(self.headers.get("Origin", "")).items()): self.send_header(k, v)
        self.end_headers(); self.wfile.write(b)
    def _log(self, t0): print(json.dumps({"t": round(time.time()), "ip": self.client_address[0], "m": self.command, "p": self.path, "s": getattr(self, "_status", 0), "ms": round((time.time() - t0) * 1000)}), flush=True)
    def _static(self, rel):
        f = (UI / rel).resolve()
        if UI.resolve() not in f.parents or not f.is_file(): return self._send(404, {"error": "Not found."})
        ctype = mimetypes.guess_type(f.name)[0] or "application/octet-stream"
        if ctype.startswith("text/") or ctype in ("application/javascript", "image/svg+xml"): ctype += "; charset=utf-8"
        self._send(200, f.read_bytes(), ctype, "public, max-age=300")
    def do_OPTIONS(self):                               # CORS preflight (the upload sends a custom X-Filename header)
        self.send_response(204); self._status = 204
        for k, v in {**SECURITY_HEADERS, **cors_headers(self.headers.get("Origin", ""))}.items(): self.send_header(k, v)
        self.send_header("Content-Length", "0"); self.end_headers()
    def do_GET(self):
        t0 = time.time(); path = self.path.split("?")[0]
        if path in ("/", "/index.html"): self._static("index.html")
        elif path.startswith("/assets/"): self._static(path[1:])
        elif path == "/api/health": self._send(200, service.health())
        elif path == "/api/version": self._send(200, {"version": VERSION})
        elif path == "/api/openapi.json": self._send(200, OPENAPI.read_bytes())
        elif path == "/api/docs": self._send(200, docs_page(), "text/html; charset=utf-8")
        else: self._send(404, {"error": "Not found."})
        self._log(t0)
    def do_POST(self):
        t0 = time.time()
        try:
            route = self.path.split("?")[0]
            if route not in ("/api/analyze", "/api/match"): return self._send(404, {"error": "Not found."})
            n = int(self.headers.get("Content-Length") or 0)
            if n > MAX_BYTES + 1024:                        # drain (bounded) so the client can read our answer, then refuse
                left = min(n, 20 * 1024 * 1024)
                while left > 0: left -= len(self.rfile.read(min(65536, left)) or b"\0" * left)
                body = b"x" * (MAX_BYTES + 2048)
            else: body = self.rfile.read(n)
            ip = service.client_ip(self.client_address[0], self.headers.get("X-Forwarded-For", ""))
            if route == "/api/match": code, payload = service.match(body, ip)
            else: code, payload = service.analyze(body, self.headers.get("Content-Type", ""), self.headers.get("X-Filename", ""), ip)
            self._send(code, payload)
        finally: self._log(t0)
    def log_message(self, *a): pass

def make_server(host="127.0.0.1", port=0):
    global ANALYZER
    ANALYZER = service.get_analyzer()
    return ThreadingHTTPServer((host, port), Handler)

def main():
    host, port = os.environ.get("HOST", "0.0.0.0"), int(os.environ.get("PORT", sys.argv[1] if len(sys.argv) > 1 else 8000))
    srv = make_server(host, port)
    signal.signal(signal.SIGTERM, lambda *a: threading.Thread(target=srv.shutdown).start())
    print(f"CareerLens AI {VERSION} on http://localhost:{port}  ({len(ANALYZER.jobs)} jobs indexed)", flush=True)
    try: srv.serve_forever()
    except KeyboardInterrupt: pass
    finally: srv.server_close()

if __name__ == "__main__": main()
