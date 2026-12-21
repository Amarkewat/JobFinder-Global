# Phase 3.1H verification · 21 December 2026

- Verified the exact 56-file private 3.1G checkpoint `196154e`. Two restored SQLite backups matched all 33 tables with integrity and foreign keys intact. No migration for H.
- Alembic check, 104 isolated tests, ESLint, TypeScript and production webpack build passed. The first browser run expected the previous 19-item ATS heading. Updated it to 21 and reran the desktop and mobile workflow successfully. All 46 HTTP checks returned 200. Corrected the separate manual Chrome harness to inspect pause on the automation route. Nine live routes passed at 1366 and 390 pixels including India attribution and the review registry.
- A managed scheduled scan changed the top card of an already open Chrome homepage after 16 seconds. The document stayed in place. Local detail returned 200 and two public detail reads returned 404. Public search, home facets, export and admin public report were empty. No overlapping fresher and experienced matches.
- 11:22 IST checkpoint sample during the rolling first cycle. 25 total successes including seven baseline, no failures, 1,428 distinct private API links, 1,427 searchable, 288 primary IN, 297 explicitly IN-eligible, 1,043 primary international and 96 unspecified. Zero government and zero apprenticeship matches. 703 posted today and 1,073 first discovered today. All 1,492 database rows, including 64 legacy review records, matched FTS5 titles and countries.
- Isolated `.venv/bin/python -m scripts.benchmark_search` with synthetic pending records, two warm-ups and 30 measured FTS5 lookups with filters and 25 results. Median and p95 in milliseconds were 1.50 and 1.79 at 10k, 11.04 and 16.60 at 50k, 22.46 and 31.53 at 100k. This excludes HTTP, visibility joins and rendering. No fixtures entered the workspace database.

# Phase 3.1G verification · 21 December 2026

| Check | Evidence |
|---|---|
| Phase 3.1F checkpoint | Verified private origin and base, 52 exact changes, credential exclusion and unchanged live data. The remote and local SHA matched `d5512daa47463656123586bf309289c3492baf26`. |
| Database | Before upgrade, the restored online backup matched all 32 tables. Disposable upgrade, drift check, downgrade to e7b2c9a4d510 and second upgrade passed. Only the forward migration ran live. The post-run backup restored all 33 tables with matching contents, successful integrity and zero foreign key errors. |
| Development checks | The initial run had 91 passes and an outdated migration-head assertion. Kept the explicit historical upgrade and added the current head before drift checking. The targeted suite and 98-test run passed. A further qualification and eligibility regression brought the final count to 99 passed. |
| Full suite | `./scripts/check-project.sh --full` passed with Alembic drift, 99 pytest cases, ESLint at zero warnings, Next route generation, TypeScript, production webpack build, Chrome desktop/mobile and 46 local HTTP 200 responses. The production browser test uses temporary SQLite and intercepted provider HTTP. It observed a scheduled fixture on the same open homepage and in FTS search, verified public isolation and exercised pause, resume and stop. |
| Controlled integration | Opened a six-card homepage in Chrome, started the private worker from Admin → Automation and observed a new Remote OK card without replacing the document. The job had scheduled ingestion, matched a keyword query in the API and browser, and returned 404 in both public detail paths. The four providers were live. No manual publish action was used. |
| Additional safeguards | Added an immediate pre-send rights check, restricted redirects, closure and scam indicators, and scan history writes after the first live requests. Isolated checks passed. A read-only audit of all 549 provider records found zero invalid route patterns, closure or scam pattern hits. No extra live polling to repeat the initial batch. |
| Isolation | Public job list, export and public admin report all returned zero. The API suppressed private listings for an external forwarded host. Next returned 403 for foreign forwarding on HTML and API requests. All seven grants have commercial and republication rights off. |
| Restart | Stopped and restarted managed services, then started again. The PID did not change on the second start. Queue IDs, next times, scan IDs, mode and totals matched across restart. Live Chrome checks on seven routes at 1366 and 390 pixels passed without page exceptions or horizontal overflow. |
| Index | 613 jobs, 613 FTS5 entries and zero title or country discrepancies. All 549 private source records have distinct canonical application links. The 64 previous audit records remain separate. |

