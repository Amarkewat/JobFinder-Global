# Phase 3.1F — Real Job Data Activation and Local Search · 20 December 2026

Checkpoint before Phase 3.1F: `3ceace39c0ab572f92c5228858ba3d7a022289c2` on `main...origin/main` (private GitHub `Amarkewat/JobFinder-Global`).
Live SQLite schema upgraded safely from `c2e4f8a1d309` to `e7b2c9a4d510`.

## 1. Root cause of zero search results

Before Phase 3.1F, local database discovery contained `10,080` companies, `99` sources, and `87` permission records, yet `0` vacancies appeared in search results because:

1. `backend/app/safety.py` tied private non-commercial collection (`collection_permitted()`) and listing visibility (`visible()`, `eligible()`) directly to `commercial_reuse_allowed=True` and `republication_allowed=True`, blocking developer-licensed or attribution-only public APIs (`Remotive`, `Remote OK`, `Himalayas`, `Arbeitnow`) from entering private localhost search.
2. `jobs` had no explicit visibility partition separating `private_local` localhost-only records from `public_export` records safe for future public APIs/cloud projections.
3. `eligible()` required every record—including documented multi-employer public JSON APIs and manual circular entries—to have a `CareerSite` single-employer match plus an academic `qualification` token.
4. All `87` live permission rows had `0 / 0 / 0 / 0 / 0` rights, and candidate API rows (`#31`, `#33`, `#37`, `#41`) pointed to marketing homepages rather than documented API JSON endpoints.

## 2. Permission decoupling & public/local safety boundary

Phase 3.1F introduces strict defense-in-depth separation across schema (`e7b2c9a4d510`), SQL predicates (`safety.py`), backend routes (`public.py`, `admin.py`, `routers/scanner.py`, `routers/job_imports.py`), and the admin UI (`scan-now-panel.tsx`, `job-imports-panel.tsx`):

- **`Permission.local_display_allowed`**: Explicitly governs localhost-only private visibility alongside `collection_allowed`, `storage_allowed`, and `reuse_allowed`, while keeping `republication_allowed` and `commercial_reuse_allowed` strictly `False` unless separate written commercial authorization exists.
- **`Job.visibility_scope`** (`'private_local' | 'public_export'`):
  - `visible()` requires `visibility_scope == 'public_export'`, `state == 'published'`, `commercial_reuse_allowed=True`, `republication_allowed=True`, verified employer, and confirmed `qualification`.
  - `local_visible()` is strictly restricted to loopback requests (`127.0.0.1`, `localhost`, `::1`, or ASGI test loopback without foreign `x-forwarded-host`) with `visibility_scope == 'private_local'`, `state == 'verified'`, unexpired `local_display_allowed=True`, non-quarantined employer, and active freshness/deadline bounds.
- **`/api/v1/public-export/jobs` & `/api/v1/jobs?scope=public`**: Never return `private_local` records (`total=0`, detail returns `404`). `/api/v1/admin/reports/export?kind=jobs&scope=public` also excludes all `private_local` records by default.
- **`local_toggle_ready()`, `can_collect_locally()`, & `can_automate_source()`**: Commercial automation (`can_automate_source`) remains fail-closed (`PermissionError`) for attribution/non-commercial developer APIs (`#100`–`#103`), and automated scraping stays `409` blocked on `manual_only` entries (`#1..#30`, Indian employer sites `#57..#99`).

## 3. Source investigation & authorized endpoints

Across `59 / 200` total Phase 3.1F external HTTP requests (`51` during source terms/robots verification + `8` during live pilot execution; max 4 HTTP workers, 0 browser workers, 0 paid APIs, 0 CAPTCHA/login bypass):

