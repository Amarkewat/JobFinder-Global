# Development log

## All India recruitment expansion · 22 December 2026

The [government recruitment guide](GOVERNMENT_RECRUITMENT.md) covers 557 Indian candidate URLs, three enabled manual profiles and zero Indian network schedules. Four active notices at verification. The previous private checkpoint is `a7f894b`. This work stays local.

## Government recruitment · 22 December 2026

Government job discovery now uses issuer evidence and database-backed recruitment details. The private worker verifies queued inputs and checks a local inbox. Two official notices are visible in local search. See [operator instructions](GOVERNMENT_RECRUITMENT.md) and [tests](TEST_REPORT.md).

## Phase 3.1G · 21 December 2026

The private scheduler and dashboard share the existing backend and launcher. Seven scheduled endpoints returned 493 candidates. The local index added 194 jobs, reaching 548 active. Source-level evidence, limits and coverage are in [the source registry](SOURCE_REGISTRY.md). See [project progress](../PROGRESS.md) for the current handover.

## Phase 1 development log

## 1 · Workspace inspection
- Confirmed macOS arm64, Python 3.12.16 in .venv, Node 22.23.5 and npm 10.9.9. Both requested ports were available.
- Empty project directories and placeholder README and environment example were present. Retained the Python requirements and existing ignore entries.
- Starting with an empty SQLite database. All test records will use isolated temporary databases.

## 2 · Data model and installation
- Installed Next.js 16, React 19, TypeScript, Tailwind, local fonts and Lucide. Generated the npm lockfile.
- Created and applied the initial Alembic migration. Only the settings row is seeded.
- Added URL and domain validation, a future DNS guard and shared visibility predicates. No collector or scheduler runs.

## 3 · API and workflow
- Implemented paginated discovery, local CRUD, manual review, transactional queue actions, visibility checks, settings, contact inbox and statistics.
- Initial run of 15 Python tests passed, including a migration round trip, mixed DNS answers, permission expiry and publication visibility.

## 4 · Web interface and local administration
- Built App Router public and admin views with light and dark themes, local typefaces, original landscape, homepage search, category pages and local saved jobs.
- Added forms for managing sources, permissions, companies, career URLs, vacancies, blocks, settings and scan records. Publication and verification require operator actions.
- Both ports had become occupied by this checkout during development. Confirmed the live API and Next.js proxy report the same database revision. Kept concurrent launcher and editor changes intact.
- First desktop and mobile inspection revealed squared shorelines and a stretched sky. Adjusted SVG construction and small-screen background sizing. Lint and TypeScript passed.

## 5 · Safeguards, automation boundaries and documentation

- Added local engine interfaces and a fail-closed site permission check. The DNS validator is tested with controlled answers. No network transport, crawler or scheduler runs.
- Added loopback host validation before Next rewrites API requests, safe record ID bounds and a service index. The browser origin is checked for API writes. The local administrator still has no account authentication.
- Added setup, initialization, migration, independent server, foreground development, test and backup scripts. Integrated the concurrently added managed launcher instructions. The managed restart and read-only site check passed.
- Added CI checks, the roadmap and guides for maintenance, architecture, API and security. No deployment or billing changes were made.

## 6 · Final verification on 19 December 2026

| Check | Outcome |
| --- | --- |
| Python environment | Python 3.12.16, pip check reported no broken requirements |
| Database | Alembic 0d6f3485b22e at head, no schema drift, integrity OK and no foreign key violations |
| Python tests | 17 passed, including migration round trip, state transitions, grant expiry, URL controls, host limits and block rules |
| Frontend | ESLint with zero warnings allowed, TypeScript no-emit and Next.js production build all passed |
| Headless Chrome | Passed desktop and mobile workflow on an isolated temporary database, including sign-off, queue, publication, search, bookmarks, block and unblock, settings and contact |
| Live integration | All 25 checked frontend paths returned 200. API index, documentation, readiness, direct and proxied queries passed. Empty job submission returned 422 |
| Backup | Created an ignored SQLite backup and verified integrity |
| Documentation | Local links resolved. CI YAML parsed locally. No remote Actions run or release |
| Workspace data | One settings record, no companies, jobs, permissions, sources, contact messages or history fixtures |

The managed local services were left running. Use ./stop.sh to shut down. The remaining implementation boundary is manual review and local-only operation. Phase 2 requires approval.

## 7 · Theme initialization and health checks

