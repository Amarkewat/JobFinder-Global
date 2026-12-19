# Local snapshot · 19 December 2026

Phase 3.1B data remediation, extraction quality upgrades, verification gate enforcement, and schema migration `f3b19c4d2e10` are complete locally on top of synchronized Phase 3.1A checkpoint `017de55b58f34be4de5ddc0b71d4c95f975d4be6` (`https://github.com/Amarkewat/JobFinder-Global.git`). Public visibility of ineligible pilot jobs has been removed (`0` published), automation and automatic publishing remain disabled (`0`), zero external job collection ran, and port `8765` (`KEWAT AI VIDEO ANALYZER PRO`) was left untouched. Wait for separate founder authorization before Phase 3.1C external website discovery, ATS probes, or bulk collection.

| Measure | Observed value |
|---|---:|
| Imported GLEIF companies, distinct LEIs | 10,000 |
| Total companies (`discovered` / `verified` / `quarantined` / `actively_hiring`) | 10,053 (10,050 / 2 / 1 / 0) |
| Verified employer domains | 2 |
| Website candidates awaiting review | 1 |
| Confirmed employer career pages | 2 |
| Registry rows (`validated` / `restricted` / `candidate` / `enabled`) | 58 (24 / 15 / 19 / 0) |
| Permission rows (`robots_only` revoked / `unverified`) | 55 (2 / 53) |
| Canonical vacancies (`pending` / `quarantined` / `rejected` / `published` / `verified`) | 64 (56 / 3 / 5 / 0 / 0) |
| Job FTS5 rows (`job_fts` == `jobs`) | 64 |
| Extracted scan previews | 176 |
| Automation enabled / Auto-publish / Emergency stop | Disabled / Disabled / Off |

Current SQLite revision is `f3b19c4d2e10` (upgraded from `c0326b7d3aa1` after owner-only backup `data/backups/jobfinder-20261219T162139328562Z.sqlite3`, SHA-256 `77bbe39e4706dff96231de35f8516e142fe40a0b7b492f0869ae31b7a2fb9dc4`). Read `GET /api/v1/admin/stats`, `GET /api/v1/admin/control`, and `GET /api/v1/admin/jobs` for live database state and automated blocker diagnostics.

## Phase 3.1B data remediation and engine upgrades

Executed the reviewed backup-protected remediation cleanly against `data/jobfinder.sqlite3` after passing all isolated migration, remediation, backup-restore, pytest, frontend, and Playwright checks:
- Quarantined jobs `#1`, `#3`, `#4` (removing `#3` and `#4` from public listings and FTS results; public endpoints return `0` live jobs and HTTP `404` on `/jobs/1`, `/jobs/3`, `/jobs/4`, `/jobs/60..64`, `/companies/53`).
- Rejected non-vacancy HTML navigation links `#60–#64` (`AI_TOOL_PAGE`, `CATEGORY_OR_DIRECTORY_PAGE`) and quarantined synthetic company `#53`; demoted unsupported `actively_hiring` statuses on `#2` and `#3` cleanly to `discovered`.
- Paused/revoked sources `#32` (We Work Remotely), `#37` (Himalayas), and disabled/restricted duplicate `#56` (`www.wellfound.com`), reclassifying `/robots.txt` grants as `robots_only` with `revoked_at` and clearing affirmative collection/storage/reuse/republication flags while retaining historical evidence.
- Re-normalized existing feed vacancies (`59` updated) and `48` unverified `job_extraction` company country defaults (`IN` -> `ZZ` unknown region), removing `be`/`iti`/`me` qualification false positives, separating required vs preferred qualifications, classifying remote/Brazil (`#5 -> BR`)/France (`#8 -> FR`)/Canada/US locations without implicit India defaults, updating `review.py` RSS & manual gates, and adding admin quality filters & reversible governance actions.

<!-- ai:phase -->
Phase 3.1B remediation, schema migration f3b19c4d2e10, extraction upgrades and governance gates are complete locally cleanly. Phase 3.1C external discovery and automation await approval.

<!-- ai:implemented -->
The local system supports company discovery and imports, employer and career review, safe scanner with HTML false job filtering, bounded qualifications, country classification, fail closed rights, quarantine and reject controls, FTS5 search, audit trails, emergency stop and quality filters.

