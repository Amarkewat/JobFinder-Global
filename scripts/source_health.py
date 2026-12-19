"""One bounded, operator-invoked validation pass. Never enable a source."""
import asyncio
from collections import Counter
from sqlalchemy import select
from backend.app.database import open_session, now
from backend.app.models import Source
from backend.app.data.candidate_sources import CANDIDATE_SOURCES, validate_candidate_source
from backend.app.net import SafeHttpClient
from backend.app.safety import website


async def main():
    with open_session() as db:
        urls = [website(c.url) for c in CANDIDATE_SOURCES]
        ids = list(db.scalars(select(Source.id).where(Source.url.in_(urls)).order_by(Source.id)))
    gate = asyncio.Semaphore(4)

    async def check(key):
        async with gate:
            with open_session() as db:
                src = db.get(Source, key)
                before = src.availability_status
                db.expunge(src)
                db.rollback()
                client = SafeHttpClient(db=db)
                try:
                    # Avoid keeping a read transaction open during DNS/HTTP.
                    await asyncio.wait_for(validate_candidate_source(db, src, client), timeout=45)
                except TimeoutError:
                    src.availability_status = "error"
                    src.validation_notes = "Health probe timed out"
                    src.last_validated_at = now()
                current = db.get(Source, key)
                if current.url != src.url:
                    raise ValueError("Source changed during health check")
                for attr in ("availability_status", "validation_notes", "last_validated_at"):
                    setattr(current, attr, getattr(src, attr))
                db.commit()
                note = (src.validation_notes or "").replace("|", "/").replace("\n", " ")
                print(src.host, src.availability_status, flush=True)
                return src.host, before, src.availability_status, note

    rows = await asyncio.gather(*(check(key) for key in ids))
    from pathlib import Path
    with Path("docs/SOURCE_HEALTH.md").open("w") as f:
        print("# Source health\n\nChecked", now().isoformat(), "UTC. Candidate registry only. DNS and robots policy, then HTTPS HEAD where allowed. External links receive DNS only. Reachability is not permission or proof of job extraction.\n", file=f)
        print(", ".join(f"{k} {n}" for k, n in sorted(Counter(r[2] for r in rows).items())), file=f)
        print("\n| Domain | Previous | Latest | Evidence |\n|---|---|---|---|", file=f)
        for row in rows:
            print("|", " | ".join(row), "|", file=f)


if __name__ == "__main__":
    asyncio.run(main())