### Controlled first cycle

| Source | Parsed | New active | Duplicates | Other rejected |
|---|---:|---:|---:|---:|
| Remotive | 14 | 0 | 14 | 0 |
| Remote OK | 99 | 12 | 87 | 0 |
| Himalayas browse | 20 | 0 | 20 | 0 |
| Arbeitnow | 300 | 137 | 113 | 50 |
| Himalayas India | 20 | 19 | 1 | 0 |
| Himalayas UAE | 20 | 18 | 2 | 0 |
| Himalayas Saudi Arabia | 20 | 8 | 12 | 0 |
| Total | 493 | 194 | 249 | 50 |

The counts describe one window per endpoint. The first cycle retained only aggregate rejection counts. A precise explanation per rejected row is unavailable. New activation can reflect both newly posted and previously unseen openings. The source window for Arbeitnow increased from 250 to 300. At the snapshot 158 active records were posted today and 194 were first discovered today. The two sets can overlap.

The 548 visible vacancies include 18 with primary code IN, 458 with another known primary country and 72 with unknown or regional location. India appears in the explicit location or eligibility fields of 21 jobs. The equivalents are 21 for UAE and 17 for Saudi Arabia. These eligibility totals can overlap. 20 fresher and 202 positive-experience matches have zero intersection. Other roles may omit numeric experience. The 354 previously active jobs remained visible at the snapshot. One old provider listing remains pending.

No live USAJOBS call with credentials, employer outreach, Indian government crawling, commercial automation, new publication, deployment, paid services or payments were performed.

---

# Phase 3 verification · 19 December 2026

Python 3.12.16, Node 22.23.5, Next.js 16.5.3, local SQLite, Chrome and Playwright on macOS. All generated test fixtures used private temporary databases.

| Check | Outcome |
|---|---|
| Independent baseline | 25 Python tests, frontend lint, type checks, production build and isolated browser workflow passed. The live script made 38 HTTP requests on this checkout, including direct and proxied endpoints. |
| Final automated suite | 56 passed, including the original 25 and 31 Phase 3 cases. ESLint with zero warnings, Next type generation, TypeScript and production webpack build passed. |
| Database | Verified backups, private upgrade → downgrade → upgrade with original-row comparisons, foreign keys, integrity check and Alembic drift checks passed. After live upgrade all original job fields except intentional review timestamps matched, as did all 53 existing companies, 55 grants, 56 sources, scans, previews and references. FTS had one entry per 64 canonical jobs. |
| Browser | Isolated production workflow passed desktop/mobile, including theme, operator workflow, contact, job review, website queue, controls and search filters. Additional read-only live Chrome checks at 1366 and 390 pixels visited 30 routes each with no console warnings/errors, page exceptions, alerts or horizontal overflow. |
| HTTP | 39 requests returned 200, including readiness, docs, proxy comparisons, job and company details, public routes, admin and the new website review route. |
| Safety and scheduler | DNS64 matching, mixed address rejection, private addressing, redirects, cached robots denial, blocked and missing grants, retry exhaustion, crash recovery, disabled dispatch, backup, emergency stop, expiry vs outage and manual rollback exercised. |
| Discovery | [Health and live source evidence](SOURCE_HEALTH.md). No external collection runs as part of the test suite. |

## FTS5 benchmark

Run `.venv/bin/python -m scripts.benchmark_search`. A new local SQLite file was populated incrementally with synthetic pending-only records. The source was disabled. A prefix conjunction across title, skill and city, a salary lower bound, a company join and a descending ID boundary returned 25 results. Reported times are 30 warm SQLite queries after two warmups, excluding HTTP and rendering. These are query benchmarks, not end-to-end service latency.

| Rows | Incremental insert and indexing | Median | p95 |
|---:|---:|---:|---:|
| 10,000 | 1.25 s | 1.51 ms | 1.84 ms |
| 50,000 | 5.57 s | 9.95 ms | 15.30 ms |
| 100,000 | 7.16 s | 20.41 ms | 30.46 ms |

