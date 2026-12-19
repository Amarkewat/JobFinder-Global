# Phase 3 work log

- Verified Phase 2 working tree and SQLite revision 0b236a32d828 on 19 Dec 2026. Existing uncommitted changes preserved. Backup integrity OK. Baseline 25 tests, lint, types, webpack production build, Chrome desktop/mobile and live HTTP checks passed.
- Confirmed 56 sources, 51 companies, no career sites, 120 previews (60 distinct canonical URLs), 58 jobs (55 pending, 1 verified, 2 published). Both pilot feeds point to aggregator application hosts. No automation or scheduled tasks active.
- Investigated 24 failures. 22 hosts returned matching public A plus well-known DNS64 addresses, one failed name resolution, one failed a follow-up check. Keep only validated native addresses. Health revalidation must preserve grants.
- Rechecked 55 candidates without collection or grant changes. See docs/SOURCE_HEALTH.md. Live five-item probes succeeded on Himalayas, We Work Remotely, Drivetrain, Z1 Tech and Zoox (three Lever boards). Spotify returned no usable items. Probes retained no listings or descriptions.
- Added resumable GLEIF directory staging and a reversible migration for review events, expiry, publication rules, additional schedules and FTS5. Testing a copy before any live upgrade.
- Verified trial upgrade → downgrade → upgrade against an isolated backup copy. Every original row compared equal, integrity and foreign key checks passed, no schema drift. New search includes prefix FTS and cursor mode. Benchmarked 10k, 50k and 100k synthetic pending jobs only in a disposable DB.
- Added rules, restricted link checks, expiry classification, audit history and an opt-in automatic publication gate. Integration tests and live pending assessment still to run.
- Added domain evidence checks, career page checks, identity review and history APIs, control data, manual rollback/unpublish and job-level assessment. Import staging uses active Indian private limited companies and excludes contacts and street addresses.
- Verified fresh online backup immediately before live migration. Two additional pilot scans were present by then, with 64 total jobs and 53 employers. Migrated to c0326b7d3aa1, checked drift and restarted only the managed API. Imported 10,000 GLEIF companies with provenance across all five milestones. All 61 pending vacancies failed the official destination check. No automatic verification, publication or expiry.
- Added the founder control center, evidence controls, website review, expiry list, job filters, publication settings and scheduler types. Auto-publish and automation remain off. VuNet and Torus Digital matched domain evidence. Perceptyne requires manual identity review.
- Both verified employer sites linked to working career pages. Three irrelevant fund pages were mistakenly detected because of a generic keyword. They remain disabled with rejection history, excluded from counts. Tightened link and heading checks.
- Greenhouse also returned five usable results for DoorDash India and two for DevRev. Combined with Lever, RSS and JSON, seven endpoints worked. No probe listing was inserted. Full suite passed with 52 tests, lint, TypeScript, webpack build and Chrome desktop/mobile workflow. Live recheck pending.
- Created the shared handover, state, task register, change log, database guide and editor instructions. Local data remains excluded from version control.
- Final pass added approval scope checks, date confirmation, extra regression cases, verified endpoint targets and application candidates. Reassessed all 61 pending jobs with the stricter rules. None had an independent rights record beyond robots evidence or an employer-confirmed destination. The manual approvals and all existing grants are unchanged.
- Final results were 56 passing Python tests, lint, TypeScript, production build, isolated browser workflow, 39 successful live HTTP checks and a 30-route Chrome sweep on desktop and mobile. The baseline HTTP count was 38 including API checks. Final live SQLite integrity, foreign keys and schema drift checks passed. Phase 4 and automation remain unapproved.

## Shared memory setup · 19 December 2026

- Inspected the six startup documents, source tree, full worktree status and migration head. The starting tree had 31 modified tracked files and 51 untracked files. No staged changes or remote. Verified local schema, counts, integrity, permission flags and Antigravity App 2.42.0 discovery conventions. No source probes, imports or job actions requested.
- Established the startup and checkpoint protocol in AGENTS.md, GEMINI.md and CLAUDE.md. Extended the ignore policy. Remaining work is documentation, safe context generation, script validation and checkpoint review. Phase 3.1 has no approval.
- Classified 144 feature requirements and matched 55 catalog URLs to 58 registry rows with 55 permission records. Added the source, plan, deployment and scheduling guides. Confirmed the installed App supports workspace rules and skill-based slash commands. Startup reused both managed processes. The isolated no-service stop test and 39 local HTTP checks passed.

