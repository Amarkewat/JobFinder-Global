# SQLite operations and company evidence

## All India recruitment expansion · 22 December 2026

No schema changes. Optional notice fields and member preferences use existing JSON columns. SQLite WAL, FTS triggers and the private queue remain in place. The admin impact report uses a statement-scoped SQLite common table expression for a count-only comparison against the real block list. It never modifies the exclusion table.

## Government recruitment · 22 December 2026

Migration `09fb14061272` adds government_notices and government_reviews. The former binds a unique issuer and advertisement identity to a job. The latter persists queue state, grant digests, extracted fields, change detection and retry timing. PDF originals stay outside SQL. The jobs rebuild preserves FTS triggers. Ordinary application URLs remain unique. Notice rows use a source and requisition constraint so issuers may share a portal. Unknown work mode is explicit. Downgrade refuses to discard recruitment data. Only the disposable copy was downgraded.

The default file is `data/jobfinder.sqlite3`. Use JOBFINDER_DB to point independent processes at disposable copies. Keep the database, WAL, backups and staged data out of Git. Use Python 3.12 and the local virtual environment.

## Revisions and rollback

- `0d6f3485b22e` created the local editorial workflow.
- `0b236a32d828` added transfers, scans, company metadata, job references, tasks and execution logs.
- `c0326b7d3aa1` added expired state, task kinds, settings.auto_publish (off), settings.freshness_days (30), review_events and FTS5 triggers.
- `f3b19c4d2e10` extends `Company.company_status` & `Job.state` with `'quarantined'`, adds `'source'` to `ReviewEvent.subject`, adds `quarantine_reason`, `Permission.{revoked_at, revocation_reason, evidence_quality}` (`ck_permissions_evidence_quality`), structured qualification (`required_qualification`, `preferred_qualification`) & remote-eligibility (`remote_scope`, `eligibility_countries`) columns, rejection diagnostics on `jobs` & `scan_extracted_jobs`, scan rejection metrics on `scan_jobs`, and cleanly drops/recreates all four SQLite FTS5 triggers across table rebuilds.
- `a4c8d1e2b709` adds `company_website_candidates`, `discovery_batches`, and `discovery_batch_items`, configurable `settings.priority_weights_json`, extended `Company.website_status` (`under_review`, `inactive`, `suspicious`), `Company` priority/identity/cooldown/duplicate columns (`priority_score`, `priority_tier`, `priority_reasons_json`, `priority_version`, `priority_calculated_at`, `discovery_attempts`, `discovery_cooldown_until`, `last_discovery_error`, `display_name`, `legal_name`, `registration_id`, `postal_code`, `address_line`, `parent_company_id`, `parent_company_name`, `duplicate_of_company_id`), `CareerSite.{confidence, verification_status, employer_relationship, evidence, board_identifier}`, and `Permission.{attribution_requirements, discovered_policy_url}` with all four FTS5 triggers preserved across table rebuilds.
- `c2e4f8a1d309` adds `dataset_sources` (research registry covering format, website flag, license, restrictions, and fail-closed `import_eligibility`), `company_seed_matches` (row-level seed provenance, identity match classification, and reversible batch apply/rollback state), and `employer_permission_requests` (manual employer outreach templates/status without auto-send), and extends `company_import_jobs` (`import_kind`, `dataset_source_id`, `license_verified`, `dry_run`, `matched_rows`, `possible_rows`, `conflicting_rows`, `rolled_back_at`, plus `'rolled_back'` status) using clean `batch_alter_table` rebuilds.
- `e7b2c9a4d510` adds `permissions.local_display_allowed`, adds `jobs.{visibility_scope, local_published_at, job_category, ingestion_method, source_evidence}` (`visibility_scope IN ('private_local','public_export')` separating localhost search from public exports), adds `job_import_batches` for manual/URL/CSV/XLSX/JSON job imports, and recreates all four SQLite FTS5 triggers cleanly across table rebuilds.
- `f31a70c4d982` adds `settings.local_automation` with a stopped default, `jobs.expires_at` for exact feed expiry and `local_schedules` keyed by source with foreign keys to permissions and scan jobs. Due time is indexed. The migration neither enrolls sources nor rewrites the existing FTS triggers. The downgrade removes the queue, mode and precise expiry field. Use it only on a disposable copy.

