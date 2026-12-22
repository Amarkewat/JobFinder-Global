# Change log

## All India recruitment expansion · 22 December 2026

Extended the Indian recruitment registry, source-specific manual review and conditional RSS adapters. Added strict robots redirect edges, multilingual PDF and OCR field evidence, state and district counts, source and worker diagnostics, local domain impact estimates and government alert preferences. No migration. No change to existing domain exclusions.

## Government recruitment · 22 December 2026

Added the private recruitment registry, local inbox, PDF preview, optional OCR, operator review, history, corrections, vacancy breakdowns, age filtering and calendar export. Restricted government attribution to employer evidence. Kept private notice issuers out of public company search. Migration `09fb14061272` preserves FTS triggers and supports a shared government application destination.

## Phase 3.1H · Latest verified local state

Recorded the local-only roadmap release and the remaining activation limits. The 31-window queue remains running. There are no automatic public releases.

## Phase 3.1H · Recovery and employer verification

Added verified representation, protected hiring drafts, operator linkage to active manual jobs, consented local applications, expiry-filtered walk-ins and stage counts. Preserved provider rights and private-only scopes.

## Phase 3.1H · Local roadmap continuation

Added reversible account and article schema, server quotas, private resume export, matching, support, simulation, local release gates and safe DNS timeout recovery.

## Phase 3.1H · Verification and handoff

Improved classification, private company isolation, operator review and rolling feed behavior. Updated all original 144 inventory rows in place where affected.

## Phase 3.1H · Expanded private discovery

Added bounded pagination, explicit Jobicy closure handling, registry diagnostics, employer sector safeguards, wider role filters, structured ATS boards and dynamic home totals.

## Phase 3.1H · Approved baseline

Reviewed manifest and credential exclusions. Synchronized private main. No schema changes.

## Phase 3.1G · Verified local release · 21 December 2026

Private scanning now runs with the managed API. It covers the original four provider feeds and three licensed regional searches. Added visible source links, local calendar posting and discovery filters, regional eligibility matches and exact degree labels. The current dashboard separates commercial tasks and private controls. Migration `f31a70c4d982` preserves the original index and adds an opt-in durable queue. The prior private checkpoint is `d5512da`.

## Phase 3.1G · Worker verification · 21 December 2026

Added an opt-in local feed scheduler to the backend lifecycle, a separate control panel and automatic refresh of the latest openings. Quality review corrected 48 missing country codes, nine qualification fields and one experience overlap.

## Phase 3.1G · Checkpoint and review

Pinned the approved Phase 3.1F checkpoint on private main. No runtime or schema changes yet.

## Phase 3.1F · Real Job Data Activation and Local Search · 20 December 2026

Decoupled `Permission.local_display_allowed` and `Job.visibility_scope` (`'private_local' | 'public_export'`) via reversible migration `e7b2c9a4d510`; activated 4 documented developer GET APIs (`#100` Remotive, `#101` Remote OK, `#102` Himalayas, `#103` Arbeitnow) strictly for localhost search while leaving `#104` USAJOBS (`USAJOBSAdapter` added) and legacy/employer sources disabled; added manual factual entry, offline URL-reference import, and streaming CSV/XLSX/JSON job imports (`/admin/job-imports`) with automatic `.gov` sector classification; added Scan Now progress UI (`/admin/sources`), 16-board external search links (`/external-search`), `/internships`, and `/experienced-jobs`; fixed detached SQLAlchemy session loading in `scanner/service.py`; and ran a bounded 4-API pilot (`59 / 200` HTTP requests total -> **354 verified locally searchable vacancies**, **`0` public exports**, `92` passing pytest cases, desktop/mobile Playwright smoke passed). See [Phase 3.1F report](docs/PHASE_3_1F.md).

## Phase 3.1E · 20 December 2026

Preserved original website seed evidence and blank legal names. Linked discovery distinguishes employer career pages, vendor markers and unverified board links. Rechecked permission, ownership, recency, provenance and application evidence at manual review and public read boundaries. The existing Acquisition Center now shows measured pilot results and all 32 draft requests. Removed the assumed upload license and corrected seed-tab overflow. See [pilot evidence](docs/PHASE_3_1E.md). No new migration.

## Earlier records (historical)

## Phase 3 · 19 December 2026

Added DNS64 validation and bounded source health reporting, a resumable GLEIF importer, identity review, career page checks, job assessment and expiration, audit history, optional automatic publishing, FTS5 and cursor search, founder metrics, additional local task types, focused tests and a shared handover. Migration c0326b7d3aa1 builds on Phase 2. Scheduling and automatic publishing remain off.

## Phase 2

Added the candidate registry, company import and discovery, scanner, ATS and feed adapters, duplicate handling and disabled local scheduler. Migration 0b236a32d828.

## Phase 1

Established the local directory, FastAPI, SQLite, browser UI and manual review. Corrected the homepage, health aliases and server-only theme initialization. Migration 0d6f3485b22e.

## Shared editor memory · 19 December 2026

Introduced a repository-owned continuation protocol for Codex, Antigravity, Gemini, Claude Code and VS Code. Expanded ignore coverage for private material. This documentation release leaves the product at Phase 3. No business code, migrations, grants or service settings changed.

