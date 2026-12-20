"""Vercel serverless entry point (WSGI). vercel.json rewrites /api/* here as /api/index?route=<name>.
The model is loaded once per warm instance by app.service.get_analyzer()."""
import json, os, sys
from urllib.parse import parse_qs
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from app import service
from app.config import MAX_BYTES, VERSION
from app.docs import OPENAPI, docs_page
from app.security import SECURITY_HEADERS, cors_headers

def _respond(start_response, code, payload, origin="", ctype="application/json"):
    body = payload if isinstance(payload, bytes) else json.dumps(payload).encode()
    headers = [("Content-Type", ctype), ("Content-Length", str(len(body))), ("Cache-Control", "no-store"), *SECURITY_HEADERS.items(), *cors_headers(origin).items()]
    start_response(f"{code} {'OK' if code == 200 else 'Error'}", headers)
    return [body]

def app(environ, start_response):
    qs = parse_qs(environ.get("QUERY_STRING", ""))
    route = (qs.get("route", [""])[0] or environ.get("PATH_INFO", "").rstrip("/").rsplit("/", 1)[-1]).strip("/")
    method = environ.get("REQUEST_METHOD", "GET"); origin = environ.get("HTTP_ORIGIN", "")
    if method == "OPTIONS":
        start_response("204 No Content", [("Content-Length", "0"), *SECURITY_HEADERS.items(), *cors_headers(origin).items()]); return [b""]
    try:
        if route == "health" and method == "GET": return _respond(start_response, 200, service.health(), origin)
        if route == "version" and method == "GET": return _respond(start_response, 200, {"version": VERSION}, origin)
        if route == "docs" and method == "GET": return _respond(start_response, 200, docs_page(), origin, "text/html; charset=utf-8")
        if route == "openapi" and method == "GET": return _respond(start_response, 200, OPENAPI.read_bytes(), origin)
        if route in ("analyze", "match") and method == "POST":
            n = int(environ.get("CONTENT_LENGTH") or 0)
            body = environ["wsgi.input"].read(min(n, MAX_BYTES + 2048)) if n else b""
            ip = (environ.get("HTTP_X_FORWARDED_FOR", "").split(",")[0].strip() or environ.get("REMOTE_ADDR", "0"))
            if route == "match": code, payload = service.match(body, ip)
            else: code, payload = service.analyze(body, environ.get("CONTENT_TYPE", ""), environ.get("HTTP_X_FILENAME", ""), ip)
            return _respond(start_response, code, payload, origin)
        return _respond(start_response, 404, {"error": "Not found."}, origin)
    except Exception as e:
        print("ERROR", repr(e), file=sys.stderr, flush=True)
        return _respond(start_response, 500, {"error": "The service is starting up. Try again in a moment."}, origin)
