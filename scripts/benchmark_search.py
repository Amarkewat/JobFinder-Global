"""Isolated pending-only search benchmarks. Never use a configured database."""
import os
from pathlib import Path
import sqlite3
import statistics
import tempfile
import time

from alembic import command
from alembic.config import Config


def benchmark(path):
    os.environ["JOBFINDER_DB"] = str(path)
    from backend.app.database import db_path
    if db_path != path.resolve() or path.exists():
        raise RuntimeError("Benchmark requires a fresh disposable database")
    command.upgrade(Config("alembic.ini"), "head")
    with sqlite3.connect(path) as db:
        db.execute("PRAGMA foreign_keys=ON")
        db.execute("INSERT INTO companies (name,country,sector,created_at,description) VALUES ('Test fixture','IN','private',CURRENT_TIMESTAMP,'')")
        db.execute("""INSERT INTO sources(name,kind,url,host,enabled,created_at) VALUES
                    ('Test fixture','official','https://bench.example/','bench.example',0,CURRENT_TIMESTAMP)""")
        insert = """INSERT INTO jobs(company_id,source_id,title,location,country,work_mode,employment_type,is_fresher,
                    description,apply_url,apply_host,state,created_at,skills,qualification,salary_min)
                    VALUES(1,1,?,'Pune','IN','remote','Full-time',0,'Isolated performance fixture',?,
                           'bench.example','pending',CURRENT_TIMESTAMP,'Python SQL','Degree',?)"""
        sql = """SELECT j.id, j.title, c.name FROM jobs j JOIN companies c ON c.id=j.company_id
                 WHERE j.state='pending' AND j.id IN (SELECT rowid FROM job_fts WHERE job_fts MATCH ?)
                 AND j.salary_min >= 10000 AND j.id < ? ORDER BY j.id DESC LIMIT 25"""
        previous = 0
        for n in (10000, 50000, 100000):
            begin = time.perf_counter()
            db.executemany(insert, (("Platform engineer" if i % 10 == 0 else "Analyst",
                                     f"https://bench.example/{i}", 10000+i) for i in range(previous, n)))
            db.commit()
            elapsed = time.perf_counter() - begin
            assert db.execute("SELECT count(*) FROM job_fts").fetchone()[0] == n
            assert db.execute("SELECT count(*) FROM jobs WHERE state!='pending'").fetchone()[0] == 0
            times = []
            for i in range(32):
                start = time.perf_counter()
                rows = db.execute(sql, ('"plat"* AND "python"* AND "pune"*', n - 250*i)).fetchall()
                assert len(rows) == 25
                if i >= 2:
                    times.append((time.perf_counter() - start)*1000)
            print(n, "incremental insert s", round(elapsed, 2), "warm median ms", round(statistics.median(times), 2),
                  "p95 ms", round(sorted(times)[28], 2), flush=True)
            previous = n


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as tmp:
        benchmark(Path(tmp) / "fts.sqlite3")