Completed the 144-item inventory, 58-source review, seven Antigravity skills, four local helper commands and six regression tests. Added a file-by-file review manifest and a portable summary. All local checks passed. The Git preparation was a dry run. See [the work log](PROGRESS.md) for the exact file groups.

## Phase 3.1D — Company Website Acquisition, Dataset Intelligence & ATS Onboarding · 20 December 2026

Recovered the Antigravity-interrupted Phase 3.1D working tree via local encrypted snapshots (`data/recovery/` + `data/backups/recovery-31d.s2ohmY/`), verified pre-3.1D SQLite backup (`jobfinder-20261220T150455797697Z.sqlite3`), resolved all 6 isolated pytest failures plus `EnsureDatasetsSeeded` SQLite concurrency race and added XLSX/JSON/SSRF/budget-cap regression coverage (`tests/test_phase31d.py`), reconstructed the 15-source bounded dataset research audit (`50/100` external HTTP requests used, `0` new external requests run), applied reversible Alembic migration `c2e4f8a1d309` (`dataset_sources`, `company_seed_matches`, `employer_permission_requests`, and `company_import_jobs` website-seed columns), seeded `15` researched datasets, exposed the `19`-platform ATS integration matrix (`12` fixture-tested adapters, `7` detection/HTML-fallback), shipped Admin Data Acquisition Center (`/admin/acquisition`), verified post-3.1D backup (`jobfinder-20261220T150818469277Z.sqlite3`), and kept `automation_enabled=0`, `auto_publish=0`, `56` sources disabled (`enabled=0`), and `0` sources authorized for collection or publication.

## Phase 3.1C — Intelligent Company Discovery, Verification Engine & Controlled Pilot · 19 December 2026

Preserved Phase 3.1B cleanly (`f4c3246`), verified pre-3.1C SQLite backup (`jobfinder-20261219T164548103013Z.sqlite3`), applied reversible Alembic migration `a4c8d1e2b709`, added persistent configurable India-first company priority scoring (`priority.py`, `P0–P4`), offline geo/industry/legal enrichment (`enrichment.py`, filling `2,195` missing Indian states without guessing ambiguous cities), multi-signal corporate identity verification & candidate tracking (`website_finder.py`, `CompanyWebsiteCandidate`), 19-platform ATS & segment-bounded career discovery (`career_finder.py`, `registry.py`), fail-closed terms/privacy/attribution evidence discovery (`permissions_finder.py`), persistent resumable controlled batches (`batch.py`, `DiscoveryBatch`, `DiscoveryBatchItem`), duplicate company review/merge, admin discovery dashboard & factual public profile updates, executed Pilot Batch #1 (`25` companies, `37/100` HTTP requests), and verified post-pilot backup `jobfinder-20261219T170542063041Z.sqlite3`. All `58` sources and `automation_enabled` / `auto_publish` remain disabled (`0`).

## Phase 3.1B — Data Remediation, Security & Extraction Engine Upgrade · 19 December 2026

Preserved Phase 3.1A on `origin/main` (`017de55`), created verified backup `jobfinder-20261219T162139328562Z.sqlite3`, applied reversible Alembic migration `f3b19c4d2e10`, and executed transaction-safe idempotent remediation ([`backend/app/remediation.py`](backend/app/remediation.py)): quarantined jobs `#1, #3, #4` (unpublishing `#3, #4` and clearing public/FTS exposure), rejected `#60–64` non-vacancy HTML pages (`AI_TOOL_PAGE`, `CATEGORY_OR_DIRECTORY_PAGE`) and quarantined synthetic company `#53`, demoted unsupported `actively_hiring` on `#2, #3`, revoked/paused `/robots.txt` grants on sources `#32, #37`, disabled/restricted duplicate `#56`, fixed bounded required/preferred qualification extraction and remote/country classification (`UNKNOWN_COUNTRY='ZZ'`, `#5->BR`, `#8->FR`, `#16->US`), hardened HTML false-job rejection diagnostics, enabled documented official RSS verification while enforcing non-bypassable manual safety gates, and added admin quality filters and reversible governance UI controls. Automation and auto-publishing remain disabled (`0`).

## Post-handover refresh and Phase 3.1 initial audit · 19 December 2026

Refreshed permanent project memory to record private GitHub repository creation (`Amarkewat/JobFinder-Global`), first push, verified `main...origin/main` synchronization at `d6a381a`, and Antigravity read-only handover. Documented port `8765` process attribution (`KEWAT AI VIDEO ANALYZER PRO`, unrelated, untouched), published the 64-vacancy and 58-source read-only audit ([docs/PHASE_3_1_AUDIT.md](docs/PHASE_3_1_AUDIT.md)), and added the 17-part India-first Phase 3.1 plan ([docs/PHASE_3_1_PLAN.md](docs/PHASE_3_1_PLAN.md)). Zero application code, schema migrations, database records, permissions, schedules, commits, or pushes changed.

## Local Git checkpoint · 19 December 2026

Preserved the Phase 1 baseline and the reviewed Phase 2, Phase 3 and editor memory files in a local checkpoint. Verified a separate private SQLite backup. Updated the handover and made the reviewed startup commands home-directory relative. No product, database schema, grant, schedule or release change. No remote or upload.

## 3.1D · Recovery on 19 December 2026

Codex recovered the interrupted Phase 3.1D foundation at 908f4ba. Live schema remains a4c8d1e2b709.