| Source | Endpoint & status | Robots & legal evidence verified | Local approval status | Rights (`collect/store/local/reuse/repub/comm`) |
|---|---|---|---|---|
| `#100` Remotive Public API | `https://remotive.com/api/remote-jobs` (`HTTP 200`) | `robots.txt` allowed; response `0-legal-notice` permits public GET API (`<=2 req/min`) with source mention and direct link back to Remotive URL | Approved (`enabled=True`) | `1 / 1 / 1 / 1 / 0 / 0` (`private_local` only) |
| `#101` Remote OK Public API | `https://remoteok.com/api` (`HTTP 200`) | `robots.txt` allowed; item `[0]['legal']` permits GET API access with Remote OK text attribution and direct backlink without `rel=nofollow` | Approved (`enabled=True`) | `1 / 1 / 1 / 1 / 0 / 0` (`private_local` only) |
| `#102` Himalayas Public API | `https://himalayas.app/jobs/api` (`HTTP 200`) | `robots.txt` allowed; `https://himalayas.app/terms` Clause 30A explicitly permits public API & job feed usage within published rate limits with `applicationLink` | Approved (`enabled=True`) | `1 / 1 / 1 / 1 / 0 / 0` (`private_local` only) |
| `#103` Arbeitnow Public API | `https://www.arbeitnow.com/api/job-board-api` (`HTTP 200`) | `robots.txt` allowed; `meta.terms` permits free public API developer usage with backlink (commercial requires paid agreement) | Approved (`enabled=True`) | `1 / 1 / 1 / 1 / 0 / 0` (`private_local` only) |
| `#104` USAJOBS Search API | `https://data.usajobs.gov/api/search` (`adapter ready`) | US OPM Public Domain (`17 U.S.C. 105`); requires free registered `USAJOBS_API_KEY` + `USAJOBS_USER_AGENT` env headers | Validated (`enabled=False`) | `0 / 1 / 1 / 1 / 0 / 0` (fail-closed until env keys set) |
| Legacy `#32`, `#37`, `#56`, `#57`–`#99` | WWR, Himalayas homepage, Wellfound, Groww, Indian employer sites | WWR ToS bars competing search sites; Groww ToS bars DB entry; `#37` held revoked `/robots.txt` audit trail; Indian employers have `0` written consent grants | Kept disabled (`enabled=False`) | `0 / 0 / 0 / 0 / 0 / 0` |

## 4. Controlled live pilot results (`8` HTTP requests, `59 / 200` budget total)

| Source | HTTP reqs | Extracted | Saved | Duplicates | Rejected | Notes |
|---|---:|---:|---:|---:|---:|---|
| `#100` Remotive Public API | 2 | 14 | 14 | 0 | 0 | Active remote developer roles activated into `private_local` |
| `#101` Remote OK Public API | 2 | 99 | 91 | 0 | 0 | 8 exact URL duplicates filtered within batch; 91 saved & activated |
| `#102` Himalayas Public API | 2 | 20 | 19 | 0 | 0 | 19 activated (`1` duplicate merged against prior URL) |
| `#103` Arbeitnow Public API | 2 | 250 | 231 | 4 | 0 | `4` cross-source duplicates skipped; `230` verified (`1` stale >30d `#78` held `pending`) |
| **Total live collection** | **8** | **383** | **355** | **4** | **0** | **354 verified locally searchable (`0` publicly published / exported)** |

- **Companies**: `10,080 -> 10,301` (`+221` real employers extracted from live API payloads; none fabricated).
- **Live category breakdown (`354` locally searchable)**: `engineering_it=171`, `sales_marketing=82`, `data_ai=33`, `finance_hr=21`, `general=21`, `product_design=12`, `operations_support=11`, `healthcare_science=3`.
- **Work mode / experience / type (`354`)**: `onsite=188`, `remote=158`, `hybrid=8`; `Full-time=312`, `Contract=30`, `Internship=9`, `Part-time=3`; `fresher=14`, `experienced=341`.
- **Legacy remediation preservation**: During initial verification it was noticed that live UI testing prior to Phase 3.1F stop had reopened audit items `#63` and `#64` (`review_events` `#421–#422`). Both non-vacancy directory pages were explicitly re-rejected cleanly with logged audit history, leaving all `64` pre-3.1F audit records in their exact reviewed states (`56 pending / 3 quarantined / 5 rejected`, `0` public).

