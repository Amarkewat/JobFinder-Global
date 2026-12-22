# Local API

## All India recruitment expansion · 22 December 2026

Under `/api/v1`, `GET /government` adds districts, 36 state and territory rows, distinct normalized post names and organizations. Counts use the requested visibility scope. `GET /jobs?category=government&district=...` matches the recorded district exactly, case insensitive. `GET /admin/government` adds scheduler state, private PDF progress, stage totals, registration and eligible schedule counts. `GET /admin/government/block-impact` returns loopback-only aggregates and recorded grants. Existing unblock actions still require the operator. The manual notice input supports optional IST closing times and field locations. Document hashes and extraction locations are withheld from listings. Member profiles accept opt-in government alerts and an optional district.

## Government recruitment · 22 December 2026

The API uses the existing loopback and scope rules. Under `/api/v1`, `GET /government` provides country-scoped live totals. `GET /jobs` supports `recruitment` and base `age` filters. A private job may include a recruitment object with original dates, evidence, official URLs, posts, eligibility and category counts. Public views exclude those rows and their private-only issuers.

The local center uses `GET /admin/government`, `GET /admin/government/review/{key}`, `POST /admin/government/preview` with an octet-stream body and optional OCR, `POST /admin/government/entry` with a confirmed, source-bound notice and `POST /admin/government/scan` with optional source ID. The last action queues eligible work within current limits. A queued response is not proof of activation. Check verification history.

