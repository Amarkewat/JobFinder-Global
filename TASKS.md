# Task register

## Delivered locally in Phase 3

- [x] Verify baseline, protect the database, test schema changes, compare original rows, apply upgrade and check drift.
- [x] Investigate DNS64, revalidate candidate health, record public feed and ATS probes.
- [x] Import CC0 company records at 100, 500, 1,000, 5,000 and 10,000 milestones. Check candidate domains, discover careers and retain evidence.
- [x] Review all pending jobs. Add publishing safeguards, expiry monitoring, queue rollback, history, scheduling and founder metrics.
- [x] Add incremental FTS5, cursor pagination and filters. Exercise isolated search benchmarks and browser workflow.

## Evidence needed before expanding operations

1. Review the Perceptyne identity candidate and each aggregator application URL against independent employer evidence. Keep inconclusive jobs pending. Confirm licensing beyond robots directives before further reuse.
2. Investigate the four remaining health failures using domain-owner evidence. Keep link-only sources restricted. Validate additional ATS integrations only with a permitted board and endpoint.
3. Compare later GLEIF snapshots by LEI and confirm ambiguous names and missing states before changing records. Documented import instructions are in docs/DATABASE.md.
4. Obtain explicit approval before enabling any scheduler or automatic publication. Confirm grants, freshness, source scope, shutdown and rollback in a disposable copy first.

Phase 3.1 and later phases are unapproved. No cloud, accounts, payments, marketing or live scheduled collection.

## Editor handover & Phase 3.1 initial audit

- [x] Inspect current implementation, runtime, source metadata, Git history and Antigravity App conventions.
- [x] Finish permanent documentation, workflow skills, local scripts, safe export and Phase 3 checkpoint (`d6a381a`).
- [x] Create private GitHub repository (`https://github.com/Amarkewat/JobFinder-Global`), execute first push, and verify local/remote synchronization (`main...origin/main`, `0` ahead / `0` behind) plus Antigravity read-only handover.
- [x] Investigate port `8765` runtime listener (`KEWAT AI VIDEO ANALYZER PRO`, PID `27969`) and confirm no conflict with JobFinder `127.0.0.1:8000` / `localhost:3000`.
- [x] Execute local read-only Phase 3.1 data-rights & eligibility audit across all 64 canonical vacancies, Himalayas (`#37`), We Work Remotely (`#32`), and all 58 sources ([docs/PHASE_3_1_AUDIT.md](docs/PHASE_3_1_AUDIT.md)).
- [x] Prepare 17-part Phase 3.1 implementation plan prioritizing India & the 10,053 companies ([docs/PHASE_3_1_PLAN.md](docs/PHASE_3_1_PLAN.md)).

## Approval queue

<!-- ai:pending -->
Remaining work includes Phase 3.1D authorized employer website dataset ingestion, expanded ATS board collection and onboarding, controlled scheduling, search and content enhancements, authentication, cloud sync, billing, AI tools and notifications.

<!-- ai:next -->
Wait for explicit founder approval before Phase 3.1D larger discovery batches, approved RoC website imports, live ATS vacancy collection, scheduling or automatic publication. Pilot findings and unsafe records remain quarantined.

- [x] **3.1B data remediation, schema & extraction engine upgrades (completed cleanly on live DB after isolated verification)** — Verified online backup (`data/backups/jobfinder-20261219T162139328562Z.sqlite3`), migrated live SQLite to `f3b19c4d2e10`, quarantined `#1, #3, #4` (removing `#3, #4` from public listings and FTS), rejected `#60–64` HTML nav-page false positives, quarantined `#53`, demoted unsupported `actively_hiring` on `#2, #3`, revoked/paused `#32, #37` (`robots_only`) and disabled/restricted `#56`, fixed bounded required/preferred qualification extraction and country/remote classification without implicit `IN` defaults (`#5->BR`, `#8->FR`, `#16->US`, 46 remote -> `ZZ`), hardened HTML false-job rejection + diagnostics, fixed `review.py` RSS & manual gate enforcement, and added admin quality filters + reversible quarantine/revoke/restore UI controls with audit history (`review_events`).
- [x] **3.1C intelligent company discovery, priority & verification engine + controlled pilot (completed cleanly locally)** — Migrated live SQLite to `a4c8d1e2b709` (`CompanyWebsiteCandidate`, `DiscoveryBatch`, `DiscoveryBatchItem`, company priority/identity/cooldown/duplicate fields, `CareerSite` relationship/evidence/board-ID fields, `Permission` terms/attribution fields); offline-enriched all `10,053` records (`2,195` missing Indian states filled across `33` states/UTs leaving `445` ambiguous/unmapped; `3,147` industry classifications); scored all `10,053` companies (`P0–P4`); upgraded multi-signal website verifier, 19-platform ATS identifier, segment-bounded career filter, fail-closed terms/privacy discovery, and admin/public UI; executed controlled Batch #1 (`25` companies, `37/100` external HTTP requests -> `2` verified `#131` & `#1640`, `1` `inactive` `#6087` Perceptyne, `22` skipped unknown because Wikidata disallows `/w/api.php` in `robots.txt`).
- [ ] **3.1D approved employer website dataset onboarding & authorized ATS collection (awaiting explicit founder approval)** — Import approved public registry website mappings (e.g. operator-provided MCA RoC / startup directory CSV/XLSX), run larger controlled discovery/ATS verification batches toward [docs/PHASE_3_1_PLAN.md](docs/PHASE_3_1_PLAN.md) aspirational milestones (`500` official sites, `200` career pages, `20` authorized endpoints, `5,000` canonical vacancies, `1,000` publishable vacancies), and verify live ATS adapters against permitted boards on `4` HTTP / `1` browser worker limits.
- [ ] Obtain separate explicit approval before external HTTP requests, live DB writes, scheduled automation runs, automatic publication (`auto_publish`), or any Git commit / GitHub push.
- [ ] Keep Phases 4–13 in [the roadmap](PROJECT_ROADMAP.md). The pending feature list and unallocated employer services are in [the inventory](docs/FEATURE_INVENTORY.md). These entries are proposals only.
