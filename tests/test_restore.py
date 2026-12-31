import sqlite3
from contextlib import closing
from pathlib import Path
import pytest
from backend.app import database
from backend.backup import create_backup
from scripts.verify_restore import restore
from test_phase31f import api


async def test_recover_to_protected_copy_and_reject_bad_index(api):
    backup=create_backup(database.db_path)
    folder=backup.parent
    initial=backup.read_bytes()
    revision,count,dest=restore(folder,backup.name,True)
    assert revision and count==0 and dest.read_bytes() and dest.stat().st_mode & 0o077 == 0
    assert initial==backup.read_bytes()
    with pytest.raises(ValueError):
        restore(folder,"../"+backup.name)
    link=folder/"jobfinder-link.sqlite3"
    link.symlink_to(backup)
    with pytest.raises(ValueError):
        restore(folder,link.name)
    with closing(sqlite3.connect(backup)) as db:
        db.execute("INSERT INTO job_fts(rowid) VALUES (123)")
        db.commit()
    with pytest.raises(ValueError,match="IDs disagree"):
        restore(folder,backup.name)
