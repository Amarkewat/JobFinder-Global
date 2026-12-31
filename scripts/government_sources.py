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


def setup(db, reviewed_pib=False, reviewed_ssb=False, reviewed_port=False):
    install(db, reviewed_pib=reviewed_pib, reviewed_ssb=reviewed_ssb, reviewed_port=reviewed_port)
    return sum(classify_municipal(db, job) for job in db.scalars(
        select(Job).where(Job.source_url == SWEDEN, local_visible())))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--apply", action="store_true")
    parser.add_argument("--reviewed-pib", action="store_true",
                        help="Include first-party UPSC releases on new manual PIB registration only")
    parser.add_argument("--reviewed-ssb", action="store_true",
                        help="Include first-party SSB advertisements on new manual registration only")
    parser.add_argument("--reviewed-port",action="store_true",
                        help="First-party Mumbai Port board facts with credit and no hyperlinks on initial registration")
    args = parser.parse_args()
    print("Registry entries", len(list(candidates())))
    if args.apply:
        directory().mkdir(mode=0o700,parents=True,exist_ok=True)
        with open_session() as db:
            print("Municipal employer matches", setup(db, args.reviewed_pib, args.reviewed_ssb,args.reviewed_port))
            db.commit()