All synthetic rows remained pending. The temporary directory was cleaned up on exit. Automatic publication, scheduler and expiration behavior were tested in isolation only. The live workspace retained the operator's existing publication choices.

## Memory system checks · 19 December 2026

<!-- ai:tests -->
Passed 104 isolated tests, lint, types, production build, mobile and desktop, live routes, isolation, FTS benchmarks and two backup restores.

Verified the existing startup command in place. The stop script passed shell syntax validation and a run with isolated empty process records. No live service was stopped. No source probe, provider query, scheduling, publication or new migration was part of this work. Seven workspace skills passed local format validation. The Antigravity command menu was not exercised.

Repeated the disposable search benchmark independently with the same script and workload. The incremental insert times were 1.19 s, 4.85 s and 5.91 s. Median and p95 in milliseconds were 1.44 and 1.55 at 10,000, 9.98 and 12.86 at 50,000, and 20.08 and 23.43 at 100,000. The original observations above remain historical measurements.

| Verification for this handover | Observed result |
|---|---|
| `./scripts/check-project.sh --full` | Passed. No pending upgrade operations. 62 Python tests passed, comprising the prior 56 plus six handover tests. ESLint with zero warnings, Next type generation, TypeScript and production webpack build passed. |
| Local memory tests | Six cases passed separately and in the full run. They cover unlisted paths, summary selection, stable refresh, manual sections, unsafe markers, concurrent edits, links, private filenames, missing databases and read-only SQLite. |
| Database | Revision `c0326b7d3aa1` matched head. Integrity and quick checks returned ok. No foreign key violations. 64 FTS entries for 64 jobs. All 58 registry URLs, methods, states, availability values, source switches, rights flags and recorded evidence matched the documented rows. |
| Browser and HTTP | Isolated production Chrome workflow passed desktop and mobile. All 39 live HTTP checks returned 200. A separate read-only Chrome pass visited 14 public routes and 16 admin routes per width at 1366 and 390 pixels. Zero page errors, console errors, console warnings, visible alerts or overflow. Browser requests were restricted to loopback reads. |
| Git and documentation | 28 required documents, local links, 144 consecutive feature IDs, seven skill definitions and one rule checked. The temporary-index dry run passed for 111 paths. No staged changes. Tracked ignored files check returned none. The initial and final content digests matched for pre-existing modified and untracked application and test sources. |

The additional live sweep used the existing public pages, one job and one company detail, each category and links from the administration navigation. It was run separately from `--full`. The live sweep and Git dry run are time-specific observations. They do not verify external services, permission validity or hosted operation.

## Local checkpoint verification · 19 December 2026

- Compared the manifest with Git's 35 modifications and 76 untracked paths. Inspected all 163 proposed tree files and 87 Phase 1 files, including 198 distinct path and content combinations. The local review covered file types, ignore rules, private paths, contact patterns, authentication strings, provider key formats, credential-bearing URLs, long opaque strings and high-entropy values. Checked findings against fixtures, public references, dependency metadata and timestamps. No live credentials were identified. Pattern scans cannot prove absence of all sensitive information. The earlier personal Git identity and workstation-specific path require review before any upload.
- The new SQLite online backup matched the complete logical dump of the source, the schema head and all 25 table counts. Both copies passed integrity and foreign key checks. The backup is owner readable and writable only and excluded from the checkpoint.
- Copied the proposed files to a temporary directory, reused installed dependencies, initialized a disposable database and ran migration checks, `./scripts/test.sh` and the isolated Chrome workflow. All 62 Python tests, lint, type checks, production build and desktop and mobile workflow passed. A separate read-only `scripts/check_site.py` run returned 39 HTTP 200 responses. The earlier 30-route live sweeps were not repeated for this checkpoint.

## Post-handover & Phase 3.1 initial audit checks · 19 December 2026

Verified dynamically in strict read-only SQLite mode and against the running loopback services (`127.0.0.1:8000`, `localhost:3000`) after refreshing project memory and writing [docs/PHASE_3_1_AUDIT.md](PHASE_3_1_AUDIT.md) and [docs/PHASE_3_1_PLAN.md](PHASE_3_1_PLAN.md). No database mutations, external probes, scheduled runs, commits, or pushes occurred. Note: the standalone 30-route live Chrome visual sweep and FTS benchmark were not re-run (unchanged codebase from `d6a381a`).

