# Local snapshot · 19 December 2026

Phase 3.1C intelligent company discovery, priority engine, multi-signal official website & career/ATS verification, source permission evidence engine, controlled resumable pilot batch, and schema migration `a4c8d1e2b709` are complete locally on top of synchronized Phase 3.1B checkpoint. All 64 jobs remain non-public (`0` published), `automation_enabled` and `auto_publish` remain `0` (disabled), all `58` sources remain `enabled=0`, and port `8765` (`KEWAT AI VIDEO ANALYZER PRO`) was left untouched. Wait for explicit founder approval before Phase 3.1D larger batches, live ATS vacancy collection, scheduled automation, or automatic publishing.

| Measure | Observed value |
|---|---:|
| Imported GLEIF companies, distinct LEIs (`IN` total `10,000`) | 10,000 |
| Total companies (`discovered` / `verified` / `quarantined` / `actively_hiring`) | 10,053 (10,050 / 2 / 1 / 0) |
| Priority distribution (`P0` / `P1` / `P2` / `P3` / `P4`) | 0 / 2 / 7,061 / 2,937 / 53 |
| Missing Indian states (reduced offline from `2,640` / `2,195` filled) | 445 |
| Verified employer domains (`#131` Torus Digital, `#1640` VuNet Systems) | 2 |
| Inactive / placeholder domains detected (`#6087` Perceptyne) | 1 |
| Website candidates tracked (`CompanyWebsiteCandidate`) | 3 |
| Confirmed verified career pages / rejected (`enabled=0`) | 2 / 4 |
| Registry rows (`validated` / `restricted` / `candidate` / `enabled`) | 58 (24 / 15 / 19 / 0) |
| Permission rows (`terms_documented` / `robots_only` revoked / `unverified`) | 57 (2 / 2 / 53) |
| Canonical vacancies (`pending` / `quarantined` / `rejected` / `published` / `verified`) | 64 (56 / 3 / 5 / 0 / 0) |
| Job FTS5 rows (`job_fts` == `jobs`) | 64 |
| Pilot Batch #1 (`completed`, requests `37` / `100`, processed `25`, verified `2`, inactive/rejected `1`, skipped `22`, failed `0`) | 25 |
| Automation enabled / Auto-publish / Emergency stop (`4` HTTP / `1` browser caps) | Disabled / Disabled / Off |

Current SQLite revision is `a4c8d1e2b709` (upgraded from `f3b19c4d2e10` after pre-3.1C backup `data/backups/jobfinder-20261219T164548103013Z.sqlite3`; post-pilot backup `data/backups/jobfinder-20261219T170542063041Z.sqlite3`, SHA-256 `2035d164050dcc348965be158d86f9ec51b6289768f984ffdf8dff9cc837e029`, disposable restore verified). Read `GET /api/v1/admin/discovery/overview`, `GET /api/v1/admin/discovery/batches/1`, `GET /api/v1/admin/control`, and `GET /api/v1/admin/stats` for live state.

## Phase 3.1C discovery, priority, verification and pilot summary

- **Offline enrichment (`enrichment.py`, `india_geo.py`)**: Enriched all `10,053` records offline (`2,195` missing Indian states filled via curated city/district & 2/3-digit PIN prefix maps across `33` states/UTs leaving `445` ambiguous/unmapped without guessing; `3,147` total industry-categorized companies; `10,000` LEI registration IDs & `10,053` clean `display_name`s).
- **Priority scoring engine (`priority.py`)**: Configurable `0–100` (`P0–P4`) scoring persisted on `companies` (`priority_weights_json` on `settings`); top verified leaders `#131` Torus Digital and `#1640` VuNet Systems score `86.5 (P1)`.
- **Verification, career, ATS & permission engines (`website_finder.py`, `career_finder.py`, `registry.py`, `permissions_finder.py`)**: Added multi-signal corporate verification, candidate history table, 24h cooldowns, 19-platform ATS detection catalog, verified-website prerequisite & segment-bounded career filter (rejecting `#6` `/stocks/career-point-edutech-ltd-share-price`), and fail-closed terms/privacy/attribution discovery (never treating `robots.txt` or HTTP 200 as reuse/commercial authorization).
- **Controlled 25-company / 100-request pilot (`batch.py`)**: Processed 25 companies (`#131`, `#1640`, `#6087` + top 22 metro companies) in `37/100` external HTTP requests (`0` budget exceeded, `0` crashes): verified `#131` `www.torusdigital.com` (`/careers`, `https://www.torusdigital.com/terms-and-conditions` — `"No reproduction"` prohibition recorded) and `#1640` `vunetsystems.com` (`/company/careers`, `https://vunetsystems.com/terms-of-service` — `"All Rights Reserved"` recorded), flagged `#6087` Perceptyne as `inactive` placeholder, and skipped `#146..#533` cleanly when `wikidata.org/robots.txt` disallowed `/w/api.php` (`22` unknown/no-candidate rows).

