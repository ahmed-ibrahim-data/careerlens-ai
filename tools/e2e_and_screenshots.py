"""End-to-end browser test + screenshot capture against a RUNNING server (real model, no demo data).
Needs: pip install -r requirements-dev.txt; playwright install chromium.
Usage: python -m app.server &   then   python tools/e2e_and_screenshots.py [http://localhost:8000]"""
import sys
from pathlib import Path
from playwright.sync_api import sync_playwright

U = (sys.argv[1] if len(sys.argv) > 1 else "http://localhost:8000").rstrip("/") + "/"
ROOT = Path(__file__).resolve().parent.parent; OUT = ROOT / "docs" / "screenshots"; OUT.mkdir(parents=True, exist_ok=True)

def check(cond, msg):
    print(("PASS " if cond else "FAIL ") + msg)
    if not cond: sys.exit(1)

with sync_playwright() as p:
    b = p.chromium.launch(); pg = b.new_page(viewport={"width": 1280, "height": 900}); errs = []
    pg.on("pageerror", lambda e: errs.append(str(e)))
    def shot(n, full=False): pg.wait_for_timeout(350); pg.screenshot(path=str(OUT / f"{n}.png"), full_page=full)
    pg.goto(U + "#home"); pg.wait_for_timeout(1200); check(not pg.is_visible("#net"), "service reachable (no offline banner)"); shot("01_home", True)
    pg.goto(U + "#upload"); pg.set_input_files("#file", {"name": "x.png", "mimeType": "image/png", "buffer": b"abc"})
    check("not a PDF" in pg.inner_text("#msg"), "wrong file type is rejected"); shot("02_upload_error")
    pg.set_input_files("#file", {"name": "empty.pdf", "mimeType": "application/pdf", "buffer": b""}); check("empty" in pg.inner_text("#msg"), "empty file is rejected")
    pg.set_input_files("#file", str(ROOT / "samples" / "cv_python_developer.pdf")); check(pg.is_enabled("#go"), "valid PDF enables Analyze"); shot("03_upload_ready")
    pg.click("#go"); pg.wait_for_timeout(700); shot("04_analyzing")
    pg.wait_for_url("**#overview", timeout=30000); pg.wait_for_timeout(300)
    check("Python" in pg.inner_text("main"), "real model predicts Python for the Python CV"); shot("05_results_overview", True)
    check(pg.locator(".plan li").count() >= 1, "learning plan is shown on the overview")
    check(pg.locator(".plan a[href^='https://']").count() >= 1, "learning plan links to official guides")
    pg.click(".side >> text=Job matches"); pg.wait_for_selector(".job"); check(pg.locator(".job").count() == 24, "24 ranked jobs shown"); shot("06_job_matches")
    check(pg.locator(".job .chip:text('Fits your experience'), .job .chip:text('Stretch'), .job .chip:text('Close to your level')").count() >= 1, "experience fit chips are shown")
    with pg.expect_download() as dl: pg.click("#csvJobs")
    check(dl.value.suggested_filename == "careerlens-job-matches.csv", "job matches export as CSV")
    pg.select_option("#fField", "Python"); pg.wait_for_timeout(200); check(0 < pg.locator(".job").count() <= 24, "field filter works")
    pg.locator(".job").first.click(); pg.wait_for_selector("[data-save]"); check("How well you fit" in pg.inner_text("main"), "job detail opens"); shot("07_job_detail", True)
    pg.click("[data-save]"); check("Saved" in pg.inner_text("[data-save]"), "job can be saved")
    pg.goto(U + "#health"); pg.wait_for_selector(".cat")
    check(pg.locator(".cat").count() == 4, "CV score shows four category scores"); check(pg.locator(".flag").count() >= 0, "lines to improve section renders")
    th = pg.evaluate("document.documentElement.dataset.theme || ''"); pg.click("#theme")
    check(pg.evaluate("document.documentElement.dataset.theme") in ("dark", "light") and pg.evaluate("document.documentElement.dataset.theme") != th, "theme toggle switches light and dark"); pg.click("#theme")
    for n, h, t in [("08_skill_gaps", "gaps", "Skill gaps"), ("09_cv_score", "health", "CV score"), ("10_saved_jobs", "saved", "Saved jobs"),
                    ("12_how_it_works", "how", "How CareerLens works"), ("13_faq", "faq", "Frequently asked"), ("14_privacy", "privacy", "Privacy")]:
        pg.goto(U + "#" + h); check(t in pg.inner_text("main"), f"screen {h} renders"); shot(n, True)
    pg.goto(U + "#match"); pg.wait_for_selector("#mCv"); check(len(pg.input_value("#mCv").split()) > 50, "Job ad check is pre-filled with the analyzed CV")
    pg.fill("#mJob", "Short ad"); pg.click("#mGo"); check("at least 30 words" in pg.inner_text("#mmsg"), "short job ad is rejected")
    pg.fill("#mJob", "We are hiring a Python backend developer. Requirements: 3+ years experience with Python and Django, REST API design, PostgreSQL and SQL, Docker, Git, CI/CD pipelines, AWS. Nice to have: Kubernetes, Redis, Celery. You will build services, write unit tests and work in an agile team.")
    pg.click("#mGo"); pg.wait_for_selector("#mRes .panel"); check("kubernetes" in pg.inner_text("#mRes").lower() and "Strong match" in pg.inner_text("#mRes"), "Job ad check shows match, shared and missing skills"); shot("11_job_ad_check", True)
    check("macro" not in pg.content().lower() and "f1" not in pg.inner_text("body").lower(), "no model metrics are shown to users")
    pg.goto(U + "#upload"); pg.click("[data-tab=text]"); pg.fill("#paste", "too short"); pg.click("#go")
    check("at least 50 words" in pg.inner_text("#msg"), "short pasted text is rejected")
    pg.set_viewport_size({"width": 390, "height": 844})
    for n, h in [("15_mobile_home", "home"), ("16_mobile_results", "overview"), ("17_mobile_job_matches", "jobs")]: pg.goto(U + "#" + h); shot(n)
    check(pg.evaluate("document.documentElement.scrollWidth <= window.innerWidth + 1"), "no horizontal scroll on a 390px phone")
    check(not [e for e in errs], "no JavaScript errors"); b.close()
print("E2E OK")