| Check | Command | Observed result |
|---|---|---|
| Git remote & sync | `git rev-list --left-right --count HEAD...origin/main` | `0 0` at `d6a381a76fa79adc8f35065e14dbed8e7f809947` on `https://github.com/Amarkewat/JobFinder-Global.git`. |
| Migration drift | `./scripts/migrate.sh check` | Passed (`No new upgrade operations detected.`, DB at `c0326b7d3aa1`). |
| Python, Lint, Types & Build | `./scripts/test.sh` | Passed in 17s: `62 passed in 5.12s`, `eslint . --max-warnings 0`, `next typegen && tsc --noEmit`, `next build --webpack`. |
| Isolated browser workflow | `.venv/bin/python tests/browser_smoke.py` | Passed in 31s (`Browser workflow passed on desktop and mobile.` on disposable SQLite copy). |
| Live loopback HTTP checks | `.venv/bin/python scripts/check_site.py` | All `39` HTTP requests to `127.0.0.1:8000` and `localhost:3000` returned `200`. |
| Project memory, SQLite integrity & Git dry run | `./scripts/check-project.sh` and `./scripts/check-project.sh --checkpoint` | Passed: 28 docs, 144 inventory entries, 7 skills, SQLite `quick_check` / `foreign_key_check` / `job_fts=64`, and temporary-index dry run across reviewed paths in `docs/CHECKPOINT_FILES.txt`. |

## Phase 3.1B remediation & extraction quality verification · 19 December 2026

Verified across isolated databases, a disposable SHA-256-verified backup copy (`data/backups/jobfinder-20261219T162139328562Z.sqlite3`), migration round-trips (`c0326b7d3aa1 -> f3b19c4d2e10 -> c0326b7d3aa1 -> f3b19c4d2e10`), and post-remediation live local verification (`data/jobfinder.sqlite3`, port `8765` left undisturbed). Zero external job collection ran.

| Check | Scope / Command | Observed result |
|---|---|---|
| Full automated test & build suite | `./scripts/test.sh` | Passed: `69` Python tests (62 prior + 7 Phase 3.1B suites covering bounded required/preferred qualification parsing, remote/Brazil/France/India ambiguity country inference, HQ separation, HTML nav/category/AI-tool false-vacancy rejection, RSS verification + negative third-party RSS refusal, manual safety gates, `/robots.txt` API 422 rejection, quarantine & permission revocation FTS unpublishing, audit event logging, idempotent remediation, backup restore, and `c0326 -> f3b19` migration compatibility), `eslint . --max-warnings 0`, `next typegen && tsc --noEmit`, `next build --webpack`. |
| Isolated browser workflow | `.venv/bin/python tests/browser_smoke.py` | Passed on desktop (1366) & mobile (390) viewports against isolated disposable database and ephemeral Next/Uvicorn servers (`0` console/page errors). |
| Migration & backup restore verification | Empty DB & backup copy `upgrade -> downgrade -> upgrade` + `./scripts/migrate.sh check` | Passed cleanly with zero drift at head `f3b19c4d2e10`; `PRAGMA integrity_check == ok`, `foreign_key_check == []`, identical pre/post table counts & logical dump on backup restore. |
| Disposable & live idempotent remediation | `apply_phase31b_remediation` (Pass 1 & Pass 2 idempotency) | Pass 1 applied `3` quarantined jobs (`#1, #3, #4`), `5` rejected HTML nav jobs (`#60–64`), `1` quarantined company (`#53`), `2` hiring demotions (`#2, #3`), `48` company HQ country fixes (`IN -> ZZ`), `3` source governance actions (`#32, #37, #56`), `2` revoked `robots_only` permissions (`#32, #37`), `59` re-normalized jobs (`#5->BR`, `#8->FR`, `#16->US`, zero `be`/`iti`/`me` tokens). Pass 2 returned all zeros (`idempotent`). |
| Live public/admin & route verification | `.venv/bin/python scripts/check_site.py` + loopback API assertions + `./scripts/check-project.sh` | All `38` route probes returned HTTP `200`; `/api/v1/jobs` returned `total=0`; `/jobs/{1,3,4,60..64}` and `/companies/53` returned HTTP `404` on both backend and Next.js proxy; admin filters verified (`quarantined=3`, `rejected=5`, `unknown_location=51`, `missing_employer=64`, `missing_permission=64`, `invalid_qualification=0`); `automation_enabled=False`, `auto_publish=False`, `job_fts=64`, `integrity_check=ok`, `foreign_key_check=[]`. |