### Evidence and exceptions

- The GLEIF importer, scanner, review, index triggers, publication checks, admin panels and tests are committed in `d6a381a` (`main...origin/main` on `https://github.com/Amarkewat/JobFinder-Global`).
- SQLite is at Alembic head `c0326b7d3aa1`. There are 55 permission rows. Two pilot feeds (`#32` We Work Remotely, `#37` Himalayas) have collection/storage/reuse/republication flags backed only by `/robots.txt` references (`commercial_reuse_allowed=0`). Read-only audit classified **0** of 64 jobs currently eligible (`#1` verified and `#3, #4` published recommended for quarantine; `#60–64` HTML nav pages recommended for rejection; `#2, #5–9, #10–59` requiring additional evidence/manual review). Also surfaced regex qualification false positives (`be, iti`), `Remote`/`Brazil`/`France` -> `IN` country misclassification, duplicate manual Wellfound `#56`, and `2,688` missing Indian `state` fields. No grant, source, listing or setting was changed during this audit.
- Port `8765` runs `KEWAT AI VIDEO ANALYZER PRO` (PID `27969`, Python 3.13, ~9.9 MB RSS), unrelated to JobFinder and left running undisturbed.
- The 55 candidates plus two disabled employer sources (`#57` VuNet, `#58` Torus Digital) and an unchecked manual record (`#56` wellfound) account for 58 sources. The full [registry](docs/SOURCE_REGISTRY.md) has 38 reachable, 15 restricted, four failed and one unchecked. Seven working sample probes are earlier Phase 3 evidence and were not re-probed during this audit.
- Local code contains a GitHub CI test workflow (`.github/workflows/ci.yml`), no cloud deploy job, no user identity system, no live payment flow and no billing integration. External account/billing configuration is not modified. See [deployment](docs/DEPLOYMENT.md).
- [Inventory](docs/FEATURE_INVENTORY.md) covers 144 requirements. There are 49 implemented, 23 partial, 68 planned and four blocked. Product coverage and permission to activate features are separate.

### Local acceptance

The [memory verification](docs/TEST_REPORT.md) covers 62 passing Python cases including six memory regressions, lint, types, production build, migration drift, database checks, the isolated browser workflow, 39 successful loopback requests and 30 live routes at each of two widths with no console warnings or errors.

### Synchronized Git checkpoint · 19 December 2026

**Complete Phase 3 and permanent multi-AI project memory system** (`d6a381a76fa79adc8f35065e14dbed8e7f809947`) is pushed and synchronized on private remote `https://github.com/Amarkewat/JobFinder-Global.git` (`main...origin/main`, `0` ahead / `0` behind) directly after Phase 1 commit `cc60fea3a4fe`. Use `git status -sb -uall` and `git log -5 --oneline` dynamically rather than relying on static counts. Post-handover updates refresh project memory and add the read-only [audit](docs/PHASE_3_1_AUDIT.md) and [Phase 3.1 implementation plan](docs/PHASE_3_1_PLAN.md) without committing, pushing, or altering live SQLite data. Phase 3.1 implementation remains unapproved.

The separate 15:50:56 UTC backup passed SQLite integrity and foreign key checks. All 25 table counts, the logical data and schema matched the source at capture. The backup has owner-only access and is excluded from Git. The checkpoint preserves code and documentation. Recover local records from a verified backup.

The [checkpoint run](docs/TEST_REPORT.md) passed 62 tests, lint, types, production build, schema drift, isolated desktop and mobile browser checks and 39 live HTTP checks. Review the Phase 1 author metadata and machine-specific path before sharing history.

### Observed workstation

MacBook Air M2, 8 GiB, macOS 27.0 ARM64, Git 2.54.0. Python 3.12.16 in `.venv`, FastAPI 0.168.3, SQLAlchemy 2.1.10, Alembic 1.20.1 and SQLite 3.54.1 with FTS5. Node 22.23.5, Next.js 16.5.3, React 19.3.1, TypeScript 5.9.3 and Tailwind 4.3.5. The installed Antigravity App is 2.42.0. Use the [handover guide](docs/AI_HANDOVER_GUIDE.md) when changing tools.
