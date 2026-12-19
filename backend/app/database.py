from datetime import datetime, timezone
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict
from sqlalchemy import URL, create_engine, event
from sqlalchemy.orm import DeclarativeBase, Session

ROOT = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=ROOT / ".env", extra="ignore")
    jobfinder_db: Path = Path("data/jobfinder.sqlite3")


def now() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


class Base(DeclarativeBase):
    pass


def make_engine(path: Path):
    path.parent.mkdir(parents=True, exist_ok=True)
    db = create_engine(URL.create("sqlite", database=str(path)), pool_size=3,
                       max_overflow=2, connect_args={"check_same_thread": False, "timeout": 5})

    @event.listens_for(db, "connect")
    def configure(conn, _):
        conn.execute("PRAGMA foreign_keys=ON")
        conn.execute("PRAGMA busy_timeout=10000")
        conn.execute("PRAGMA journal_mode=WAL")
        conn.execute("PRAGMA synchronous=NORMAL")
        # Take control of transactions, including DDL, on Python 3.12.
        conn.isolation_level = None

    @event.listens_for(db, "begin")
    def begin(conn):
        conn.exec_driver_sql("BEGIN")

    return db


db_path = (ROOT / Settings().jobfinder_db).resolve()
engine = make_engine(db_path)


def open_session() -> Session:
    """Create a standalone session bound to the current module engine (test-friendly)."""
    return Session(engine, expire_on_commit=False)


def session():
    with Session(engine, expire_on_commit=False) as db:
        yield db
