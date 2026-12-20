"""API documentation page rendered from docs/openapi.json (used by the local server and by Vercel)."""
import html, json
from app.analyzer import ROOT
from app.config import VERSION

OPENAPI = ROOT / "docs" / "openapi.json"

def docs_page() -> bytes:
    spec = json.loads(OPENAPI.read_text()); rows = []
    for path, ops in spec["paths"].items():
        for verb, op in ops.items():
            codes = "".join(f"<li><b>{c}</b> {html.escape(r['description'])}</li>" for c, r in op["responses"].items())
            rows.append(f"<section><h2><code>{verb.upper()} {path}</code></h2><p>{html.escape(op['summary'])}</p><p>{html.escape(op.get('description', ''))}</p><ul>{codes}</ul></section>")
    return (f"<!doctype html><meta charset=utf-8><meta name=viewport content='width=device-width,initial-scale=1'><title>CareerLens API</title>"
            "<style>body{font:16px/1.6 system-ui,sans-serif;max-width:800px;margin:2rem auto;padding:0 1rem}code{background:#eef3f5;padding:.1rem .4rem;border-radius:4px}section{border:1px solid #d3dce1;border-radius:12px;padding:1rem;margin:1rem 0}</style>"
            f"<h1>CareerLens AI API <small>v{VERSION}</small></h1><p>{html.escape(spec['info']['description'])}</p>{''.join(rows)}"
            "<p>Machine-readable spec: <a href='/api/openapi.json'>/api/openapi.json</a></p>").encode()
