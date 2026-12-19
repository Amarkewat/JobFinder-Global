from datetime import date, datetime

from sqlalchemy import CheckConstraint, ForeignKey, Index, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .database import Base, now


class Record(Base):
    __abstract__ = True
    id: Mapped[int] = mapped_column(primary_key=True)
    created_at: Mapped[datetime] = mapped_column(default=now)


class Company(Record):
    __tablename__ = "companies"
    __table_args__ = (CheckConstraint("sector IN ('government','private')"),)
    name: Mapped[str] = mapped_column(String(160, collation="NOCASE"), unique=True)
    sector: Mapped[str] = mapped_column(index=True)
    country: Mapped[str] = mapped_column(String(2), index=True)
    website: Mapped[str] = mapped_column(unique=True)
    description: Mapped[str] = mapped_column(Text)
    jobs: Mapped[list["Job"]] = relationship(back_populates="company", passive_deletes="all")
    careers: Mapped[list["CareerSite"]] = relationship(back_populates="company", passive_deletes="all")


class Source(Record):
    __tablename__ = "sources"
    __table_args__ = (CheckConstraint("kind IN ('official','third_party','ats','rss','api')"),)
    name: Mapped[str] = mapped_column(String(160, collation="NOCASE"), unique=True)
    kind: Mapped[str] = mapped_column(index=True)
    url: Mapped[str] = mapped_column(unique=True)
    host: Mapped[str] = mapped_column(index=True)
    enabled: Mapped[bool]
    permission: Mapped["Permission | None"] = relationship(back_populates="source", passive_deletes="all")


class Permission(Record):
    __tablename__ = "permissions"
    source_id: Mapped[int] = mapped_column(ForeignKey("sources.id", ondelete="CASCADE"), unique=True)
    collection_allowed: Mapped[bool]
    reuse_allowed: Mapped[bool]
    evidence_url: Mapped[str]
    notes: Mapped[str]
    expires_on: Mapped[date | None]
    source: Mapped[Source] = relationship(back_populates="permission")


class CareerSite(Record):
    __tablename__ = "career_sites"
    company_id: Mapped[int] = mapped_column(ForeignKey("companies.id"), index=True)
    source_id: Mapped[int] = mapped_column(ForeignKey("sources.id"), index=True)
    url: Mapped[str] = mapped_column(unique=True)
    host: Mapped[str] = mapped_column(index=True)
    enabled: Mapped[bool]
    company: Mapped[Company] = relationship(back_populates="careers")


class Block(Record):
    __tablename__ = "blocked_websites"
    host: Mapped[str] = mapped_column(unique=True)
    reason: Mapped[str]


class Job(Record):
    __tablename__ = "jobs"
    __table_args__ = (
        CheckConstraint("state IN ('pending','verified','queued','published','rejected','archived')"),
        CheckConstraint("work_mode IN ('onsite','hybrid','remote')"),
        Index("ix_jobs_feed", "state", "published_at"),
        Index("ix_jobs_country_mode", "country", "work_mode"),
    )
    company_id: Mapped[int] = mapped_column(ForeignKey("companies.id"), index=True)
    source_id: Mapped[int] = mapped_column(ForeignKey("sources.id"), index=True)
    title: Mapped[str] = mapped_column(String(180), index=True)
    location: Mapped[str]
    country: Mapped[str] = mapped_column(String(2))
    work_mode: Mapped[str]
    employment_type: Mapped[str]
    is_fresher: Mapped[bool] = mapped_column(index=True)
    description: Mapped[str] = mapped_column(Text)
    apply_url: Mapped[str] = mapped_column(unique=True)
    apply_host: Mapped[str] = mapped_column(index=True)
    deadline: Mapped[date | None] = mapped_column(index=True)
    state: Mapped[str] = mapped_column(default="pending")
    verified_at: Mapped[datetime | None]
    published_at: Mapped[datetime | None]
    company: Mapped[Company] = relationship(back_populates="jobs")
    source: Mapped[Source] = relationship()


class QueueItem(Record):
    __tablename__ = "publishing_queue"
    job_id: Mapped[int] = mapped_column(ForeignKey("jobs.id", ondelete="CASCADE"), unique=True)
    job: Mapped[Job] = relationship()


class Scan(Record):
    __tablename__ = "scans"
    __table_args__ = (CheckConstraint("result IN ('success','failed','skipped')"),
                      CheckConstraint("found >= 0"), Index("ix_scans_recent", "source_id", "created_at"))
    source_id: Mapped[int] = mapped_column(ForeignKey("sources.id"))
    result: Mapped[str]
    found: Mapped[int]
    notes: Mapped[str]


class AppSettings(Base):
    __tablename__ = "settings"
    __table_args__ = (CheckConstraint("id = 1"), CheckConstraint("page_size BETWEEN 1 AND 50"))
    id: Mapped[int] = mapped_column(primary_key=True)
    publishing_enabled: Mapped[bool]
    page_size: Mapped[int]


class Message(Record):
    __tablename__ = "messages"
    email: Mapped[str]
    message: Mapped[str] = mapped_column(Text)