## Phase 3.1C company discovery, verification engine & pilot checks · 19 December 2026

Verified across empty/disposable migration round-trips (`f3b19c4d2e10 -> a4c8d1e2b709 -> f3b19c4d2e10 -> a4c8d1e2b709`), SHA-256-verified pre-3.1C (`jobfinder-20261219T164548103013Z.sqlite3`) and post-pilot (`jobfinder-20261219T170542063041Z.sqlite3`, SHA-256 `2035d164050dcc348965be158d86f9ec51b6289768f984ffdf8dff9cc837e029`, disposable restore verified) backups, full `./scripts/check-project.sh --full`, live controlled 25-company pilot Batch #1, and loopback route/SSRF/resource inspections (port `8765` left undisturbed).

| Check | Scope / Command | Observed result |
|---|---|---|
| Full suite (`--full`) | `./scripts/check-project.sh --full` | Passed in 57s: `28` docs & `144` inventory entries valid, `./scripts/migrate.sh check` (`a4c8d1e2b709` zero drift), `75 passed in 10.35s` (`69` prior + `6` Phase 3.1C suites: offline PIN/city/industry enrichment, ambiguous-city refusal, priority weight recalculation & P0–P4 tiers, multi-signal corporate verification, similar-name/parked/inactive/other-org/domain-conflict/SSRF rejection, unverified website career save refusal, 19-platform ATS & board-ID detection, stock/mutual-fund career exclusion, terms/legal/privacy & `robots_only` prohibition refusal, resumable batch budget stop/resume/cooldown/retry/cancel/CSV-export & duplicate merge), `eslint . --max-warnings 0`, `next typegen && tsc --noEmit`, `next build --webpack`, isolated desktop & mobile Playwright workflow, and all `38` HTTP `200` checks via `scripts/check_site.py`. |
| Migration & backup restore verification | Empty DB & backup copy `upgrade -> downgrade -> upgrade` + disposable backup restore | Zero warnings / zero drift at head `a4c8d1e2b709`; post-pilot restore verified `PRAGMA integrity_check == ok`, `foreign_key_check == []`, `companies == 10053`, `jobs == 64`, `job_fts == 64`. |
| Live offline enrichment & priority scoring | `run_offline_enrichment(db)` on `10,053` records | `states_filled=2,195` (missing Indian states reduced `2,640 -> 445` across `33` states/UTs without guessing `20` ambiguous cities), `industries_enriched=3,147`, `registration_ids=10,000`, `display_names=10,053`, tiers `{'P0': 0, 'P1': 2, 'P2': 7061, 'P3': 2937, 'P4': 53}`. |
| Controlled Pilot Batch #1 & permission refresh | Bounded 25-company batch (`max_requests=100`, `max_duration=1200s`) + policy link refinement | Finished `completed`: `37/100` external HTTP requests (`0` budget exhaustion, `0` crashes), `2` verified sites (`#131` `www.torusdigital.com` + `/careers` + `/terms-and-conditions` `"No reproduction"`, `#1640` `vunetsystems.com` + `/company/careers` + `/terms-of-service` `"All Rights Reserved"`), `1` `inactive` placeholder (`#6087` Perceptyne), `22` skipped unknown because `wikidata.org/robots.txt` disallows `/w/api.php`. Both `#131` & `#1640` sources remain disabled (`enabled=0`). |
| Live endpoint & resource checks | Loopback API/SSR probes + `ps` / `lsof` on 8 GB M2 | Public `/api/v1/jobs` `total=0`; `/api/v1/companies/53` `404`; `/companies/131, 1640, 6087` & `/admin/companies` HTTP `200`; backend RSS `~65.0 MB` + frontend RSS `~33.0 MB`; PID `27969` on `127.0.0.1:8765` undisturbed (`~9.9 MB` RSS). |