- Reproduced the React script warning on a missing category and on the frontend `/health` URL. Next.js now forwards both `/health` and `/api/health` to FastAPI with the same loopback host checks.
- The theme provider uses Next.js server insertion once per document to select the saved `jf-theme` preference or system appearance before paint. React hydrates the painted value, then follows current settings. The root layout no longer suppresses hydration warnings.
- Verified all 25 live page URLs at desktop and phone widths in Chrome with no runtime errors or console warnings. Missing routes kept their HTTP 404 status without the React warning. Delayed bundles, system changes during hydration, tab synchronization, storage restrictions and refresh persistence passed.
- Extended the read-only health checks and the isolated production browser test. The latter checks console output, first paint, theme changes and the admin health page alongside the existing job and company workflows.

## File inventory

The original requirements file and virtual environment were retained. Existing ignore entries, environment example, README and concurrent launcher work were preserved and extended where appropriate. Build caches, dependency trees, logs, SQLite data and backups are excluded from this list.

```text
.env.example
.github/workflows/ci.yml
.gitignore
.vscode/launch.json
.vscode/tasks.json
AGENTS.md
PROJECT_ROADMAP.md
README.md
admin-dashboard/README.md
alembic.ini
automation/README.md
backend/__init__.py
backend/app/__init__.py
backend/app/admin.py
backend/app/common.py
backend/app/database.py
backend/app/main.py
backend/app/models.py
backend/app/public.py
backend/app/safety.py
backend/app/schemas.py
backend/backup.py
backend/migrations/env.py
backend/migrations/script.py.mako
backend/migrations/versions/0d6f3485b22e_phase_one_foundation.py
config/README.md
docs/API.md
docs/ARCHITECTURE.md
docs/DEVELOPMENT.md
docs/PROGRESS.md
docs/SECURITY.md
docs/STARTUP.md
firebase/README.md
frontend/AGENTS.md
frontend/eslint.config.mjs
frontend/next.config.ts
frontend/package-lock.json
frontend/package.json
frontend/postcss.config.mjs
frontend/public/valley.svg
frontend/src/app/[category]/page.tsx
frontend/src/app/about/page.tsx
frontend/src/app/admin/[[...section]]/admin.css
frontend/src/app/admin/[[...section]]/page.tsx
frontend/src/app/companies/[id]/page.tsx
frontend/src/app/companies/page.tsx
frontend/src/app/contact/page.tsx
frontend/src/app/globals.css
frontend/src/app/icon.svg
frontend/src/app/jobs/[id]/page.tsx
frontend/src/app/jobs/page.tsx
frontend/src/app/layout.tsx
frontend/src/app/not-found.tsx
frontend/src/app/page.tsx
frontend/src/app/pricing/page.tsx
frontend/src/app/saved/page.tsx
frontend/src/components/admin/catalog.ts
frontend/src/components/admin/dashboard.tsx
frontend/src/components/admin/editor.tsx
frontend/src/components/bookmarks.tsx
frontend/src/components/discovery.tsx
frontend/src/components/header.tsx
frontend/src/components/results.tsx
frontend/src/components/theme-provider.tsx
frontend/src/lib/data.ts
frontend/src/proxy.ts
frontend/tsconfig.json
local-engine/README.md
local-engine/contracts.py
pytest.ini
requirements.txt
scripts/backend.sh
scripts/backup.sh
scripts/check_site.py
scripts/common.sh
scripts/dev.sh
scripts/frontend.sh
scripts/init-db.sh
scripts/landscape.py
scripts/migrate.sh
scripts/services.py
scripts/setup.sh
scripts/test.sh
start.sh
stop.sh
tests/browser_smoke.py
tests/test_api.py
```

## 8 · Phase 2 · Company discovery, multi-source scanner and local automation (19 December 2026)

