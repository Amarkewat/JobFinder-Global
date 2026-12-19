# SQLite operations and company evidence

The default file is `data/jobfinder.sqlite3`. Use JOBFINDER_DB to point independent processes at disposable copies. Keep the database, WAL, backups and staged data out of Git. Use Python 3.12 and the local virtual environment.

## Revisions and rollback

- `0d6f3485b22e` created the local editorial workflow.
- `0b236a32d828` added transfers, scans, company metadata, job references, tasks and execution logs.
- `c0326b7d3aa1` added expired state, task kinds, settings.auto_publish (off), settings.freshness_days (30), review_events and FTS5 triggers.
- `f3b19c4d2e10` extends `Company.company_status` & `Job.state` with `'quarantined'`, adds `'source'` to `ReviewEvent.subject`, adds `quarantine_reason`, `Permission.{revoked_at, revocation_reason, evidence_quality}` (`ck_permissions_evidence_quality`), structured qualification (`required_qualification`, `preferred_qualification`) & remote-eligibility (`remote_scope`, `eligibility_countries`) columns, rejection diagnostics on `jobs` & `scan_extracted_jobs`, scan rejection metrics on `scan_jobs`, and cleanly drops/recreates all four SQLite FTS5 triggers across table rebuilds.

Run `./scripts/backup.sh` before changes. Verify database integrity, foreign keys and record counts on a working copy. Alembic controls one SQLite DDL transaction with foreign key enforcement restored after table rebuilds and a foreign key check before commit. Downgrading a disposable copy maps quarantined/expired states safely and reverses schema extensions cleanly. Never downgrade the live database.

## Company provenance

[GLEIF access terms](https://www.gleif.org/organizational-identity/the-lifecycle-of-a-lei-issuer/gleif-accreditation-of-lei-issuers/required-documents/2023-07-19_ma-appendix-09a-terms-of-use-gleif-1.3final.pdf) cover the [LEI directory](https://api.gleif.org/api/v1/lei-records) under CC0. The importer requires an active Indian legal entity, Indian legal address, private limited legal form YSP9 and a compatible registered name. It records a source URL, LEI, snapshot, license, UTC import date and initial discovery status. Current identity evidence lives in companies and review_events. It excludes street addresses and personal contact details. A directory entry does not establish an official domain or hiring activity. All 36 state and union territory classifications are supported. The observed sample had 33 distinct populated regions and 2,640 missing state fields.

The import is complete. For a separately authorized refresh, stage pages with `.venv/bin/python -m scripts.india_directory --goal 10000`. The importer resumes local pages and stops at its goal. Inspect the staged projection under data/imports/gleif-in, verify a backup, then run `.venv/bin/python -m scripts.india_directory --goal 10000 --apply`. Existing names and LEIs are skipped. This is an incremental insert, not a replacement. Do not mistake cached pages for a fresh snapshot.

## Optional Ministry of Corporate Affairs data

Open [India's RoC-wise Company Master Data](https://data.gov.in/resource/registrars-companies-roc-wise-company-master-data), choose **Company State Code**, select **Preview & Download**, complete any required verification yourself and choose the available tabular file. Confirm its current license and dates. Keep the original local, remove contact fields and retain CIN, company name, state, status and applicable business fields. Filter to active entities. In Admin → Companies, upload CSV, XLSX or JSON, map CompanyName to name and the state code to state, check country and sector values, preview errors and duplicates and start only after checking the mapping and rights. Record the resource URL, license and download date with the local import record. No government file was imported in this run.

## Editor change checks

Run `./scripts/project-status.sh` in the existing checkout. It reads the configured file in SQLite read-only mode and compares the live revision to Alembic's script head. `./scripts/check-project.sh` adds a quick check, foreign key check, job and FTS row counts and a comparison of registered URLs with the [documented snapshot](SOURCE_REGISTRY.md). The URL comparison does not validate permission flags or freshness. Review those from local evidence whenever they change. Neither command initializes a database. Use `./scripts/migrate.sh check` for ORM drift. Resolve any mismatch before launching a process that can apply migrations.
