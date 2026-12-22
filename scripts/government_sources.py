"""Register inert candidates, the reviewed Goa manual grant, and match authorized municipal employers."""
import argparse

from sqlalchemy import select

from backend.app.automation.catalog import SWEDEN
from backend.app.database import open_session
from backend.app.government.engine import classify_municipal
from backend.app.government.inbox import directory
from backend.app.government.registry import candidates, install
from backend.app.models import Job
from backend.app.safety import local_visible


def setup(db):
    install(db)
    return sum(classify_municipal(db, job) for job in db.scalars(
        select(Job).where(Job.source_url == SWEDEN, local_visible())))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--apply", action="store_true")
    args = parser.parse_args()
    print("Registry entries", len(list(candidates())))
    if args.apply:
        directory().mkdir(mode=0o700,parents=True,exist_ok=True)
        with open_session() as db:
            print("Municipal employer matches", setup(db))
            db.commit()
