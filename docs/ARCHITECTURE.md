# Architecture

## All India recruitment expansion · 22 December 2026

The static directory in `backend/app/government/directory.tsv` is a review list. Only explicit issuer profiles can activate records. The two exact feed routes use the existing bounded worker and grant fingerprint checks. The application rechecks the local visibility predicate for search, statistics and account alerts. Local-only source management remains separate from public routes.

## Government recruitment · 22 December 2026

The government package and dedicated router use one searchable Job per confirmed notice. The scheduler shares its existing worker lock, memory controls and stop state. The review queue rechecks issuer and terms before local activation. The public projection excludes government-only ingestion routes. [Details](GOVERNMENT_RECRUITMENT.md).

## Runtime and boundaries

```text
Browser on localhost:3000
    ├─ Public pages → Next.js server components ───────────────────────────┐
    └─ Admin, uploads, scanner & bookmarks → same-origin rewrite/proxy ──┤ FastAPI on 127.0.0.1:8000
                                                                          ├─ Pinned HTTPX + optional Playwright (4 HTTP / 1 browser max)
                                                                          └─ SQLAlchemy (WAL mode) → local SQLite
```

Next.js renders public data without a persistent response cache. Client components handle form submissions, bulk uploads, scanner controls, bookmarks, theme and local administration. Streaming bulk upload routes are excluded from Next.js `proxy.ts` body buffering so large files stream straight to FastAPI disk storage without inflating Node.js RAM on the 8 GB MacBook Air M2.

| Directory / Module | Responsibility |
| --- | --- |
| `frontend/src/app` | Public routes, navigation shell, admin route and themes |
| `frontend/src/components` | Search filters, cards, bookmark actions, editor, admin workspace and discovery, review and control panels |
| `frontend/src/lib` | Typed request client, streaming file upload helper and parameter normalization |
| `backend/app/safety.py` | Domain/HTTPS URL rules, public DNS checks, blocklist & granular permission predicates |
| `backend/app/net.py` | `PinnedNetworkBackend` DNS-pinned HTTPX client, redirect SSRF checks, byte caps, `robots.txt` & anti-bot detector |
| `backend/app/discovery` | 36 Indian states/UTs & industry taxonomy, streaming CSV/XLSX/JSON import/export, dataset/employer discovery, Official Website Finder and Career Page Discovery |
| `backend/app/data` | 55 candidate job website registry, validator and restricted-platform external search links |
| `backend/app/ats` | Modular adapters for Greenhouse, Lever, Ashby, SmartRecruiters, Workday, JSON-LD `JobPosting`, RSS/Atom, public APIs and permitted HTML |
| `backend/app/extraction` | Factual 20-field normalizer, multi-signal deduplication (`JobSourceReference`), rule-based standardized summary generator |
| `backend/app/scanner` | Smart Website Scanner (`ScanJob`, `ScanExtractedJob`, pause/resume/cancel/rescan, preview approval) |
| `backend/app/automation` | Persistent local scheduler (`ScheduledTask`, `TaskExecution`), exponential backoff retries, crash recovery, resource monitor and emergency stop |
| `backend/app/routers` | FastAPI routers for `discovery`, `scanner`, `automation` and `control` |
| `backend/migrations` | Reviewed Alembic revisions (`0d6f3485b22e` Phase 1 + `0b236a32d828` Phase 2 + `c0326b7d3aa1` Phase 3) |

## SQLite schema evolution

Revision `0b236a32d828` extends Phase 1 (`0d6f3485b22e`) while preserving all existing tables, constraints and indexes:

- Extended `companies` (Indian state/district/city, industry, MNC flag, `discovered`/`verified`/`actively_hiring` status, official domain, website verification evidence & confidence, nullable `website`).
- Extended `sources` (category group, country, candidate/validated/approved/restricted/blocked status, permitted method, external search template, priority, scan frequency, availability & validation timestamps).
- Extended `permissions` (separate `collection_allowed`, `storage_allowed`, `reuse_allowed`, `republication_allowed`, `commercial_reuse_allowed`, `api_available`, `rss_available`, `playwright_allowed`, `robots_status`, `terms_summary`, `rate_limit_rpm`).
- Extended `career_sites`, `jobs` (requisition ID, normalized location, salary, experience, qualification, skills, graduation batch, vacancy count, canonical URL, dedup fingerprint, content hash, generated summary), `scans` and `settings` (`automation_enabled` default 0, `emergency_stop`, worker limits 4 HTTP / 1 browser).
- Added `company_import_jobs`, `company_discovery_runs`, `scan_jobs`, `scan_extracted_jobs`, `job_source_references`, `scheduled_tasks` and `task_executions`.

## Publication and safety invariants

- Scheduled collection defaults off. A manual scan can still make external requests. Check [automation scope](AUTOMATION.md) and explicit authorization first.
- The guarded scanner transport uses `PinnedNetworkBackend` (TCP pinned strictly to public DNS answers while keeping original host for TLS SNI), `trust_env=False`, manual per-hop redirect SSRF validation, streaming byte caps, `robots.txt` evaluation and fail-closed anti-bot/CAPTCHA detection.
- Automated extraction stages jobs into preview (`ScanExtractedJob`) or `pending` drafts (`jobs`). The manual workflow remains the default. Phase 3 adds a separately gated automation path. Both use backend eligibility checks.

## Phase 3 local operations

- `scripts/india_directory.py` projects business-only GLEIF data into local resumable pages and imports milestones by name and LEI. The company row holds provenance, evidence and status. `website_finder.py` checks registration/name signals, candidate redirects and conflicts. Career discovery requires stronger evidence than a navigation keyword.
- `review.py` checks employer identity, source and application scope, duplicate signals, dates, factual fields and warning signs. A pending job needs matching evidence to be automatically verified. A successful HTTP status alone has no effect. Temporary or ambiguous failures remain reviewable. Expired roles lose queue membership and leave public search. Manual edits invalidate approval.
- `review_events` records assessment, monitor, edit, publish, rollback, expiry and company decisions. `routers/control.py` exposes these records and operational counts. The admin dashboard reuses the Next.js layout, local API and theme.
- `public.py` intersects FTS5 matches with the shared eligibility query. A composite publication timestamp and ID gives deterministic keyset ordering. Both raw search and category views apply the same visibility rules.
- The scheduler resumes overdue work once, advances intervals from completion, persists cursors and retries with exponential backoff. Exhausted retries require operator action. The HTTP transport caps simultaneous requests at four, browser rendering at one. Scheduled publishing is opt-in, separate from verification and from manual publishing.

See [database operations](DATABASE.md), [HTTP contract](API.md) and [operational limitations](../KNOWN_ISSUES.md).

## Phase 3.1E acquisition flow

The existing seed importer retains source evidence alongside verification results. A linked-only discovery pass can use employer navigation without guessing careers or policy paths. Platform markers remain distinct from verified ATS boards. Source activation, scanner dispatch and the matrix use the shared endpoint predicates in `safety.py`. Job review checks run again for manual transitions. The existing overview combines seed matches, sources, career sites, drafts, job references, batch counters and the associated seed research event. No new database or worker.

## Local roadmap services

The same FastAPI process serves the private queue and [member workspace](LOCAL_ROADMAP.md). The latter has path-scoped session authentication, operator-only editorial and support actions, quota enforcement, a local transaction simulator and local term matching. No additional daemon or third-party SDK is needed. Next renders public job metadata using the public projection and requests private discovery only on the protected loopback stack. Alerts poll while the relevant tab is visible. Legacy admin is still a separate machine-trusted surface.
