# Local snapshot · 19 December 2026

Phase 3 is implemented locally and synchronized with the private GitHub repository `https://github.com/Amarkewat/JobFinder-Global` at checkpoint `d6a381a76fa79adc8f35065e14dbed8e7f809947` (`main...origin/main`, `0` ahead / `0` behind). Antigravity read-only handover is verified. [Tests](docs/TEST_REPORT.md), [source observations](docs/SOURCE_HEALTH.md) and the [Phase 3.1 initial read-only audit](docs/PHASE_3_1_AUDIT.md) describe what was verified. There is no public deployment. Automation and automatic publishing are disabled. Zero saved schedules exist on the live database.

| Measure | Observed value |
|---|---:|
| Imported GLEIF companies, distinct LEIs | 10,000 |
| Total companies, including 53 existing | 10,053 |
| Verified employer domains | 2 |
| Website candidates awaiting review | 1 |
| Confirmed employer career pages | 2 |
| Registry rows, including two disabled employer sources | 58 |
| Candidate health, reachable / restricted / failed | 36 / 15 / 4 |
| Successful live extraction probes / enabled working feed integrations | 7 / 2 |
| Extracted previews / distinct canonical application URLs | 176 / 67 |
| Canonical vacancies / pending | 64 / 61 |
| Verified unpublished / queued / published / expired | 1 / 0 / 2 / 0 |
| New automatic verifications or releases | 0 |

The initial check found 51 companies and 58 jobs. Two feed scans appeared before the migration, adding two companies and six jobs. They were preserved. Of 61 pending job assessments, 61 lacked independently confirmed employer/application identity and sufficient automatic rights evidence, 55 lacked a fresh posting date, 11 lacked a requisition number, five lacked a location and five lacked qualifications. Findings overlap. Published and verified counts reflect pre-existing manual decisions.

Current SQLite revision is `c0326b7d3aa1`. Read `GET /api/v1/admin/control` and `GET /api/v1/admin/stats` for refreshed counts. Historical figures are not live guarantees.

## Memory maintenance and Phase 3.1 initial audit

Verified the repository synchronization (`main...origin/main` at `d6a381a`), Antigravity read-only handover, local services (`127.0.0.1:8000`, `localhost:3000`, plus unrelated `KEWAT AI VIDEO ANALYZER PRO` on `127.0.0.1:8765`), current schema (`c0326b7d3aa1`), all 64 canonical vacancies and 58 source permission records in strict read-only SQLite mode. The product remains at Phase 3 with zero database modifications, external requests, or release changes. See the [Phase 3.1 audit](docs/PHASE_3_1_AUDIT.md) and [Phase 3.1 implementation plan](docs/PHASE_3_1_PLAN.md), which await explicit founder approval.

<!-- ai:phase -->
Phase 3 is synchronized on GitHub main at d6a381a with Antigravity read only handover verified. Phase 3.1 initial local audit and plan are complete; data edits, external scans and automation await approval.

<!-- ai:implemented -->
The local product supports company imports, employer and career review, bounded scans, feed and ATS adapters, duplicate checks, FTS5 search, saved jobs, manual publication, expiry monitoring, history, emergency stop and a founder dashboard.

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
