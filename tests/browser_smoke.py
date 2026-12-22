"""Exercise the production UI with a private SQLite file and two temporary local processes."""
from contextlib import contextmanager
import os
from pathlib import Path
import socket
import sqlite3
from datetime import datetime, timezone
import subprocess
import sys
import tempfile
import time
from urllib.parse import urlsplit

import httpx
from playwright.sync_api import expect, sync_playwright

ROOT = Path(__file__).resolve().parents[1]


def port():
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        return str(sock.getsockname()[1])


@contextmanager
def server(cmd, cwd, env, endpoint):
    process = subprocess.Popen(cmd, cwd=cwd, env=env)
    try:
        with httpx.Client(trust_env=False) as client:
            for _ in range(100):
                if process.poll() is not None:
                    raise RuntimeError("Test server exited")
                try:
                    if client.get(endpoint).status_code == 200:
                        break
                except httpx.HTTPError:
                    pass
                time.sleep(.15)
            else:
                raise RuntimeError("Test server failed to start")
        yield
    finally:
        process.terminate()
        process.wait(timeout=15)


def exercise(page, web, api, fixture_db):
    errors = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.on("console", lambda m: errors.append(m.text) if m.type in {"warning", "error"} else None)
    page.on("dialog", lambda d: d.accept())

    def isolate(route):
        # A production build has a fixed rewrite destination. Never send fixture
        # writes to that destination. Only forward to the temporary API.
        request = route.request
        url = urlsplit(request.url)
        if not request.url.startswith(web + "/"):
            route.abort()
        elif url.path.startswith("/api/"):
            target = "/health" if url.path == "/api/health" else url.path
            response = page.request.fetch(
                api + target + ("?" + url.query if url.query else ""),
                method=request.method, data=request.post_data_buffer,
                headers={"Origin": "http://localhost:3000", "Content-Type": "application/json"},
            )
            route.fulfill(response=response)
        elif request.method == "GET":
            route.continue_()
        else:
            route.abort()

    page.route("**/*", isolate)

    def go(path):
        response = page.goto(web + path, wait_until="networkidle")
        assert response.status == 200, (path, response.status)
        assert page.evaluate("document.documentElement.scrollWidth <= window.innerWidth"), path
        assert not errors, (path, errors)

    def click(text):
        page.get_by_role("button", name=text, exact=True).click()

    def add(section, label, values):
        go("/admin/" + section)
        click(label)
        for name, value in values.items():
            control = page.locator(f'dialog [name="{name}"]')
            if name in {"source_id", "company_id", "kind", "work_mode", "permitted_method", "evidence_quality"}:
                control.select_option(value)
            elif value is True:
                control.check()
            else:
                control.fill(value)
        click("Save")
        expect(page.get_by_text("Changes saved.")).to_be_visible()

    # Hold Next's bundles until the page has painted, then switch the OS
    # setting before hydration. React must reconcile the change without a flash.
    checked_paint = False

    def delay_scripts(route):
        nonlocal checked_paint
        if route.request.resource_type == "script":
            page.wait_for_function("performance.getEntriesByName('first-contentful-paint').length > 0")
            if not checked_paint:
                # Claim the check before any other Playwright call can service
                # a second bundle request.
                checked_paint = True
                assert page.evaluate("getComputedStyle(document.documentElement).colorScheme") == "dark"
                page.emulate_media(color_scheme="light")
        route.fallback()

    page.emulate_media(color_scheme="dark")
    page.route("**/_next/static/**", delay_scripts)
    go("/")
    page.unroute("**/_next/static/**", delay_scripts)
    assert checked_paint
    root = page.locator("html")
    expect(root).to_have_css("color-scheme", "light")
    page.emulate_media(color_scheme="dark")
    expect(root).to_have_css("color-scheme", "dark")
    click("Toggle dark mode")
    expect(root).to_have_css("color-scheme", "light")
    page.reload(wait_until="networkidle")
    expect(root).to_have_css("color-scheme", "light")
    click("Toggle dark mode")
    page.emulate_media(color_scheme="light")
    page.reload(wait_until="networkidle")
    expect(root).to_have_css("color-scheme", "dark")
    go("/admin")
    expect(page.get_by_role("heading", name="Founder control center")).to_be_visible()
    go("/admin/website-review")
    go("/admin/health")
    expect(page.locator("main .record")).to_contain_text("connected")
    add("companies", "Add company", dict(name="Browser fixture", website="https://browser.example"))
    add("sources", "Add source", dict(name="Source fixture", url="https://browser.example/jobs",
                                     kind="official", permitted_method="html_permitted"))
    add("permissions", "Add permission", dict(source_id="1", evidence_url="https://browser.example/terms",
                                               collection_allowed=True, reuse_allowed=True, storage_allowed=True,
                                               republication_allowed=True, commercial_reuse_allowed=True,
                                               attribution_requirements="Direct link", evidence_quality="explicit_written",
                                               notes="Test scope only"))
    add("career-sites", "Add career site", dict(company_id="1", source_id="1", url="https://browser.example/jobs", enabled=True))
    add("jobs", "Add job", dict(company_id="1", source_id="1", title="Isolated vacancy", location="Delhi",
                                apply_url="https://browser.example/apply", description="Browser test only", work_mode="remote",
                                source_url="https://browser.example/jobs", qualification="Degree", requisition_id="FX1",
                                posted_at=datetime.now(timezone.utc).date().isoformat()))
    go("/admin/verification")
    click("Check evidence")
    expect(page.get_by_text("Unconfirmed employer or application", exact=True)).to_be_visible()
    # Supply offline identity evidence only in this run's isolated SQLite fixture.
    assert httpx.post(api + "/api/v1/admin/jobs/1/verify", json={}).status_code == 409
    with sqlite3.connect(fixture_db) as conn:
        conn.execute("UPDATE companies SET website_status='verified', company_status='verified', "
                     "verification_evidence='Fixture identity check', last_verified_at=CURRENT_TIMESTAMP WHERE id=1")
        conn.execute("UPDATE career_sites SET verification_status='verified', employer_relationship='same_domain', "
                     "last_verified_at=CURRENT_TIMESTAMP WHERE id=1")
    httpx.post(api + "/api/v1/admin/sources/1/toggle", json={"enabled": True}).raise_for_status()
    go("/admin/verification")
    click("Verify")
    expect(page.get_by_text("Changes saved.")).to_be_visible()
    click("Verified")
    click("Add to queue")
    expect(page.get_by_text("Changes saved.")).to_be_visible()
    go("/admin/publishing-queue")
    click("Publish")
    expect(page.get_by_text("Changes saved.")).to_be_visible()
    go("/")
    page.locator('[name="q"]').fill("Isolated")
    click("Search jobs")
    page.get_by_text("Isolated vacancy").click()
    expect(page.get_by_text("Browser test only")).to_be_visible()
    click("Save job")
    go("/saved")
    expect(page.get_by_text("Isolated vacancy")).to_be_visible()
    go("/companies/1")
    expect(page.get_by_text("Isolated vacancy")).to_be_visible()
    add("blocks", "Block website", dict(host="browser.example", reason="Testing visibility"))
    go("/remote-jobs")
    expect(page.get_by_text("No matching jobs")).to_be_visible()
    go("/admin/blocks")
    click("Unblock")
    expect(page.get_by_text("Changes saved.")).to_be_visible()
    page.set_viewport_size({"width": 390, "height": 844})
    go("/remote-jobs")
    expect(page.get_by_text("Isolated vacancy")).to_be_visible()
    go("/admin")
    expect(page.get_by_text("Automatic publishing", exact=True)).to_be_visible()
    go("/admin/settings")
    click("Edit settings")
    page.locator('[name="page_size"]').fill("8")
    click("Save")
    expect(page.get_by_text("Changes saved.")).to_be_visible()
    go("/contact")
    page.locator('[name="email"]').fill("fixture@browser.example")
    page.locator('[name="message"]').fill("Temporary browser test")
    click("Submit message")
    expect(page.get_by_text("Your message was saved in the local admin inbox.")).to_be_visible()
    go("/admin/messages")
    expect(page.get_by_text("fixture@browser.example", exact=False).first).to_be_visible()

    # Verify Phase 2 & Phase 3.1B admin sections & public filters render cleanly on desktop and mobile
    go("/admin/verification")
    expect(page.get_by_role("button", name="Quarantined")).to_be_visible()
    expect(page.get_by_label("Missing employer evidence")).to_be_visible()
    page.get_by_role("button", name="Quarantined").click()
    expect(page.get_by_text("No records here yet")).to_be_visible()
    go("/admin/duplicates")
    go("/admin/automation")
    expect(page.get_by_text("Scheduler: Disabled", exact=False)).to_be_visible()
    go("/admin/sources")
    expect(page.get_by_text("Scan Now", exact=False).first).to_be_visible()
    click("Import 55 Candidates")
    expect(page.get_by_text("55 imported", exact=False).first).to_be_visible()
    go("/admin/job-imports")
    expect(page.get_by_text("Enter factual vacancy manually", exact=False)).to_be_visible()
    go("/admin/companies")
    expect(page.get_by_role("button", name="Enrich offline & score")).to_be_visible()
    click("Enrich offline & score")
    expect(page.get_by_text("Offline enrichment complete", exact=False)).to_be_visible()
    click("Discovery Batches")
    expect(page.get_by_role("button", name="Queue batch")).to_be_visible()
    click("Queue batch")
    expect(page.get_by_text("Priority batch", exact=False).first).to_be_visible()
    expect(page.get_by_label("Filter by priority tier")).to_be_visible()
    go("/admin/acquisition")
    expect(page.get_by_text("Data Acquisition Metrics", exact=False)).to_be_visible()
    expect(page.get_by_text("IIT Madras Research Park", exact=False).first).to_be_visible()
    click("ATS Matrix & Onboarding")
    expect(page.get_by_text("21-Platform ATS Integration", exact=False)).to_be_visible()
    expect(page.get_by_text("Recruitee", exact=False)).to_be_visible()
    click("Permission Templates")
    expect(page.get_by_text("Zero Auto-Send", exact=False)).to_be_visible()
    page.get_by_label("Target company ID").fill("1")
    click("Save Draft")
    expect(page.get_by_text("Saved draft permission request", exact=False)).to_be_visible()
    go("/jobs")
    expect(page.get_by_label("Filter by qualification")).to_be_visible()
    expect(page.get_by_label("Filter by role category")).to_be_visible()
    expect(page.get_by_label("Minimum salary")).to_be_visible()
    expect(page.get_by_label("Posted since")).to_be_visible()
    expect(page.get_by_text("Also search external job platforms")).to_be_visible()
    go("/internships")
    expect(page.get_by_role("heading", name="Internships")).to_be_visible()
    go("/experienced-jobs")
    expect(page.get_by_role("heading", name="Experienced jobs")).to_be_visible()
    go("/admin/sources")
    expect(page.get_by_text("Scan Now — Authorized Collection", exact=False)).to_be_visible()
    go("/admin/job-imports")
    expect(page.get_by_text("Enter factual vacancy manually", exact=False)).to_be_visible()
    go("/external-search?q=python&location=Pune")
    expect(page.get_by_role("link", name="Search on LinkedIn Jobs")).to_be_visible()
    expect(page.get_by_role("link", name="Search on Freshersworld")).to_be_visible()
    # The test backend intercepts HTTP at the provider boundary. Exercise the real
    # lifespan, scheduler, SQLite triggers, Next server rendering and browser timer.
    subprocess.run([sys.executable, "-m", "tests.browser_feed"], cwd=ROOT, check=True,
                   env=dict(os.environ, JOBFINDER_DB=fixture_db))
    go("/")
    vacancy = page.get_by_role("link", name="Isolated Zephyr Fixture")
    expect(vacancy).to_have_count(0)
    page.evaluate("window.feedDocument = 1")
    controls = api + "/api/v1/admin/automation/local/"
    httpx.post(controls + "start", json={}).raise_for_status()
    expect(vacancy).to_be_visible(timeout=35000)
    assert page.evaluate("window.feedDocument") == 1
    go("/jobs?q=Zephyr")
    expect(vacancy).to_be_visible()
    assert httpx.get(api + "/api/v1/jobs?q=Zephyr&scope=public").json()["total"] == 0
    go("/admin/automation")
    section = page.get_by_role("region", name="Private scans")
    for label in ("Pause", "Resume", "Stop Automation"):
        section.get_by_role("button", name=label, exact=True).click()
    expect(section.get_by_role("button", name="Start Automation")).to_be_visible()
    assert not errors, errors
    print("Scheduled local homepage refresh, FTS and public isolation passed.")
    from secrets import token_urlsafe
    fixture = httpx.get(api+"/api/v1/jobs?q=Zephyr").json()["items"][0]
    go("/jobs/"+str(fixture["id"]))
    assert not page.locator('script[type="application/ld+json"]').count()
    go("/account?job="+str(fixture["id"]))
    click("Create account")
    page.get_by_label("Email", exact=True).fill("career@example.org")
    page.get_by_label("Passphrase", exact=False).fill(token_urlsafe(18))
    click("Register locally")
    click("Save to tracker")
    expect(page.get_by_text("Progress", exact=False).first).to_be_visible()
    click("Resume")
    page.get_by_label("Full name").fill("Example Member")
    page.get_by_label("Target role").fill("Analyst")
    page.get_by_label("Skills", exact=True).fill("Python")
    click("Save resume")
    expect(page.locator(".paper")).to_contain_text("Example Member")
    page.emulate_media(media="print")
    expect(page.locator(".paper")).to_be_visible()
    expect(page.get_by_role("button", name="Save resume")).to_be_hidden()
    assert page.pdf(format="A4").startswith(b"%PDF")
    page.emulate_media(media="screen")
    click("Alerts")
    page.get_by_label("Job title contains").fill("Zephyr")
    page.get_by_label("Enable in-app matches",exact=False).check()
    click("Save preferences")
    expect(page.get_by_role("link", name="Isolated Zephyr Fixture", exact=False)).to_be_visible()
    click("Compare")
    page.get_by_label("Job description").fill("Python reporting and analysis")
    click("Compare locally")
    expect(page.get_by_text("Matches · python")).to_be_visible()
    click("Hiring")
    expect(page.get_by_role("heading",name="Employer access")).to_be_visible()
    assert page.evaluate("document.documentElement.scrollWidth <= window.innerWidth")
    click("Sandbox")
    click("Start 24-hour Premium trial")
    expect(page.get_by_text("Current plan · Premium", exact=False)).to_be_visible()
    click("Simulate purchase or renewal")
    click("Simulate refund")
    expect(page.get_by_text("Refunded")).to_be_visible()
    assert page.evaluate("document.documentElement.scrollWidth <= window.innerWidth")
    click("Sign out")
    expect(page.get_by_role("button",name="Sign in",exact=True)).to_be_visible()
    go("/guides")
    assert "/jobs/"+str(fixture["id"]) not in page.request.get(web+"/sitemap.xml").text()
    assert not errors, errors
    print("Isolated local account, tracker, resume, matching, trial, sandbox refund and sitemap passed.")
    print("Browser workflow passed on desktop and mobile.")


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as tmp:
        a, w = port(), port()
        api, web = "http://127.0.0.1:" + a, "http://127.0.0.1:" + w
        env = dict(os.environ, JOBFINDER_DB=str(Path(tmp) / "test.db"), JOBFINDER_API=api,
                   NEXT_TELEMETRY_DISABLED="1")
        subprocess.run([sys.executable, "-m", "alembic", "upgrade", "head"], cwd=ROOT, env=env, check=True)
        with server([sys.executable, "-m", "uvicorn", "tests.browser_feed:app", "--port", a, "--host",
                     "127.0.0.1", "--no-access-log", "--no-proxy-headers"], ROOT, env, api+"/health"), server(
                ["node", "node_modules/next/dist/bin/next", "start", "--hostname", "127.0.0.1", "--port", w],
                ROOT/"frontend", env, web+"/"), sync_playwright() as pw:
            browser = pw.chromium.launch(channel="chrome")
            try:
                exercise(browser.new_page(service_workers="block"), web, api, env["JOBFINDER_DB"])
            finally:
                browser.close()
