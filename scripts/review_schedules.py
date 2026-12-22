"""Terminal-only recheck of selected transport holds after operator review of source terms."""
import argparse
import asyncio


from backend.app.automation.feeds import earliest, require_feed
from backend.app.database import now, open_session
from backend.app.models import AppSettings, LocalSchedule, ScanJob
from backend.app.net import SafeHttpClient
from backend.app.review import log


def reviewed(db, item):
    if not item or not item.suspended or item.last_error not in {"SSRFBlockedError", "PermissionError"}:
        raise PermissionError("Not a transport hold")
    settings = db.get(AppSettings, 1)
    if settings.emergency_stop or settings.local_automation != "paused":
        raise PermissionError("Pause private scanning before a recheck")
    scan = db.get(ScanJob, item.scan_id)
    if not scan or scan.status != "failed" or scan.source_id != item.source_id or scan.notes != item.last_error:
        raise PermissionError("Review the operator hold or mismatched history")
    # Never clear the persisted flag unless the original grant and current checks pass.
    shadow = LocalSchedule(source_id=item.source_id, permission_id=item.permission_id,
                           grant_digest=item.grant_digest, endpoint=item.endpoint, suspended=False)
    return require_feed(db, shadow)


async def review(ids, apply):
    with open_session() as db:
        def guard(url):
            if url != robots:
                raise PermissionError("Unexpected robots redirect")
        client = SafeHttpClient(db=db, before_request=guard, max_requests=10)
        for key in sorted(set(ids)):
            try:
                with open_session() as session:
                    item = session.get(LocalSchedule, key)
                    src = reviewed(session, item)
                    robots = "https://" + src.host + "/robots.txt"
                    endpoint, scan_id = item.endpoint, item.scan_id
                    rpm = min(src.permission.rate_limit_rpm, 2)
                check = await client.check_robots(endpoint, rpm=rpm)
                if not check.allowed or check.status not in ("partial", "allowed"):
                    print(key, "Hold retained", check.status)
                    continue
                with open_session() as session:
                    item = session.get(LocalSchedule, key)
                    src = reviewed(session, item)
                    if item.scan_id != scan_id or item.endpoint != endpoint:
                        raise PermissionError("Source changed")
                    item.suspended = False
                    item.next_run_at = max(now(), item.next_run_at, earliest(item, src))
                    log(session, "source", key, "transport_review", "held", "eligible",
                        robots=check.status, previous=item.last_error)
                    # Last failure and delay stay in history until a real success.
                    item.last_error = None
                    if apply:
                        session.commit()
                    print(key, "Rechecked" if apply else "Eligible", check.status)
            except PermissionError as error:
                print(key, "Hold retained", type(error).__name__)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=int, nargs="+")
    parser.add_argument("--apply", action="store_true")
    args = parser.parse_args()
    asyncio.run(review(args.source, args.apply))
