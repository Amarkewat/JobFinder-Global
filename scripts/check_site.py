"""Read-only integration checks for a running JobFinder development server."""
from pathlib import Path
import os

import httpx
from bs4 import BeautifulSoup
from dotenv import dotenv_values


ROOT = Path(__file__).resolve().parents[1]
API = (os.environ.get("JOBFINDER_API") or dotenv_values(ROOT / ".env").get("JOBFINDER_API")
       or "http://127.0.0.1:8000").rstrip("/")
WEB = "http://localhost:3000"


def check_site(client):
    def get(path):
        url = WEB + path if path.startswith("/") else path
        response = client.get(url)
        print(response.status_code, url)
        if response.status_code != 200:
            raise SystemExit(f"Expected HTTP 200 for {url}")
        return response

    def page(path):
        main = BeautifulSoup(get(path).text, "html.parser").select_one("main")
        if not main or main.select_one('[role="alert"]') or "Page unavailable" in main.get_text():
            raise SystemExit(f"Missing page or unavailable API at {path}")
        return main

    health = get(API + "/health").json()
    if health.get("database") != "connected" or health.get("status") != "ok" or not health.get("revision"):
        raise SystemExit("SQLite health check failed")
    for path in ("/api/health", "/health"):
        if get(path).json() != health:
            raise SystemExit(f"The frontend {path} and backend health responses differ")
    if "JobFinder Global" not in get(API + "/docs").text:
        raise SystemExit("Unexpected API documentation")

    home = page("/")
    if not home.select_one('form[action="/jobs"] input[name="q"]') or not home.select_one('input[name="location"]'):
        raise SystemExit("Missing JobFinder search form")
    for resource in ("jobs", "companies"):
        page("/" + resource)
        endpoint = "/api/v1/" + resource + "?size=1"
        results = get(endpoint).json()
        if get(API + endpoint).json() != results:
            raise SystemExit(f"Proxy mismatch for {resource}")
        if results["items"]:
            page(f"/{resource}/{results['items'][0]['id']}")
    for path in ("account", "guides", "pricing", "saved", "contact", "about", "remote-jobs", "government-jobs",
                 "fresher-jobs", "private-jobs", "international-jobs", "internships", "experienced-jobs",
                 "external-search", "jobs?recent_days=1", "jobs?recent_days=1&date_basis=discovered"):
        page("/" + path)
    get("/api/v1/admin/stats")
    dashboard = page("/admin")
    links = {a["href"] for a in dashboard.select('a[href^="/admin/"]')}
    if not links:
        raise SystemExit("No admin sections found")
    for path in sorted(links):
        page(path)


if __name__ == "__main__":
    with httpx.Client(timeout=30, trust_env=False) as client:
        check_site(client)
