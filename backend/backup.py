from contextlib import closing
from datetime import datetime, timezone
import sqlite3

from .app.database import ROOT, db_path

def create_backup(db_path=db_path):
    if not db_path.is_file():
        raise SystemExit("Initialize the database first.")
    folder = db_path.parent / "backups"
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / datetime.now(timezone.utc).strftime("jobfinder-%Y%m%dT%H%M%S%fZ.sqlite3")
    path.touch(mode=0o600, exist_ok=False)
    with closing(sqlite3.connect(db_path.as_uri()+"?mode=ro", uri=True)) as src, closing(sqlite3.connect(path)) as dest:
        src.backup(dest)
        if dest.execute("PRAGMA integrity_check").fetchone()[0] != "ok":
            raise SystemExit("Backup failed integrity check")
    return path


if __name__ == "__main__":
    print(create_backup())
