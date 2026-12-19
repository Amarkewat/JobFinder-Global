"""Operator-run CC0 directory import. Keep only business identity and locality."""
import argparse
from collections import defaultdict
import asyncio
import json
from pathlib import Path
import re
from urllib.parse import urlencode

from sqlalchemy import select

from backend.app.database import db_path, now, open_session
from backend.app.discovery.india_geo import CITY_TO_STATE, normalize_indian_state
from backend.app.models import Company, CompanyDiscoveryRun
from backend.app.net import SafeHttpClient

BASE = "https://api.gleif.org/api/v1/lei-records"
SOURCE = "GLEIF CC0"
PRIORITIES = ("Mumbai", "Navi Mumbai", "Thane", "Pune", "Bengaluru", "Hyderabad",
              "Chennai", "Delhi", "New Delhi", "Noida", "Gurugram", "Ahmedabad",
              "Surat", "Kolkata", "Nagpur", "Nashik")
GOALS = (100, 500, 1000, 5000, 10000)


def project(record, snapshot):
    data = record["attributes"]
    entity = data["entity"]
    address = entity["legalAddress"]
    name = " ".join(entity["legalName"]["name"].split())
    lei = record["id"]
    if (entity["status"] != "ACTIVE" or address.get("country") != "IN"
            or entity.get("jurisdiction") != "IN" or entity["legalForm"]["id"] != "YSP9"
            or not re.search(r"\b(?:PVT\.?|PRIVATE)\s+(?:LTD\.?|LIMITED)$", name, re.I)
            or not re.fullmatch("[A-Z0-9]{20}", lei) or not 2 <= len(name) <= 160):
        return None
    city = " ".join((address.get("city") or "").split())
    city = CITY_TO_STATE.get(city.lower(), (city.title(),))[0] or None
    state = normalize_indian_state((address.get("region") or "").removeprefix("IN-"))
    return dict(name=name, city=city, state=state, country="IN", sector="private",
                discovery_source=SOURCE, discovery_metadata=json.dumps({
                    "url": BASE + "/" + lei, "lei": lei, "license": "CC0-1.0",
                    "snapshot": snapshot, "imported_at": now().isoformat(), "status": "discovered"}))


async def download(folder, goal, max_pages):
    folder.mkdir(parents=True, exist_ok=True, mode=0o700)
    seen = {r["name"].casefold() for p in folder.glob("*.json") for r in json.loads(p.read_text())}
    with open_session() as db:
        client = SafeHttpClient(db=db)
        if not (await client.check_robots(BASE, rpm=20)).allowed:
            raise PermissionError("Directory access restricted")
        for page in range(1, max_pages + 1):
            part = folder / f"private-{page:05}.json"
            if not part.exists():
                query = urlencode({"filter[entity.legalAddress.country]": "IN",
                                   "filter[entity.status]": "ACTIVE", "filter[entity.legalForm]": "YSP9",
                                   "sort": "entity.legalName", "page[size]": 200, "page[number]": page})
                res = await client.fetch(BASE + "?" + query, rpm=20, same_host=True)
                body = json.loads(res.text)
                snapshot = body["meta"]["goldenCopy"]["publishDate"]
                if not body.get("data"):
                    break
                rows = [row for r in body["data"] if (row := project(r, snapshot))]
                tmp = part.with_suffix(".partial")
                tmp.write_text(json.dumps(rows))
                tmp.replace(part)
            seen.update(r["name"].casefold() for r in json.loads(part.read_text()))
            print("Page", page, "unique active private limited companies", len(seen), flush=True)
            if len(seen) >= goal + 10:
                break


def insert(folder, goal):
    with open_session() as db:
        existing = {n.casefold() for n in db.scalars(select(Company.name))}
        seen = {json.loads(m)["lei"] for m in db.scalars(select(Company.discovery_metadata)
                .where(Company.discovery_source == SOURCE))}
        rows = [r for p in sorted(folder.glob("*.json")) for r in json.loads(p.read_text())]
        if not rows:
            raise ValueError("Stage GLEIF pages first")
        identities = defaultdict(set)
        for row in rows:
            identities[row["name"].casefold()].add(json.loads(row["discovery_metadata"])["lei"])
            if row["state"] == "DH":
                row["state"] = normalize_indian_state("DN")
        # Conflicting names need operator review, not a silent merge.
        rows = [r for r in rows if len(identities[r["name"].casefold()]) == 1]
        rows.sort(key=lambda r: PRIORITIES.index(r["city"]) if r["city"] in PRIORITIES else len(PRIORITIES))
        total = len(seen)
        for milestone in GOALS:
            if total >= milestone or milestone > goal:
                continue
            run = CompanyDiscoveryRun(adapter_name="gleif_india", country="IN", notes="GLEIF CC0, active private limited companies")
            for row in rows:
                lei = json.loads(row["discovery_metadata"])["lei"]
                if lei in seen or row["name"].casefold() in existing:
                    continue
                existing.add(row["name"].casefold())
                seen.add(lei)
                meta = json.loads(row["discovery_metadata"])
                meta["imported_at"] = now().isoformat()
                db.add(Company(**(row | {"discovery_metadata": json.dumps(meta)})))
                if len(seen) >= milestone:
                    break
            run.discovered_count = run.inserted_count = len(seen) - total
            run.cursor = str(len(seen))
            run.status = "completed"
            run.finished_at = now()
            db.add(run)
            db.commit()
            total = len(seen)
            print("Imported total", total)
            if total < milestone:
                break


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--goal", type=int, choices=GOALS, default=100)
    parser.add_argument("--pages", type=int, default=200)
    parser.add_argument("--apply", action="store_true", help="Import previously downloaded local pages only")
    args = parser.parse_args()
    folder = db_path.parent / "imports" / "gleif-in"
    if args.apply:
        insert(folder, args.goal)
    else:
        asyncio.run(download(folder, args.goal, args.pages))