## Phase 3.1F real job activation & local search checks · 20 December 2026

Verified across pre-3.1F (`jobfinder-20261220T164715771867Z.sqlite3`, SHA-256 `5675a33f52d12eada61dfa67db27e3502a78538f7e9736253da6696acedbf9ec`) and post-pilot (`jobfinder-20261220T170956193179Z.sqlite3`, SHA-256 `2c9494ef1ba16bdfd8ec83932e3e2f9cb623d6c6deca3d94cc9bd3f0f79bb559`) restore-tested SQLite backups, disposable & live Alembic migration (`c2e4f8a1d309 -> e7b2c9a4d510`), full isolated test & Playwright suites, and live local pilot execution (`59 / 200` HTTP requests total).

| Check | Scope / Command | Observed result |
|---|---|---|
| Full automated test & build suite | `./scripts/test.sh` | Passed: `92 passed in 17.79s` (`88` prior + `4` Phase 3.1F suites covering `private_local` vs `public_export` isolation, permission revocation hiding localhost results, government `.gov.in` sector inference, offline URL reference & manual CSV/XLSX/JSON batch import with expired deadline `422`/skip checks, all 16 external search platforms, Arbeitnow/Himalayas/Remotive/RemoteOK/USAJOBS parsers, and `c2e4 -> e7b2` migration & backup restore), `eslint . --max-warnings 0`, `next typegen && tsc --noEmit`, `next build --webpack`. |
| Isolated browser workflow | `.venv/bin/python tests/browser_smoke.py` | Passed on desktop and mobile (`Browser workflow passed on desktop and mobile.`), including `/internships`, `/experienced-jobs`, `/external-search?q=python&location=Pune`, `/admin/sources` (`Scan Now`), and `/admin/job-imports` with zero console/page errors. |
| Bounded live 4-API pilot & filter checks | Live `run_scan_job` pilot (`8` requests) + FastAPI API checks | Extracted `383` items across `#100` Remotive (`14`), `#101` Remote OK (`99` / `91` unique), `#102` Himalayas (`20` / `19` new), `#103` Arbeitnow (`250` / `231` new, `4` dups); **354 verified locally searchable** (`1` stale >30d item `#78` held `pending`), **`0` publicly published**, `public-export/jobs` `total=0`, `scope=public` `total=0`, forwarded external host `total=0`; `fts_python=49`, `fresher_only=14`, `experienced_only=341`, `remote=158`, `internships=9`, `engineering_it=171`, `data_ai=33`, `ext_search_links=16`. |
| Database integrity & backup restore | `./scripts/migrate.sh check` + `PRAGMA integrity_check` + restore test | Revision `e7b2c9a4d510 (head)` zero drift; `integrity_check == ok`, `foreign_key_check == []`, `job_fts == 419 == jobs`, `companies == 10301`, `sources == 104`, `automation_enabled == 0`, `auto_publish == 0`; `127.0.0.1:8765` undisturbed. |

## Phase 3.1D acquisition, dataset intelligence & ATS checks · 20 December 2026

Recovered the interrupted Antigravity Phase 3.1D working tree via local encrypted snapshots (`data/recovery/` + `data/backups/recovery-31d.s2ohmY/`), verified disposable SQLite round-trips (`a4c8d1e2b709 -> c2e4f8a1d309 -> a4c8d1e2b709 -> c2e4f8a1d309`), pre-3.1D backup (`jobfinder-20261220T150455797697Z.sqlite3`, SHA-256 `43c539c2d932de9ca98e547fd3cead8a3ed8d1d085964097af89f52b933881cd`) and post-3.1D backup (`jobfinder-20261220T150818469277Z.sqlite3`, SHA-256 `55f019d5de70950ef942e0ee8bc960fde5bb143990833f77dc0a384fef07a757`), upgraded live SQLite cleanly to `c2e4f8a1d309`, seeded all `15` researched datasets, and ran full end-to-end verification (leaving port `8765` undisturbed).