## 5. Manual job imports, external job search & local UX upgrades

- **Manual & Streaming Imports (`/admin/job-imports` & `POST /api/v1/admin/job-imports/*`)**: Added single manual factual job entry, offline multi-URL factual reference imports (zero scraping of restricted sites), streaming CSV/XLSX/JSON upload + column mapping + 100-row preview + dry-run/live execution (`max_rows=500`), deadline expiry rejection, duplicate detection, and automatic `.gov` / `.gov.in` / `.nic.in` sector inference (`infer_company_sector`).
- **Functional Scan Now UI (`/admin/sources` -> `ScanNowPanel`)**: Source permission summary (`collection_allowed`, `local_display_allowed`, `commercial_reuse_allowed`, `can_scan_locally`), one-click authorized Scan Now trigger, live polling counters (extracted/duplicates/saved/rejected/errors), pause/cancel controls, and Emergency Stop.
- **External Search Links (`/external-search`, `/api/v1/external-search-links`, homepage/results panel)**: Parameterized search URLs across **16** platforms including all 11 major boards (`LinkedIn`, `Naukri`, `Indeed`, `foundit`, `Glassdoor`, `Wellfound`, `Internshala`, `Cutshort`, `Hirist`, `Instahyre`, `TimesJobs`, `Freshersworld`, `GulfTalent`, `Bayt`, `NaukriGulf`, `FreshersNow`), clearly labeled as external links with zero unauthorized scraping.
- **Expanded Local Search Pages & Filters**: Added `/internships`, `/experienced-jobs`, `/external-search` routes plus header links, `job_category`, `employment_type`, `qualification`, `country`, `experienced_only`, and `recent_days` (`1`, `7`, `30`) filters powered by synchronized FTS5 (`job_fts == 419 == jobs`).
- **Detached-session bug caught & fixed during implementation**: `scanner/service.py` previously read `src_obj.permission.evidence_url` after closing the first SQLAlchemy session, raising `DetachedInstanceError`; resolved cleanly before live execution.

## 6. Verification & backups

- **Pre-3.1F backup**: `data/backups/jobfinder-20261220T164715771867Z.sqlite3` (`SHA-256: 5675a33f52d12eada61dfa67db27e3502a78538f7e9736253da6696acedbf9ec`), disposable restore verified.
- **Post-pilot backup**: `data/backups/jobfinder-20261220T170956193179Z.sqlite3` (`SHA-256: 2c9494ef1ba16bdfd8ec83932e3e2f9cb623d6c6deca3d94cc9bd3f0f79bb559`), disposable restore verified (`INTEGRITY=ok`, `FK=[]`, `revision=e7b2c9a4d510`).
- **Suite results**: `92 passed` in pytest, ESLint (`--max-warnings 0`), TypeScript (`next typegen && tsc --noEmit`), Next.js production webpack build, Alembic migration round-trip (`c2e4f8a1d309 -> e7b2c9a4d510`), desktop + mobile Playwright smoke suite (`tests/browser_smoke.py`), and loopback checks (`automation_enabled=False`, `auto_publish=False`, unrelated `127.0.0.1:8765` untouched).

## 7. Remaining blockers

1. **Zero Indian government / domestic employer commercial grants**: Direct Indian employer portals (`#57..#99`) still await written founder consent (`0 / 32` drafts sent), and portals like `NCS`, `Employment News`, `WWR`, `Groww` have no verified open reuse terms or automated JSON/RSS feeds.
2. **USAJOBS API credentials**: `USAJOBS Search API` (`#104`) requires free `USAJOBS_API_KEY` + `USAJOBS_USER_AGENT` env variables before local activation.
3. **Commercial republication (`public_export`)**: Remains `0` published vacancies by design until explicit commercial/republication agreements exist.
