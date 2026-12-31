"""Local aggregate diagnostics. Never edit exclusions, return job rows or simulate public visibility."""
from sqlalchemy import func, literal, literal_column, select, text, or_
from sqlalchemy.orm import selectinload

from ..models import Block, Company, Job, Source
from ..safety import local_visible


def _counts(db, exclusion=None):
    query = select(Job.source_id, func.count()).where(local_visible()).group_by(Job.source_id)
    if exclusion is not None:
        # SQLite scopes this alternate block list to this single SELECT. Keep every
        # other block, grant and freshness check identical to the live search.
        retained = select(literal_column("id"), literal_column("host")).select_from(
            text("main.blocked_websites"))
        if exclusion == "all":
            retained = retained.where(False)
        else:
            retained = retained.where(literal_column("id") != exclusion)
        query = query.add_cte(retained.cte("blocked_websites"))
    return dict(db.execute(query).all())


def report(db):
    baseline = _counts(db)
    all_clear = _counts(db, "all")
    rows = []
    for block in db.scalars(select(Block).order_by(Block.created_at, Block.id)):
        host = block.host
        def matches(value):
            return (value == host) | value.like(literal("%.") + host)
        affected = dict(db.execute(select(Job.source_id, func.count()).select_from(Job)
            .join(Source, Job.source_id == Source.id).join(Company, Job.company_id == Company.id)
            .where(Job.visibility_scope == "private_local",
                   or_(matches(Job.apply_host), matches(Company.official_domain), matches(Source.host)))
            .group_by(Job.source_id)).all())
        after = _counts(db, block.id) if affected else baseline
        sources = []
        for src in db.scalars(select(Source).options(selectinload(Source.permission)).where(
                or_(Source.id.in_(affected), matches(Source.host))).order_by(Source.name)):
            p = src.permission
            sources.append(dict(id=src.id, name=src.name, enabled=src.enabled, status=src.status,
                method=src.permitted_method, matched=affected.get(src.id, 0),
                hidden=max(0, after.get(src.id, 0)-baseline.get(src.id, 0)),
                grant=None if not p else dict(collection=p.collection_allowed, storage=p.storage_allowed,
                    display=p.local_display_allowed, reuse=p.reuse_allowed, public=p.republication_allowed,
                    commercial=p.commercial_reuse_allowed, robots=p.robots_status, expires=p.expires_on,
                    revoked=p.revoked_at, evidence=p.evidence_url)))
        rows.append(dict(id=block.id, host=host, reason=block.reason, blocked=block.created_at,
                         matched=sum(affected.values()), hidden=sum(s["hidden"] for s in sources),
                         sources=sources))
    return dict(visible=sum(baseline.values()), hidden=sum(all_clear.values())-sum(baseline.values()),
                domains=rows)


def affected_records(db, block, offset):
    """Operator diagnostics only. Keep excluded text, descriptions and URLs out of the response."""
    def matches(value):
        return (value==block.host) | value.like(literal("%.")+block.host)
    query=(select(Job.id,Job.state,Job.last_checked_at,Job.deadline,Source.name,
                  matches(Job.apply_host),matches(Source.host),matches(Company.official_domain),
                  Source.last_scanned_at,Source.availability_status)
           .select_from(Job).join(Source,Job.source_id==Source.id).join(Company,Job.company_id==Company.id)
           .where(Job.visibility_scope=="private_local",
                  or_(matches(Job.apply_host),matches(Source.host),matches(Company.official_domain)))
           .order_by(Job.id).offset(offset).limit(26))
    rows=db.execute(query).all()
    return dict(more=len(rows)>25, items=[
        dict(id=r[0],state=r[1],checked=r[2],deadline=r[3],source=r[4],
             matched=[kind for kind,hit in zip(("application","source","employer"),r[5:8]) if hit],
             source_checked=r[8],availability=r[9]) for r in rows[:25]])
