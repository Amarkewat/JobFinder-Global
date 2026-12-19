# Local snapshot · 19 December 2026

Phase 3 is implemented locally. [Tests](docs/TEST_REPORT.md) and [source observations](docs/SOURCE_HEALTH.md) describe what was verified. There is no deployment. Automation and automatic publishing are disabled. No saved schedules were enabled or created on the live database.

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

## Memory maintenance

Verified the working tree, local services, current schema and all source metadata. The documentation and handover helpers are complete. The product remains at Phase 3. Phase 3.1 is proposed and awaits separate approval.

<!-- ai:phase -->
Phase 3 is implemented locally with a local Git checkpoint for the application and handover system. Phase 3.1 awaits founder approval. Scheduling and automatic publication are off.

<!-- ai:implemented -->
The local product supports company imports, employer and career review, bounded scans, feed and ATS adapters, duplicate checks, FTS5 search, saved jobs, manual publication, expiry monitoring, history, emergency stop and a founder dashboard.

### Evidence and exceptions

- The GLEIF importer, scanner, review, index triggers, publication checks, admin panels and tests are part of the local source checkpoint. The Phase 1 parent remains intact. No remote was configured at checkpoint time.
- SQLite is at the Alembic head above. There are 55 permission rows. Two prior pilots have collection flags and robots-only evidence. No commercial reuse flag is set. The two existing published roles remain subject to independent employer and rights review. Manual publishing is enabled. There are zero saved scheduled tasks. No grant, source, listing or setting was changed for memory setup.
- The 55 candidates plus two disabled employer sources and an unchecked manual record account for 58 sources. The full [registry](docs/SOURCE_REGISTRY.md) has 38 reachable, 15 restricted, four failed and one unchecked. The seven working samples are earlier Phase 3 evidence. They were not probed again for this handover.
- Local code contains a test workflow, no cloud deploy job, no user identity system, no live payment flow and no billing integration. External provider configuration and billing are unknown. See [deployment](docs/DEPLOYMENT.md).
- [Inventory](docs/FEATURE_INVENTORY.md) covers 144 requirements. There are 49 implemented, 23 partial, 68 planned and four blocked. Product coverage and permission to activate features are separate.

### Local acceptance

The [memory verification](docs/TEST_REPORT.md) covers 62 passing Python cases including six memory regressions, lint, types, production build, migration drift, database checks, the isolated browser workflow, 39 successful loopback requests and 30 live routes at each of two widths with no console warnings or errors.

### Local Git checkpoint · 19 December 2026

**Complete Phase 3 and permanent multi-AI project memory system** is the direct successor of `cc60fea3a4fe` on `main`. The [reviewed list](docs/CHECKPOINT_FILES.txt) covers 35 modified files and 76 additions. Use the [handover commands](HANDOVER.md) to resolve its full Git ID and check for subsequent edits. No push or remote setup was performed. Phase 3.1 remains unapproved.

The separate 15:50:56 UTC backup passed SQLite integrity and foreign key checks. All 25 table counts, the logical data and schema matched the source at capture. The backup has owner-only access and is excluded from Git. The checkpoint preserves code and documentation. Recover local records from a verified backup.

The [checkpoint run](docs/TEST_REPORT.md) passed 62 tests, lint, types, production build, schema drift, isolated desktop and mobile browser checks and 39 live HTTP checks. Review the Phase 1 author metadata and machine-specific path before sharing history.

### Observed workstation

MacBook Air M2, 8 GiB, macOS 27.0 ARM64, Git 2.54.0. Python 3.12.16 in `.venv`, FastAPI 0.168.3, SQLAlchemy 2.1.10, Alembic 1.20.1 and SQLite 3.54.1 with FTS5. Node 22.23.5, Next.js 16.5.3, React 19.3.1, TypeScript 5.9.3 and Tailwind 4.3.5. The installed Antigravity App is 2.42.0. Use the [handover guide](docs/AI_HANDOVER_GUIDE.md) when changing tools.