Use [Swagger UI](http://127.0.0.1:8000/docs) for request schemas or [OpenAPI JSON](http://127.0.0.1:8000/openapi.json) for tooling. All write endpoints enforce local loopback access and `application/json` (except streaming file upload endpoints).

## Conventions

- Send JSON for POST and PUT, including `{}` for job actions. PUT replaces all editable fields. Send real JSON booleans and numbers. Unknown fields fail validation.
- Positive IDs fit the JavaScript safe integer range. Job and company country codes use two letters. Calendar dates use YYYY-MM-DD. Omit optional dates or send null. Timestamps use UTC.
- Collections use `page` starting at 1 and `size` from 1 to 100. Omitting size uses the configured default, initially 12. Results have `items`, `page`, `size` and `total`. Empty lists are successful. Invalid limits return 422.
- Creates return 201, deletes return 204 and successful reads and edits return 200. Failures use an error object with code, message and a fields array. A 403 indicates local access restrictions or SSRF/block refusals, 404 an absent or unavailable record, 409 a conflict or permission failure, 413 oversized uploads, 415 a non-JSON write, 422 invalid input and 503 a database failure.
- Clients use the same origin via Next.js rewrites for `/api/v1/*` and `/api/health`. Both [the frontend health check](http://localhost:3000/api/health) and [its shorter alias](http://localhost:3000/health) forward to [FastAPI readiness](http://127.0.0.1:8000/health).

## Public routes

| Method | Path | Result |
| --- | --- | --- |
| GET | / | Service, version and navigation paths |
| GET | /health | Readiness, database status, Alembic revision and automation state |
| GET | /api/v1/jobs | Currently visible jobs in descending publication order |
| GET | /api/v1/jobs/{job_id} | Visible listing, employer, standardized factual summary and recorded application URL. Existing pilot destinations need independent review |
| GET | /api/v1/companies | Company directory sorted by name, optional `q`, `country`, `state`, `industry`, `sector`, `company_status` |
| GET | /api/v1/companies/{company_id} | Profile, website verification status, location, industry and description |
| GET | /api/v1/external-search-links | Safe external search URLs for restricted third-party platforms (excluding blocked hosts) |
| GET | /api/v1/taxonomy | Canonical list of 36 Indian states/UTs, 11 industries and work modes |
| POST | /api/v1/contact | Store email and message in the local inbox |

Job search accepts `q`, `location`, `state`, `city`, `company_id`, `exp_min`, `exp_max`, `fresher_only`, `recent_days`, `sector`, `work_mode`, up to 50 repeated `ids` and one `category` from `government`, `private`, `remote`, `fresher` or `international`. Filters combine. Only eligible published listings are returned.

## Administration

All paths below are relative to `/api/v1/admin`.

### Core Phase 1 resources

| Resource | Collection | Item | Editable data |
| --- | --- | --- | --- |
| /companies | GET, POST | GET, PUT, DELETE | name, sector, country, state, district, city, industry, is_mnc, website, description |
| /sources | GET, POST | GET, PUT, DELETE | name, kind, url, enabled, category_group, country, status, permitted_method, priority, scan_frequency_minutes |
| /permissions | GET, POST | GET, PUT, DELETE | source_id, collection_allowed, storage_allowed, reuse_allowed, republication_allowed, commercial_reuse_allowed, api_available, rss_available, playwright_allowed, robots_status, rate_limit_rpm, terms_summary, evidence_url, notes, expires_on |
| /career-sites | GET, POST | GET, PUT, DELETE | company_id, source_id, url, enabled, page_type, ats_provider, notes |
| /blocks | GET, POST | GET, PUT, DELETE | host, reason. DELETE unblocks the domain |
| /scans | GET, POST | GET | source_id, result, found, notes. Append-only operator/scanner log |
| /messages | GET | GET, DELETE | Submitted by the public contact form |
| /jobs | GET, POST | GET, PUT | company_id, source_id, title, location, country, location_state, location_city, work_mode, employment_type, is_fresher, description, apply_url, source_url, requisition_id, salary_text, qualification, experience_text, skills, graduation_batch, vacancy_count, deadline |

| Method | Path | Purpose |
| --- | --- | --- |
| GET | /sources/{key}/policy | Enabled, blocked, documented, granular rights and automation flags |
| POST | /jobs/{key}/{action} | verify, reject, enqueue, publish, archive or reopen |
| GET | /jobs/{key}/references | All `JobSourceReference` entries attached to a canonical job |
| GET | /publishing-queue | Paginated oldest-first entries containing job and queued_at |
| GET | /stats | Local counts including discovery, scanning and automation state. See /control for founder metrics |
| GET, PUT | /settings | Read or replace `publishing_enabled`, `page_size` and optional worker/automation flags |

### Phase 2 discovery, bulk import/export & website/career finder

| Method | Path | Purpose |
| --- | --- | --- |
| GET | /discovery/taxonomy | Indian states/UTs, industries and statuses |
| POST | /companies/imports/upload | Streaming upload (CSV, XLSX, JSON/JSONL) creating an import job and preview |
| GET | /companies/imports | Paginated import history |
| GET | /companies/imports/{key} | Import job status and chunk progress |
| GET | /companies/imports/{key}/preview | Preview mapped rows before execution |
| PUT | /companies/imports/{key}/mapping | Update column mapping |
| POST | /companies/imports/{key}/{start\|pause\|cancel\|resume} | Control chunked import execution |
| GET | /companies/imports/{key}/errors | Per-row validation error report |
| GET | /companies/export | Streaming CSV, JSON or XLSX company database export |
| POST | /companies/{key}/verify-website | Official Website Finder for one company |
| POST | /companies/verify-websites | Batch Official Website Finder |
| POST | /companies/{key}/discover-careers | Discover and verify career pages, sitemaps and ATS boards |
| GET | /discovery/runs | Incremental discovery run history |
| POST | /discovery/dataset | Run incremental authorized dataset discovery inside `data/` |
| POST | /discovery/employers | Sync companies from extracted jobs and active vacancies |
| POST | /discovery/directory/{source_id} | Run permitted JSON directory discovery |

### Phase 2 candidate sources, Smart Website Scanner, duplicates & reports

| Method | Path | Purpose |
| --- | --- | --- |
| POST | /sources/import-candidates | Idempotently import all 55 candidate job website URLs (disabled by default) |
| POST | /sources/{key}/validate | Validate DNS, robots.txt, availability and RSS/API hints |
| POST | /sources/validate-candidates | Batch validate candidate sources |
| POST | /sources/{key}/toggle | Enable or disable a source (blocks restricted/blocked hosts) |
| POST | /sources/{key}/scan-now | Trigger bounded scan for an approved, enabled source |
| POST | /sources/bulk-scan | Bulk scan selected approved, enabled sources |
| GET | /ats/adapters | Supported ATS and feed adapters |
| POST | /scanner/bulk-upload | Stream-parse TXT/CSV/JSON URL list for scanning |
| POST | /scanner/scan | Start single, multi or bulk URL scan |
| GET | /scanner/jobs | Paginated scan job history |
| GET | /scanner/jobs/{key} | Scan progress and counters |
| POST | /scanner/jobs/{key}/{pause\|resume\|cancel\|rescan} | Cooperative scan job control |
| GET | /scanner/jobs/{key}/extracted | Paginated extracted job preview records |
| POST | /scanner/jobs/{key}/save | Manually approve and save selected preview jobs as pending drafts |
| POST | /scanner/extracted/{item_id}/reject | Reject an extracted preview record |
| GET | /duplicates | Canonical jobs with attached multi-source references |
| GET | /scans/failed | Failed and skipped scans |
| POST | /scans/{key}/retry | Retry a failed scan |
| GET | /reports/export | Export CSV/JSON reports (`kind=scans\|sources\|jobs`) |

### Phase 2 local automation scheduler

| Method | Path | Purpose |
| --- | --- | --- |
| GET | /automation/status | Automation flags, worker limits (4 HTTP / 1 browser max), active tasks and RAM usage |
| POST | /automation/toggle | Enable or disable local scheduler and worker limits |
| POST | /automation/emergency-stop | Immediately stop automation and cancel running tasks/scans |
| POST | /automation/recover | Recover interrupted tasks/scans from unclean shutdown |
| GET, POST | /automation/tasks | List or create persistent scheduled tasks |
| PUT, DELETE | /automation/tasks/{key} | Update or delete a scheduled task |
| POST | /automation/tasks/{key}/{pause\|resume\|cancel\|run-now} | Task execution controls |
| GET | /automation/executions | Task execution logs and retry queue |

## Phase 3 · Evidence, release and operations

All admin paths below are relative to `/api/v1/admin`. Requests use the same local checks as the rest of the API.

| Method and path | Result |
|---|---|
| GET /control | Live founder metrics, enabled state, peak process memory, worker activity, database size and last backup time, due time, source health and recent failures |
| GET /website-review | Paginated unresolved company domains |
| POST /website-review/{id} | An operator decision with boolean `approve` and text `evidence` of at least 12 characters. Unresolved identity conflicts cannot be accepted. |
| POST /review/{id} | Send an empty object. Assess a pending job or recheck an active one. A link request needs an approved scope, matching employer and sufficient evidence. Returns state, findings, probe and reason. |
| GET /history/job/{id} or /history/company/{id} | Newest first decision history, including prior and next state and JSON evidence |
| POST /jobs/{id}/unpublish | Withdraw a published job to verified, with no new automatic release |
| POST /jobs/{id}/rollback | Reverse a publication into its manual queue. Does not undo content edits or bypass permission checks. |
| POST /jobs/{id}/quarantine | Quarantine a job, clear verified/published visibility, remove from queue/public search, and sync company hiring status. |
| POST /companies/{id}/{quarantine\|restore} | Quarantine or restore a company with logged audit trail; quarantined companies return `404` publicly and block job approval. |
| POST /permissions/{id}/{revoke\|restore} | Revoke or restore source permissions; revocation clears rights immediately and hides dependent jobs. `PUT /permissions/{id}` rejects `/robots.txt` for republication or commercial reuse (`422`). |
| POST /sources/{id}/quarantine | Disable source, revoke active grants, and quarantine dependent active jobs. |
| GET /jobs?state={quarantined\|rejected} | Filter admin jobs by state or quality blockers `missing_employer`, `missing_permission`, `unknown_location`, `invalid_qualification`; returns `quality` diagnostic summary per row. |
| GET /jobs?state=expired | Expired jobs retained for audit. Use the existing reopen action to return to pending. |
| PUT /settings | Keep existing fields and optionally set `auto_publish` and `freshness_days` (1–90, default 30). Automatic release requires the scheduler, publishing and automatic release switches. Manual release has a separate workflow. |

For public `GET /api/v1/jobs`, `q` searches FTS5 title, skills, location, state, country, qualification, experience, work mode, description, employer and industry. Combine the original filters with `industry`, `salary_min`, `salary_max`, `currency` and `posted_since=YYYY-MM-DD`. Salary bounds overlap disclosed ranges. Posting date differs from publication recency. Existing numbered pages retain total counts. Request `?cursor=start&size=25` for keyset results and pass the returned `next_cursor` URL-encoded with unchanged filters until it is null. Cursor responses contain items, size and next_cursor only.

The career discovery endpoint requires a verified website. Returned `application_candidates` are same-host or recognized ATS links for subsequent evidence checks. They are not approvals. `GET /ats/adapters` lists available code. See [source health](SOURCE_HEALTH.md) for live evidence.

## Phase 3.1C · Priority, discovery engine, candidates, batches & evidence

All admin discovery endpoints below are relative to `/api/v1/admin`.

| Method and path | Result |
|---|---|
| GET /discovery/overview | Company verification breakdown, career/ATS catalog (19 platforms), tier counts (`P0–P4`), missing Indian states, and permission review queue |
| POST /companies/enrich-offline | Deterministic offline enrichment (geo states, PINs, industries, LEI/CIN registration IDs, clean display names) |
| GET, PUT /priority/weights & POST /priority/recompute | Inspect or tune priority weights (`0–100` tiers) and persist batch scores cleanly |
| GET /companies/{id}/candidates & POST /companies/{id}/candidates | Inspect candidate URL evidence history and add reviewed website candidates (with SSRF checks) |
| POST /companies/{id}/candidates/{cid}/decide | Approve or reject a specific website candidate with recorded operator evidence |
| GET /companies/duplicates & POST /companies/{id}/merge | Inspect normalized name/domain duplicate pairs and quarantine/merge duplicate records |
| GET, POST /discovery/batches & GET /discovery/batches/{id} | List, queue/execute bounded resumable discovery batches (`max_requests`, `max_duration_seconds`) and inspect per-item logs |
| POST /discovery/batches/{id}/{run\|pause\|resume\|cancel\|retry} & GET /discovery/batches/{id}/export | Cooperative batch execution, failed-item retry queue, and CSV/JSON batch reports |
| POST /sources/{id}/discover-permission | Fetch robots.txt and legal/terms/privacy pages to populate `discovered_policy_url` and `attribution_requirements` (fail-closed) |
| GET /companies (filters) & GET /career-sites (filters) | Filter by `priority_tier`, `website_status`, `industry`, `state`, `city`, `sort=priority_desc` or `ats_provider`, `verification_status` |

Public `GET /api/v1/companies/{id}` now includes `verified` `career_pages` and `active_vacancies_count`, omits unverified `website` links (`website_status != 'verified'`), and displays `actively_hiring` strictly when `active_vacancies_count > 0`.

### Task types

Only with explicit authorization, create paused tasks with `POST /automation/tasks`. Supply name, task_type, optional source_id, interval_minutes, max_retries, backoff_seconds and optional payload.limit. Existing company_discovery, website_verify, source_scan, incremental_refresh and source_validate are joined by career_discovery, job_verify, publish, expiry_check and backup. Collection tasks require a permitted source ID. The task interval and next_run_at control scheduled release. Use a source ID to restrict verification, expiry and publishing batches. The global scheduler, individual task and separate automatic publishing switch default off. Emergency stop disables automation and automatic publishing. No task needs to be enabled for normal startup.

## Phase 3.1D · Data acquisition, seed matching, ATS catalog & permission outreach

All admin acquisition endpoints below are relative to `/api/v1/admin/acquisition`.

| Method and path | Result |
|---|---|
| GET /overview | Seed registry counts, 8-bucket website input queue summary, pending seed match review count, outreach request count, and 19-platform ATS matrix |
| GET, POST /datasets & POST /datasets/seed-registry | List or register researched company datasets (`dataset_sources`) and seed/refresh the 15-source research baseline idempotently |
| POST /datasets/{id}/probe | Perform an SSRF-validated HTTP probe against a dataset source to update reachability/header evidence |
| GET /queue & POST /companies/{id}/manual-seed | Filter companies by website acquisition bucket (`missing_website_seed`, `ready_for_verification`, `awaiting_identity_review`, `awaiting_permission_review`, `website_verified`, `website_rejected`, `website_inactive`, `temporarily_unavailable`) and attach manual website candidates |
| POST /seeds/upload, GET /seeds/jobs & GET /seeds/jobs/{id}/preview | Stream CSV/XLSX/JSON seed uploads to `data/imports/`, suggest target column mappings, and preview up to 100 rows without persisting candidates |
| PUT /seeds/jobs/{id}/mapping & POST /seeds/jobs/{id}/execute | Save verified column mappings and run license-gated dry-run or live candidate-only seed imports (`max_rows <= 500`) with exact/strong/possible/conflicting matching |
| POST /seeds/jobs/{id}/rollback & GET /seeds/jobs/{id}/export | Cleanly roll back a live seed batch (preserving verified records) and export CSV or JSON match/error reports |
| GET /seed-matches & POST /seed-matches/{id}/decision | Review `possible_match` / `conflicting_match` seed rows and approve/attach or reject manually without auto-merging ambiguous companies |
| GET /ats/catalog & GET /onboarding/sources, /onboarding/sources/{id} | Inspect the 19-platform ATS matrix (`12` fixture-tested adapters, `7` detection/HTML-fallback) and 14-point fail-closed source onboarding checklists |
| GET /permission-requests/templates, GET/POST /permission-requests & POST /permission-requests/{id}/status | Generate and track manual employer permission outreach drafts (`auto_send_enabled=false`; never sends outbound mail or requests) |

## 3.1E contract changes

- `GET /api/v1/admin/acquisition/overview` adds `metrics`. Imported rows and distinct matches exclude dry runs and rollbacks. New website verification is scoped to applied seeds. Career pages, permission requests awaiting a decision, rejected jobs and publication eligibility are registry totals. Provider hints are distinct names. Collected vacancies require canonical scanner references after seeding. Latest batch request use includes the linked research event where present.
- Create sources disabled. Activate through `POST /api/v1/admin/sources/{id}/toggle` with an enabled, verified employer endpoint and the documented rights. Unauthorized enable and scan requests return 409. The manual confirmation field cannot grant rights. Omitted storage and republication switches default to false. Revoked permissions need explicit restoration.
- Logging a granted draft requires a non-robots evidence URL. It changes correspondence status only. A draft uses the verified career URL for the selected source or the confirmed employer site.
- Manual verify, enqueue and publish use the vacancy review findings. Missing, stale or conflicting evidence returns 409. Public reads recheck expiry, posting age, identity, endpoint and grant.

## Phase 3.1F · Local search isolation, Scan Now & manual/file job imports

- `GET /api/v1/jobs` & `GET /api/v1/jobs/{job_id}` support `scope=auto|local|public` (returning `private_local` verified jobs only on verified direct loopback requests; forwarded external `x-forwarded-host` or `scope=public` strictly return `public_export` published jobs only), plus `employment_type`, `job_category`, `qualification`, `country`, and `experienced_only` filters alongside FTS5 `q` and cursor pagination (`coalesce(published_at, local_published_at, posted_at, created_at)`).
- `GET /api/v1/public-export/jobs` & `GET /api/v1/public-export/jobs/{job_id}` strictly expose `visibility_scope == 'public_export'` records (`total=0`, returning `404` for all `private_local` jobs).
- `GET /api/v1/external-search-links` returns dynamically parameterized search links across 16 platforms (LinkedIn, Naukri, Indeed, foundit, Glassdoor, Wellfound, Internshala, Cutshort, Hirist, Instahyre, TimesJobs, Freshersworld, GulfTalent, Bayt, NaukriGulf, FreshersNow) for `q`, `location`, `work_mode`, and `fresher_only` without scraping restricted hosts.
- `GET /api/v1/admin/sources/scan-summary` and `POST /api/v1/admin/sources/{id}/scan-now?auto_activate_local=...` surface permission readiness (`can_scan_locally`, `collection_allowed`, `local_display_allowed`, `commercial_reuse_allowed`), run permitted local collection, and keep `GET /api/v1/admin/reports/export?kind=jobs&scope=public|all` safely partitioned (`scope=public` hides `private_local` rows).
- `POST /api/v1/admin/job-imports/{manual|urls|upload|batches/{id}/execute}`, `GET /api/v1/admin/job-imports/{batches|fields}` & `POST /api/v1/admin/jobs/{id}/{activate-local|deactivate-local}` support manual factual entry, zero-scrape URL references, streaming CSV/XLSX/JSON batch imports with expiry checks (`max_rows=500`), and `.gov`/`.gov.in` sector inference.

## Phase 3.1G · local scheduling and dates

Use the existing loopback JSON guards. All paths below are under `/api/v1`. UTC timestamps have no suffix in SQLite and the FastAPI output. Frontend date labels use local time.

| Method | Path | Behavior |
|---|---|---|
| GET | /admin/automation/status | General scheduler flags and PID, `feed_worker_busy`, and `local` with state, counts, sources, intervals, errors, last attempts, next runs and a boolean USAJOBS check. |
| POST | /admin/automation/local/{action} | Send an empty JSON object. The allowed actions are start, stop, pause, resume, scan and reset. Reset clears the emergency latch only. Scan requires running mode. |
| PUT | /admin/automation/local/interval/{source_id} | Send an integer `minutes` at least the source minimum and at most 43200. Cannot shorten cooldowns. |
| POST | /admin/automation/emergency-stop | Stop both queues, cancel work and turn off automatic publishing. |
| GET | /jobs | The default order is newest activation. `posted_since` always uses the original posting date. `recent_days=1` defaults to posted today. Add `date_basis=discovered` for first discovery today. Other durations are rolling periods. |
| GET | /jobs | `country` is the primary code. `eligible_in` also includes explicitly listed eligibility codes and powers the region selector. The international category excludes IN and ZZ. Experienced requires a positive recorded minimum and excludes freshers. Qualification filters match normalized degree tokens. |

A listing includes `posted_at`, `discovered_at`, `attribution_url`, required and preferred qualifications, remote scope and eligibility evidence. The public export and public-scope detail endpoints retain the stricter publication predicate.

### Phase 3.1H

GET `/api/v1/home` returns rights-filtered totals and country, industry, role, degree and company facets. GET `/api/v1/jobs?closing_soon=true` includes the current UTC date through six days ahead. Company lists and detail also accept `scope=public`. GET `/api/v1/admin/automation/registry` evaluates enrolled grants, observed coverage, additional career candidates and recent scan history locally. The registry sends no outbound requests.

## Local member and editorial routes

All routes under `/api/v1/member` require local requests. The account cookie is HttpOnly and restricted to that path. All writes use JSON. See [local setup](LOCAL_ROADMAP.md).

| Methods | Relative paths | Result |
|---|---|---|
| POST | `auth/register`, `auth/login`, `logout`, `erase` | Local account and session lifecycle |
| GET | `session`, `me`, `resume.docx` | Optional session, private account export and saved resume |
| PUT | `profile`, `tracker` | Saved resume, alert preferences and personal application state |
| POST | `analysis`, `support` | Local text comparison and a private case |
| POST | `trial`, `sandbox`, `sandbox/{id}/refund` | Simulated entitlements only |
| GET | `articles`, `articles/{slug}` | Released local articles only |
| GET | `office` | Operator dashboard, most recent 100 cases, members and articles |
| PUT | `office/article`, `office/cases/{id}` | Operator drafts and local responses |
| POST | `office/article/{id}`, `office/accounts/{id}/{action}` | Editorial transitions and local suspension controls |

The local `/api/v1/member/hiring` GET endpoint returns member-specific hiring records. POST `register` and `draft` open review requests. Only an independent operator can use `verify/{key}` or `link/{key}`. The applicant must affirm consent to `apply/{key}` and can withdraw via `application/{key}/withdraw`. Verified representatives use `shortlist`, `interview` and `decline` on applications for their own eligible postings.