| Area | Implemented and verified |
| --- | --- |
| Schema & migrations | Added Alembic revision `0b236a32d828` extending `companies`, `sources`, `permissions`, `career_sites`, `jobs`, `scans`, `settings` and creating `company_import_jobs`, `company_discovery_runs`, `scan_jobs`, `scan_extracted_jobs`, `job_source_references`, `scheduled_tasks` and `task_executions`. Roundtrip (`downgrade base` → `upgrade head` → `alembic check`) passed with zero drift. |
| SSRF & permissions | Implemented `PinnedNetworkBackend` DNS-pinned HTTPX transport (`trust_env=False`, `follow_redirects=False`, per-hop redirect SSRF validation, byte/timeout caps, `robots.txt` evaluator, per-host RPM rate limiter, fail-closed anti-bot/CAPTCHA detector) and granular permission predicates (`collection`, `storage`, `reuse`, `republication`, `commercial_reuse`, `robots_status`, `rate_limit_rpm`). |
| Company discovery & bulk import | Implemented 36 Indian states/UTs & 11 industry normalizers, constant-memory streaming CSV/XLSX/JSON upload, column mapping, preview, chunked pause/resume/cancel, error reports, streaming CSV/XLSX/JSON export, Official Website Finder, Career Page Discovery and incremental dataset/employer/directory discovery. |
| ATS, 55-source registry & scanner | Added all 55 candidate URLs (disabled by default, restricted platforms mapped to external search links), modular adapters (Greenhouse, Lever, Ashby, SmartRecruiters, Workday where permitted, JSON-LD `JobPosting`, RSS/Atom, public APIs, HTML + permission-gated Playwright max 1 worker), 20-field normalizer, multi-signal deduplication (`JobSourceReference`), rule-based standardized summary generator and Smart Website Scanner with manual preview approval. |
| Local scheduler & UI | Added persistent scheduled tasks (disabled by default, 4 HTTP / 1 browser worker cap, exponential backoff retries, crash recovery, execution logs, RSS memory monitor, emergency stop), expanded `/admin` workspace (`companies`, `sources`, `career-sites`, `scans`, `duplicates`, `automation`, `overview`), and connected approved listings + search filters (`state`, `company`, `experience`, `work_mode`, `sector`, `recent_days`, external search links) to `/jobs` and `/companies`. |
| Pilot results (live workspace DB) | Registered all 55 candidates (`53` disabled/restricted, `2` permitted pilot sources: Himalayas API & We Work Remotely RSS, plus 1 local operator entry). Discovered `51` real companies (`49` discovered, `2` actively hiring), extracted `60` unique (`120` across repeat scans with 0 duplicate `jobs` created), staged `58` drafts: `55` pending, `1` verified, `2` manually published to the public directory. |
| Verification after final edits | `alembic check` clean; `25 passed` in `pytest -q` (17 Phase 1 + 8 Phase 2 suites); ESLint (`--max-warnings 0`), TypeScript `noEmit` and Next.js production build passed; `tests/browser_smoke.py` passed desktop & mobile; all `33` HTTP checks in `scripts/check_site.py` returned `200`; SQLite online backup verified. |

## Phase 3 · 19 December 2026

The [current work log](../PROGRESS.md), [snapshot](../PROJECT_STATUS.md), [handover](../HANDOVER.md) and [test report](TEST_REPORT.md) record the implementation. The live revision is c0326b7d3aa1. Imported 10,000 GLEIF entities, verified two domains, found two employer career pages, assessed 61 pending jobs and left automation and automatic release off. No cloud services or credentials were added.

## Phase 3.1A & 3.1B · 19 December 2026

Preserved Phase 3.1A audit (`docs/PHASE_3_1_AUDIT.md`, commit `017de55`) on private `origin/main`, created verified SQLite backup `data/backups/jobfinder-20261219T162139328562Z.sqlite3`, applied Alembic migration `f3b19c4d2e10`, and executed transaction-safe idempotent remediation ([`backend/app/remediation.py`](../backend/app/remediation.py)) after passing isolated `pytest` (`69` tests), ESLint, TypeScript, Next.js build, migration checks, backup restore, and Playwright browser smoke tests. Wait for separate authorization before Phase 3.1C external collection.

## Later releases

This log preserves Phase 1 observations. The Phase 2 and Phase 3 record is in [project history](PROJECT_HISTORY.md) and the [current work log](../PROGRESS.md). Consult [current status](../PROJECT_STATUS.md) before using old counts or approval boundaries.

## Phase 3.1E · 20 December 2026

See the [employer pilot](PHASE_3_1E.md). Verified 30 new sites and 22 new career pages. Stopped with 32 unsent drafts and zero authorized endpoints. The full 88-test check passed.

## Phase 3.1H · 21 December 2026

Three new provider integrations and 20 regional searches brought the private scheduler to 31 windows. Verified the 1,000-vacancy target during the first cycle. The [test report](TEST_REPORT.md) separates live counts from isolated 10k, 50k and 100k search benchmarks.

## Approved local roadmap continuation

Private main was compared to the 43-file reviewed H checkpoint at `3c5982b`. Subsequent changes are local. Alembic head `a40c826bd091` adds six tables and no business records. Tested a disposable upgrade, 33-table downgrade comparison and second upgrade. Rechecked a later 39-table backup. See [local feature guide](LOCAL_ROADMAP.md) for access and limits and [inventory](FEATURE_INVENTORY.md) for the 144 original capabilities.
