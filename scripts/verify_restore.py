"""Restore a local JobFinder backup to a fresh private directory. Never replace the running DB."""
import argparse
from contextlib import closing
from pathlib import Path
import sqlite3
import tempfile


def check(connection):
    if connection.execute("PRAGMA integrity_check").fetchall()!=[("ok",)]:
        raise ValueError("SQLite integrity failed")
    if connection.execute("PRAGMA foreign_key_check").fetchone():
        raise ValueError("Foreign key violation")
    if connection.execute("SELECT id FROM jobs EXCEPT SELECT rowid FROM job_fts").fetchone() or connection.execute(
            "SELECT rowid FROM job_fts EXCEPT SELECT id FROM jobs").fetchone():
        raise ValueError("Job and search index IDs disagree")
    connection.execute("INSERT INTO job_fts(job_fts) VALUES ('integrity-check')")
    connection.rollback()
    revision=connection.execute("SELECT version_num FROM alembic_version").fetchone()
    if not revision:
        raise ValueError("Missing migration version")
    return revision[0], connection.execute("SELECT count(*) FROM jobs").fetchone()[0]


def restore(folder, name, keep=False):
    folder=Path(folder).absolute()
    if folder.resolve()!=folder or Path(name).name!=name or not name.startswith("jobfinder-") or not name.endswith(".sqlite3"):
        raise ValueError("Choose a backup filename from the local backups directory")
    backup=folder/name
    if backup.is_symlink() or not backup.is_file():
        raise ValueError("Expected a regular SQLite backup")
    with tempfile.TemporaryDirectory(prefix="verify-",dir=folder) as work:
        path=Path(work)/"recovered.sqlite3"
        path.touch(mode=0o600,exist_ok=False)
        with closing(sqlite3.connect(backup.as_uri()+"?mode=ro",uri=True)) as source, closing(sqlite3.connect(path)) as db:
            source.backup(db)
            revision,count=check(db)
            if (source.execute("SELECT version_num FROM alembic_version").fetchone()!=(revision,) or
                    source.execute("SELECT count(*) FROM jobs").fetchone()!=(count,)):
                raise ValueError("Recovered database differs from source")
        result=None
        if keep:
            result=Path(tempfile.mkdtemp(prefix="recovery-",dir=folder))/path.name
            path.rename(result)
        return revision,count,result


if __name__=="__main__":
    from backend.app.database import db_path
    args=argparse.ArgumentParser(description=__doc__)
    args.add_argument("backup_name",help="Filename only, without directory")
    args.add_argument("--keep",action="store_true",help="Keep the verified copy in a new recovery directory")
    opt=args.parse_args()
    version,total,dest=restore(db_path.parent/"backups",opt.backup_name,opt.keep)
    print("Restored and verified",version,total,"stored jobs. Running database unchanged.")
    if dest:
        print("Recovery copy",dest)