<!-- ai:phase -->
Phase 3.1C company priority, offline enrichment, multi signal website and career verification, 19 platform ATS detection, permission evidence discovery and controlled 25 company pilot with migration a4c8d1e2b709 are complete locally. Phase 3.1D awaits approval.

<!-- ai:implemented -->
The local system supports India first priority scoring, offline geo and industry enrichment, multi signal website and career verification, 19 platform ATS detection, terms and robots permission discovery, resumable discovery batches, duplicate merge, scanner, extraction normalization, fail closed review and FTS5 search.

### Evidence and exceptions

- The GLEIF importer, scanner, review, index triggers, publication checks, admin panels and tests are committed in `d6a381a` (`main...origin/main` on `https://github.com/Amarkewat/JobFinder-Global`).
- SQLite is at Alembic head `c0326b7d3aa1`. There are 55 permission rows. Two pilot feeds (`#32` We Work Remotely, `#37` Himalayas) have collection/storage/reuse/republication flags backed only by `/robots.txt` references (`commercial_reuse_allowed=0`). Read-only audit classified **0** of 64 jobs currently eligible (`#1` verified and `#3, #4` published recommended for quarantine; `#60–64` HTML nav pages recommended for rejection; `#2, #5–9, #10–59` requiring additional evidence/manual review). Also surfaced regex qualification false positives (`be, iti`), `Remote`/`Brazil`/`France` -> `IN` country misclassification, duplicate manual Wellfound `#56`, and `2,688` missing Indian `state` fields. No grant, source, listing or setting was changed during this audit.
- Port `8765` runs `KEWAT AI VIDEO ANALYZER PRO` (PID `27969`, Python 3.13, ~9.9 MB RSS), unrelated to JobFinder and left running undisturbed.
- The 55 candidates plus two disabled employer sources (`#57` VuNet, `#58` Torus Digital) and an unchecked manual record (`#56` wellfound) account for 58 sources. The full [registry](docs/SOURCE_REGISTRY.md) has 38 reachable, 15 restricted, four failed and one unchecked. Seven working sample probes are earlier Phase 3 evidence and were not re-probed during this audit.
- Local code contains a GitHub CI test workflow (`.github/workflows/ci.yml`), no cloud deploy job, no user identity system, no live payment flow and no billing integration. External account/billing configuration is not modified. See [deployment](docs/DEPLOYMENT.md).
- [Inventory](docs/FEATURE_INVENTORY.md) covers 144 requirements. There are 50 implemented, 23 partial, 67 planned and four blocked. Product coverage and permission to activate features are separate.

### Local acceptance

The [memory verification](docs/TEST_REPORT.md) covers 62 passing Python cases including six memory regressions, lint, types, production build, migration drift, database checks, the isolated browser workflow, 39 successful loopback requests and 30 live routes at each of two widths with no console warnings or errors.

### Synchronized Git checkpoint · 19 December 2026

**Complete Phase 3 and permanent multi-AI project memory system** (`d6a381a76fa79adc8f35065e14dbed8e7f809947`) is pushed and synchronized on private remote `https://github.com/Amarkewat/JobFinder-Global.git` (`main...origin/main`, `0` ahead / `0` behind) directly after Phase 1 commit `cc60fea3a4fe`. Use `git status -sb -uall` and `git log -5 --oneline` dynamically rather than relying on static counts. Post-handover updates refresh project memory and add the read-only [audit](docs/PHASE_3_1_AUDIT.md) and [Phase 3.1 implementation plan](docs/PHASE_3_1_PLAN.md) without committing, pushing, or altering live SQLite data. Phase 3.1 implementation remains unapproved.

The separate 15:50:56 UTC backup passed SQLite integrity and foreign key checks. All 25 table counts, the logical data and schema matched the source at capture. The backup has owner-only access and is excluded from Git. The checkpoint preserves code and documentation. Recover local records from a verified backup.

The [checkpoint run](docs/TEST_REPORT.md) passed 62 tests, lint, types, production build, schema drift, isolated desktop and mobile browser checks and 39 live HTTP checks. Review the Phase 1 author metadata and machine-specific path before sharing history.

### Observed workstation

MacBook Air M2, 8 GiB, macOS 27.0 ARM64, Git 2.54.0. Python 3.12.16 in `.venv`, FastAPI 0.168.3, SQLAlchemy 2.1.10, Alembic 1.20.1 and SQLite 3.54.1 with FTS5. Node 22.23.5, Next.js 16.5.3, React 19.3.1, TypeScript 5.9.3 and Tailwind 4.3.5. The installed Antigravity App is 2.42.0. Use the [handover guide](docs/AI_HANDOVER_GUIDE.md) when changing tools.
