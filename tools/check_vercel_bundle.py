"""Pre-deploy check for Vercel. Builds the exact file set Vercel would upload (applying .vercelignore), checks that everything the
website and API need is inside, that vercel.json routes every API path, then runs the API from only that bundle with
scikit-learn, scipy, joblib and pandas blocked (as in the deployed function).        Usage: python tools/check_vercel_bundle.py"""
import json, os, re, shutil, subprocess, sys, tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

def rx(pattern: str) -> re.Pattern:
    out = ""; i = 0
    while i < len(pattern):
        c = pattern[i]
        if c == "*": out += "[^/]*"
        elif c == "?": out += "[^/]"
        else: out += re.escape(c)
        i += 1
    return re.compile("^" + out + "$")

def load_rules(path: Path) -> list:
    rules = []
    for line in path.read_text().splitlines():
        line = line.strip()
        if not line or line.startswith("#"): continue
        neg = line.startswith("!"); line = line[1:] if neg else line
        dir_only = line.endswith("/"); line = line.rstrip("/").lstrip("/")
        rules.append((neg, dir_only, "/" in line, rx(line)))
    return rules

def ignored(rel: str, is_dir: bool, rules) -> bool:
    state = False
    for neg, dir_only, anchored, pat in rules:
        if dir_only and not is_dir: continue
        if pat.match(rel if anchored else rel.rsplit("/", 1)[-1]): state = not neg
    return state

def bundle(rules) -> list:
    files = []
    for dirpath, dirnames, filenames in os.walk(ROOT):
        rel_dir = Path(dirpath).relative_to(ROOT).as_posix()
        join = lambda n: n if rel_dir == "." else rel_dir + "/" + n
        dirnames[:] = [d for d in dirnames if d not in (".git", "__pycache__", "node_modules") and not ignored(join(d), True, rules)]
        for f in filenames:
            rel = join(f)
            if not ignored(rel, False, rules): files.append(rel)
    return sorted(files)

def main():
    rules = load_rules(ROOT / ".vercelignore"); files = bundle(rules); fail = []
    size = lambda fs: sum((ROOT / f).stat().st_size for f in fs) / 1e6
    print(f"{len(files)} files, {size(files):.1f} MB would be uploaded")
    required = ["vercel.json", "requirements.txt", "api/index.py", "ml/__init__.py", "ml/textproc.py", "ml/skills.py", "docs/openapi.json", "ui/index.html", "ui/assets/app.js",
                "ui/assets/styles.css", "ui/assets/config.js", "outputs/model_lite.npz", "outputs/job_index_lite.npz", "outputs/job_meta.json"] + [f"app/{p.name}" for p in (ROOT / "app").glob("*.py")]
    for r in required:
        if r not in files: fail.append(f"missing from the bundle: {r}")
    for f in files:
        if f.endswith((".joblib", ".parquet")) or f.startswith(("data/", "tests/", "tools/")): fail.append(f"should not be uploaded: {f}")
    cfg = json.loads((ROOT / "vercel.json").read_text()); sources = {r["source"] for r in cfg.get("rewrites", [])}
    routes = set(re.findall(r'route == "(\w+)"', (ROOT / "api" / "index.py").read_text())) | set(re.findall(r'route in \(([^)]*)\)', (ROOT / "api" / "index.py").read_text()))
    wanted = {"/api/health", "/api/version", "/api/analyze", "/api/match", "/api/docs", "/api/openapi.json"}
    for w in wanted - sources: fail.append(f"vercel.json has no rewrite for {w}")
    if cfg.get("outputDirectory") != "ui": fail.append("vercel.json outputDirectory must be ui")
    try:
        import numpy; npath = Path(numpy.__file__).parent.parent
        libs = sum(sum(f.stat().st_size for f in (npath / d).rglob("*") if f.is_file()) for d in ("numpy", "numpy.libs", "pypdf") if (npath / d).exists()) / 1e6
        print(f"runtime libraries (numpy + pypdf): about {libs:.0f} MB; project files about {size([f for f in files if not f.startswith('ui/')]):.0f} MB; total about {libs + size(files):.0f} MB (Vercel limit: 250 MB)")
        if libs + size(files) > 240: fail.append("bundle is close to the 250 MB limit")
    except ImportError: pass
    tmp = Path(tempfile.mkdtemp())
    for f in files: (tmp / f).parent.mkdir(parents=True, exist_ok=True); shutil.copy2(ROOT / f, tmp / f)
    smoke = r'''
import io, json, sys
for m in ("sklearn", "scipy", "joblib", "pandas", "matplotlib", "pyarrow"): sys.modules[m] = None
sys.path.insert(0, ".")
from api.index import app
def call(q, method="GET", body=b"", ctype="application/json", extra=None):
    env = {"REQUEST_METHOD": method, "QUERY_STRING": q, "PATH_INFO": "/api/index", "CONTENT_LENGTH": str(len(body)), "wsgi.input": io.BytesIO(body), "REMOTE_ADDR": "1.2.3.4", "CONTENT_TYPE": ctype, **(extra or {})}
    out = {}; data = b"".join(app(env, lambda s, h: out.update(status=int(s.split()[0]), headers=dict(h)))); return out["status"], data
cv = open("samples_cv.txt").read(); res = []
s, d = call("route=health"); res.append(("health", s == 200 and json.loads(d)["status"] == "ready"))
s, d = call("route=analyze", "POST", json.dumps({"text": cv}).encode()); j = json.loads(d); res.append(("analyze", s == 200 and j["fields"][0]["name"] == "Python" and len(j["jobs"]) == 24 and "categories" in j["health"]))
s, d = call("route=match", "POST", json.dumps({"cv_text": cv, "job_text": "We are hiring a Python backend developer with three years of experience. Requirements: Python, Django, SQL, Docker, AWS and Kubernetes. You will build backend services and APIs and work with our product team every day."}).encode()); res.append(("match", s == 200 and json.loads(d)["score"] > 0))
s, d = call("route=docs"); res.append(("docs", s == 200 and b"CareerLens" in d)); s, d = call("route=openapi"); res.append(("openapi", s == 200))
s, d = call("route=analyze", "POST", b"abc", "application/octet-stream", {"HTTP_X_FILENAME": "x.png"}); res.append(("bad file type -> 400", s == 400))
s, d = call("route=analyze", "OPTIONS", extra={"HTTP_ORIGIN": "https://x.example"}); res.append(("CORS preflight", s == 204))
print(json.dumps(res)); sys.exit(0 if all(ok for _, ok in res) else 1)
'''
    shutil.copy2(ROOT / "samples" / "cv_python_developer.txt", tmp / "samples_cv.txt")
    r = subprocess.run([sys.executable, "-W", "ignore", "-c", smoke], cwd=tmp, capture_output=True, text=True)
    print("smoke test from the bundle only (heavy libraries blocked):", r.stdout.strip() or r.stderr.strip()[-400:])
    if r.returncode: fail.append("smoke test failed")
    shutil.rmtree(tmp, ignore_errors=True)
    print("\nBUNDLE OK: ready for Vercel" if not fail else "\nPROBLEMS:\n- " + "\n- ".join(fail)); sys.exit(1 if fail else 0)

if __name__ == "__main__": main()