- Completed the memory helpers, default read-only checks and six regression tests. A first inspection query used a nonexistent source column. Repeated it against `availability_status` after inspecting the schema. All 58 stored rows matched the registry. No database changes.
- Ran `./scripts/check-project.sh --full`. Migration drift, 62 Python tests, lint, types, production build, isolated browser workflow and 39 HTTP checks passed. Additional Chrome passes on 30 live routes per width had no console warnings, errors or overflow. See [the report](docs/TEST_REPORT.md). The pre-existing application and test source digest was unchanged.
- Prepared a Git dry run for 111 paths, including pre-existing work. No stage, commit, push, new migration, automation activation or Phase 3.1 work. The first proposed step after founder approval is the local pilot evidence review in [TASKS.md](TASKS.md). No later phase is approved.

### Files created in the memory task · 25

- `CLAUDE.md` and `AI_CONTEXT.md`.
- In `docs/`, `AI_HANDOVER_GUIDE.md`, `AUTOMATION.md`, `BUSINESS_MODEL.md`, `CHECKPOINT_FILES.txt`, `DECISIONS.md`, `DEPLOYMENT.md`, `FEATURE_INVENTORY.md`, `PROJECT_HISTORY.md` and `SOURCE_REGISTRY.md`.
- `.agents/rules/jobfinder.md` and seven `.agents/skills/<name>/SKILL.md` files for `jf-context`, `jf-resume`, `jf-memory`, `jf-test`, `jf-finish`, `jf-handover` and `jf-checkpoint`.
- In `scripts/`, `project-status.sh`, `update-handover.sh`, `export-ai-context.sh`, `check-project.sh` and `project_memory.py`. Added `tests/test_project_memory.py`.

### Existing files updated in the memory task · 24

- `.gitignore`, `AGENTS.md`, `GEMINI.md`, `README.md`, `PROJECT_MASTER.md`, `PROJECT_STATUS.md`, `PROJECT_ROADMAP.md`, `HANDOVER.md`, `TASKS.md`, `PROGRESS.md`, `CHANGELOG.md` and `KNOWN_ISSUES.md`.
- In `docs/`, `API.md`, `ARCHITECTURE.md`, `DATABASE.md`, `DEVELOPMENT.md`, `PROGRESS.md`, `SECURITY.md`, `SOURCE_HEALTH.md` and `TEST_REPORT.md`.
- `admin-dashboard/README.md`, `automation/README.md`, `config/README.md` and `local-engine/README.md`.

This distinction is relative to the starting workspace. Git reports additional untracked files from earlier work. The [full review list](docs/CHECKPOINT_FILES.txt) includes those dependencies.

## Local checkpoint · 19 December 2026

- Matched all 35 tracked modifications and 76 additions to the exact 111 paths in docs/CHECKPOINT_FILES.txt. Checked the current source tree and Phase 1 file versions for sensitive material. Reviewed test fixtures, timestamps, dependency integrity fields and public source references. The pre-existing private author email and local startup path remain a sharing consideration.
- Created a new owner-only backup at 15:50:56 UTC using the online SQLite backup command. Integrity, foreign keys, schema revision, all 25 table counts and the complete logical dump matched. The file remains outside Git. Schema drift check passed.
- Updated HANDOVER.md, PROJECT_STATUS.md, TASKS.md, KNOWN_ISSUES.md, CHANGELOG.md, PROGRESS.md, README.md, docs/AI_HANDOVER_GUIDE.md and docs/DEVELOPMENT.md. Refreshed the generated snapshot and AI_CONTEXT.md. These edits describe the approved local checkpoint, with Phase 3.1 still pending. No business source changes or new migrations for this operation.
- Verified the proposed project in a disposable directory with the installed dependencies, a fresh migrated SQLite database and separate build outputs. All 62 tests, ESLint, TypeScript, production build, schema drift and isolated desktop and mobile browser workflows passed. A separate live loopback check returned 200 for all 39 requests. See docs/TEST_REPORT.md for audit scope.