Run `./scripts/backup.sh` before changes. Verify database integrity, foreign keys and record counts on a working copy. Alembic controls one SQLite DDL transaction with foreign key enforcement restored after table rebuilds and a foreign key check before commit. Downgrading a disposable copy maps quarantined/expired states safely and reverses schema extensions cleanly. Never downgrade the live database.

## Company provenance

[GLEIF access terms](https://www.gleif.org/organizational-identity/the-lifecycle-of-a-lei-issuer/gleif-accreditation-of-lei-issuers/required-documents/2023-07-19_ma-appendix-09a-terms-of-use-gleif-1.3final.pdf) cover the [LEI directory](https://api.gleif.org/api/v1/lei-records) under CC0. The importer requires an active Indian legal entity, Indian legal address, private limited legal form YSP9 and a compatible registered name. It records a source URL, LEI, snapshot, license, UTC import date and initial discovery status. Current identity evidence lives in companies and review_events. It excludes street addresses and personal contact details. A directory entry does not establish an official domain or hiring activity. All 36 state and union territory classifications are supported. The original GLEIF import had 33 distinct populated regions and 2,640 missing state fields; Phase 3.1C offline enrichment filled 2,195 missing states deterministically from curated city/district & 2/3-digit PIN maps while leaving 445 ambiguous/unmapped records unset without guessing.

The import is complete. For a separately authorized refresh, stage pages with `.venv/bin/python -m scripts.india_directory --goal 10000`. The importer resumes local pages and stops at its goal. Inspect the staged projection under data/imports/gleif-in, verify a backup, then run `.venv/bin/python -m scripts.india_directory --goal 10000 --apply`. Existing names and LEIs are skipped. This is an incremental insert, not a replacement. Do not mistake cached pages for a fresh snapshot.

## Optional Ministry of Corporate Affairs data

Open [India's RoC-wise Company Master Data](https://data.gov.in/resource/registrars-companies-roc-wise-company-master-data), choose **Company State Code**, select **Preview & Download**, complete any required verification yourself and choose the available tabular file. Confirm its current license and dates. Keep the original local, remove contact fields and retain CIN, company name, state, status and applicable business fields. Filter to active entities. In Admin → Companies, upload CSV, XLSX or JSON, map CompanyName to name and the state code to state, check country and sector values, preview errors and duplicates and start only after checking the mapping and rights. Record the resource URL, license and download date with the local import record. No government file was imported in this run.

## Editor change checks

Run `./scripts/project-status.sh` in the existing checkout. It reads the configured file in SQLite read-only mode and compares the live revision to Alembic's script head. `./scripts/check-project.sh` adds a quick check, foreign key check, job and FTS row counts and a comparison of registered URLs with the [documented snapshot](SOURCE_REGISTRY.md). The URL comparison does not validate permission flags or freshness. Review those from local evidence whenever they change. Neither command initializes a database. Use `./scripts/migrate.sh check` for ORM drift. Resolve any mismatch before launching a process that can apply migrations.

## Local member migration

Revision `a40c826bd091` follows `f31a70c4d982`. It adds six tables for members, member sessions, tracked openings, sandbox orders, articles and support cases. No accounts, content, payments or listings are seeded. Member deletion cascades to sessions, personal tracking, orders and cases. Existing offline backups retain old records. Downgrade drops those six tables and is only suitable for a disposable test copy. Back up before any upgrade.

Revision `bd521ae2c483` adds employer access, hiring drafts and expressions of interest. A draft link points to a previously reviewed manual opening. Deleting the linked job clears the link, and deleting either account removes its dependent private data. Only the disposable copy was downgraded. The verified live backup contains 42 tables.