| Check | Scope / Command | Observed result |
|---|---|---|
| Full test & build suite | `./scripts/test.sh` | Passed: `82 passed in 13.75s` (`75` prior + `7` Phase 3.1D suites covering 15-dataset license gating, SSRF dataset reject `422`, CSV/XLSX/JSON seed upload, column mapping, dry-run & live apply, verified-domain preservation, duplicate/conflicting manual match resolution, reversible batch rollback, CSV/JSON report exports, 8-bucket website input queue & candidate-only batch hard caps `50/200/1800s`, Recruitee/Workable/Oracle/Teamtailor ATS adapters & 19-platform honest matrix, 14-point fail-closed source onboarding checklist & manual outreach drafts), `eslint . --max-warnings 0`, `next typegen && tsc --noEmit`, `next build --webpack`. |
| Isolated browser workflow | `.venv/bin/python tests/browser_smoke.py` | Passed on desktop and mobile viewports against an isolated disposable database (`Browser workflow passed on desktop and mobile.`), covering `/admin/acquisition` tab loading (`datasets`, `seeds`, `queues`, `ats`, `outreach`) cleanly under concurrent `Promise.all` requests with `0` console/page errors. |
| Migration & backup restore verification | `./scripts/migrate.sh check` + disposable round-trip + backup restore | Passed cleanly with zero drift at `c2e4f8a1d309 (head)`; `PRAGMA integrity_check == ok`, `foreign_key_check == []`, `companies == 10053`, `jobs == 64`, `job_fts == 64`. |
| Live loopback HTTP & API checks | `.venv/bin/python scripts/check_site.py` + loopback API probes | All `39` HTTP route checks (including `/admin/acquisition`) returned `200`; `/health` reported `revision=c2e4f8a1d309`, `automation_enabled=false`; `/api/v1/admin/acquisition/overview` reported `datasets_total=15`, `datasets_with_websites=2`, `datasets_eligibility={"enrichment_only": 1, "manual_download": 2, "ineligible": 12}`, `queue_counts.missing_website_seed=10049`, `ats_catalog=19` (`12` adapters, `0` authorized); `/api/v1/jobs` returned `total=0`; `/api/v1/companies/53` returned `404`. |
| Memory, security & resource checks | `./scripts/check-project.sh` + `ps` / `lsof` + `gh repo view` | Verified `28` required docs, `144` feature entries, `7` workflows, private GitHub repo (`isPrivate=true`, `Amarkewat/JobFinder-Global`), loopback backend (`PID 75688`, `43,504` KB RSS) + frontend (`PID 75710`, `25,216` KB RSS), and unrelated `127.0.0.1:8765` process (`PID 27969`, `10,176` KB RSS) untouched. |

## Phase 3.1E acceptance · 20 December 2026

Baseline 82 passed. Tightening the gates initially exposed 15 fixture failures. Positive cases now establish verified identities and explicit scoped grants. The second run exposed a tracking-query lookup mismatch. The scanner now resolves that case to the registered URL and sends only that destination. All previous assertions remain. Six new tests cover bypasses, rights changes, tenant identity, visibility, provenance and unsupported grants.

- `./scripts/check-project.sh --full` passed with 88 Python cases, zero lint warnings, Next type generation, TypeScript, webpack production build, desktop and mobile Chrome smoke tests in an isolated database, 39 HTTP 200 checks and no migration drift.
- A separate read-only Chrome pass verified all eleven metrics and all six Acquisition Center tabs against the local data. The seed tab initially scrolled horizontally. After fixing file-input containment and grid sizing, every tab fit 390 and 1,440 pixels. All 32 drafts were reachable. No browser errors or external requests.
- All 99 source checklists denied collection and publication. The public list was empty and every canonical job detail returned 404. The 64 FTS documents matched job and employer fields. No live vacancy sample was permitted.
- Pre-pilot and post-pilot backup SHA-256 digests began with `55f019d5de70` and `6237a93e446b`. Both disposable restores matched the corresponding live database in all 31 tables. Integrity and foreign keys passed. No schema change. See the [pilot report](PHASE_3_1E.md).
