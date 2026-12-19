# Change log

## Phase 3 · 19 December 2026

Added DNS64 validation and bounded source health reporting, a resumable GLEIF importer, identity review, career page checks, job assessment and expiration, audit history, optional automatic publishing, FTS5 and cursor search, founder metrics, additional local task types, focused tests and a shared handover. Migration c0326b7d3aa1 builds on Phase 2. Scheduling and automatic publishing remain off.

## Phase 2

Added the candidate registry, company import and discovery, scanner, ATS and feed adapters, duplicate handling and disabled local scheduler. Migration 0b236a32d828.

## Phase 1

Established the local directory, FastAPI, SQLite, browser UI and manual review. Corrected the homepage, health aliases and server-only theme initialization. Migration 0d6f3485b22e.

## Shared editor memory · 19 December 2026

Introduced a repository-owned continuation protocol for Codex, Antigravity, Gemini, Claude Code and VS Code. Expanded ignore coverage for private material. This documentation release leaves the product at Phase 3. No business code, migrations, grants or service settings changed.

Completed the 144-item inventory, 58-source review, seven Antigravity skills, four local helper commands and six regression tests. Added a file-by-file review manifest and a portable summary. All local checks passed. The Git preparation was a dry run. See [the work log](PROGRESS.md) for the exact file groups.

## Phase 3.1B — Data Remediation, Security & Extraction Engine Upgrade · 19 December 2026

Preserved Phase 3.1A on `origin/main` (`017de55`), created verified backup `jobfinder-20261219T162139328562Z.sqlite3`, applied reversible Alembic migration `f3b19c4d2e10`, and executed transaction-safe idempotent remediation ([`backend/app/remediation.py`](backend/app/remediation.py)): quarantined jobs `#1, #3, #4` (unpublishing `#3, #4` and clearing public/FTS exposure), rejected `#60–64` non-vacancy HTML pages (`AI_TOOL_PAGE`, `CATEGORY_OR_DIRECTORY_PAGE`) and quarantined synthetic company `#53`, demoted unsupported `actively_hiring` on `#2, #3`, revoked/paused `/robots.txt` grants on sources `#32, #37`, disabled/restricted duplicate `#56`, fixed bounded required/preferred qualification extraction and remote/country classification (`UNKNOWN_COUNTRY='ZZ'`, `#5->BR`, `#8->FR`, `#16->US`), hardened HTML false-job rejection diagnostics, enabled documented official RSS verification while enforcing non-bypassable manual safety gates, and added admin quality filters and reversible governance UI controls. Automation and auto-publishing remain disabled (`0`).

## Post-handover refresh and Phase 3.1 initial audit · 19 December 2026

Refreshed permanent project memory to record private GitHub repository creation (`Amarkewat/JobFinder-Global`), first push, verified `main...origin/main` synchronization at `d6a381a`, and Antigravity read-only handover. Documented port `8765` process attribution (`KEWAT AI VIDEO ANALYZER PRO`, unrelated, untouched), published the 64-vacancy and 58-source read-only audit ([docs/PHASE_3_1_AUDIT.md](docs/PHASE_3_1_AUDIT.md)), and added the 17-part India-first Phase 3.1 plan ([docs/PHASE_3_1_PLAN.md](docs/PHASE_3_1_PLAN.md)). Zero application code, schema migrations, database records, permissions, schedules, commits, or pushes changed.

## Local Git checkpoint · 19 December 2026

Preserved the Phase 1 baseline and the reviewed Phase 2, Phase 3 and editor memory files in a local checkpoint. Verified a separate private SQLite backup. Updated the handover and made the reviewed startup commands home-directory relative. No product, database schema, grant, schedule or release change. No remote or upload.
