# Local snapshot · 21 December 2026

## All India recruitment expansion · 22 December 2026

The approved 79-file checkpoint is on private main at `a7f894b`. This expansion remains local. No migration was required after `09fb14061272`. The private worker runs with general automation and publishing off.

The latest measured snapshot has 912 searchable listings and four Indian recruitment notices. Two state notices cover Goa and two are central. There are 30 department and role entries, 28 distinct post names and 708 disclosed vacancies across three recruiting authorities. Neither central bulletin supplied a usable total in the permitted material. Maharashtra has no active local listing. See [source decisions](docs/GOVERNMENT_RECRUITMENT.md) and [block impact](docs/BLOCK_IMPACT.md).

## Government recruitment · 22 December 2026

Local head `09fb14061272`. Two reviewed Goa notices produced 28 post entries and 708 advertised vacancies across two searchable listings. A 22 December snapshot shows 700 searchable listings overall. Three pre-migration host blocks hide much of the earlier inventory. Both source and application blocks remain enforced. The [operator guide](docs/GOVERNMENT_RECRUITMENT.md) documents the local queue and the [test report](docs/TEST_REPORT.md) records verification. No Indian government network schedule is enabled. The previous private Git checkpoint remains unchanged.

## Phase 3.1H · Latest verified local state

Phase 3.1H and 3.1G are on private main. Local schema bd521ae2c483 includes the subsequent account, editorial and employer work. 68 implemented, 62 partial, 10 planned and four blocked inventory items. See [current checks](docs/TEST_REPORT.md).

## Phase 3.1H · Recovery and employer verification

At 22:14 IST, private scanning was running with 31 schedules, none suspended. 1,651 active local vacancies, 1,652 distinct API links, 292 primary India, 301 explicitly eligible India, 1,256 primary international and 103 unspecified. Current schema bd521ae2c483. Private origin matches 3c5982b.

## Phase 3.1H · Local roadmap continuation

Private GitHub main at 3c5982b. Subsequent local work adds account access, editorial review, sandbox entitlements, tracker, resume tools, in-app alerts and support. Schema a40c826bd091.

## Phase 3.1H · Verification and handoff

11:22 IST snapshot during enrollment. 1,427 local active out of 1,428 distinct API links. 288 primary India, 297 eligible India, 1,043 known international and 96 unspecified. 25 total successful schedules, zero failures.

## Phase 3.1H · Expanded private discovery

31 private schedules across seven providers. First four new queries added 718 records. Passed 1,000 active jobs. No new direct tenant rights. Schema remains f31a70c4d982.

## Phase 3.1H · Approved baseline

Private main verified at `196154e5181d12f329e1b0a80843d294cc752f30`. 548 searchable, 549 genuine API records and seven successful schedules at baseline.

## Phase 3.1G · Verified local release · 21 December 2026

[Test evidence](docs/TEST_REPORT.md) · [Automation](docs/AUTOMATION.md) · [Source terms](docs/SOURCE_REGISTRY.md)

The local application is running on schema `f31a70c4d982`. Seven private schedules across four providers completed their first cycle with zero failures. 493 parsed, 194 new, 249 duplicate and 50 rejected. The 549 unique API jobs comprise **548 locally searchable** and one older pending record. All 64 legacy audit records remain separate. SQLite and FTS5 each contain 613 rows. General automation and automatic publishing are off. Public export is zero. The pre-existing manual publishing switch remains on with all publication gates intact.

Primary location totals are 18 India, 458 other known countries and 72 unspecified. 21 jobs explicitly include India in location or eligibility. 158 active jobs were posted today and 194 first discovered today. Experience results are 20 fresher, 202 with a positive minimum and zero overlap. All 144 original features remain tracked. Checks passed including 99 tests, build, 46 HTTP checks, live private acceptance, restart and both restores.

## Phase 3.1G · Worker verification · 21 December 2026

Upgraded to f31a70c4d982 after a disposable round trip. Private scanning started from /admin/automation with seven enrolled feeds. General tasks and publishing remain off.

## Phase 3.1G · Checkpoint and review

Private main verified at `d5512daa47463656123586bf309289c3492baf26`. Phase 3.1F baseline has 355 API records and 354 active local jobs. Schema e7b2c9a4d510.

## Phase 3.1F · 20 December 2026

[Real Job Data Activation and Local Search report](docs/PHASE_3_1F.md) · Local schema upgraded cleanly from `c2e4f8a1d309` to `e7b2c9a4d510`. Four documented GET APIs (`#100` Remotive, `#101` Remote OK, `#102` Himalayas, `#103` Arbeitnow) feed **354 genuine, verified vacancies exclusively in localhost search** (`visibility_scope='private_local'`), while **0 private jobs leak into public exports** (`/api/v1/public-export/jobs` returns `0`).

| Measure | Result |
|---|---|
| Companies | 10,301 total (`+221` real employers extracted cleanly from permitted API responses) |
| Verified company sites & careers | 32 verified employer websites, 24 verified career pages, 32 unsent outreach drafts (`#57..#99` disabled) |
| Sources (`104` total) | 99 legacy/candidate disabled, `#104` USAJOBS disabled awaiting free env keys, `#100–#103` enabled strictly for `private_local` search (`commercial=0`, `republish=0`) |
| Vacancies (`419` total) | **354 verified locally searchable** (`14` fresher, `341` experienced, `158` remote, `9` internships; `1` pending stale `>30d`), plus `56 pending / 3 quarantined / 5 rejected` legacy audit records and **0 published / 0 public exports** |
| External budget & runtime | `59 / 200` HTTP requests (`51` source probes + `8` live collection requests), `4` HTTP workers max, `0` browsers, `automation_enabled=0`, `auto_publish=0` |
| Backups & FTS5 | Pre-3.1F (`5675a33f...`) and Post-pilot (`2c9494ef...`) online backups restore-tested; `job_fts == 419 == jobs`; `PRAGMA integrity_check == ok` |
| Verification | `92` Python tests, ESLint (`0` warnings), TypeScript, Next.js build, migration round-trip, and desktop/mobile Playwright smoke passed |

## Phase 3.1E · 20 December 2026 (baseline before Phase 3.1F)

[Controlled pilot report](docs/PHASE_3_1E.md) · Local schema `c2e4f8a1d309` unchanged. The pilot has stopped. The following counts supersede all earlier snapshots.

| Measure | Result |
|---|---|
| Companies | 10,080 total, 10,027 in India, 10,044 missing seeds, 2 identity conflicts |
| Seed upload | 32 applied, 5 exact matches, 27 new records |
| Verified | 32 websites (+30), 24 career pages (+22) at 21 employers |
| Sources | 99 disabled, 87 permission records, 0 authorized, 32 unsent drafts |
| Vacancies | 56 pending, 3 quarantined, 5 rejected, 0 eligible, 0 published |
| External research | 166 of 200 requests, 591.41 seconds, 4 HTTP workers, 0 external browsers |
| Tests | 88 passed, full local checks and both restores passed |

No active schedules or automatic publication. Obtain founder approval before external contact or another pilot.

## Earlier records (historical)

Phase 3.1D Company Website Acquisition, Dataset Intelligence, ATS Integration Expansion, 14-Point Source Onboarding Checklist, Permission Outreach Templates, Admin Data Acquisition Center, and schema migration `c2e4f8a1d309` are complete locally (recovering and completing the Antigravity-interrupted Phase 3.1D tree on top of `908f4badc0c5cc1253c5195d7e713a5529bdddfd`). All 64 jobs remain non-public (`0` published), `automation_enabled` and `auto_publish` remain `0` (disabled), `56` sources are disabled (`enabled=0`) while `#57/#58` remain fail-closed with `(0,0,0,0)` rights flags (`0` collection/publication authorized), zero external emails/messages are sent, and port `8765` (`KEWAT AI VIDEO ANALYZER PRO`) was left untouched.

| Measure | Observed value |
|---|---:|
| Imported GLEIF companies, distinct LEIs (`IN` total `10,000`) | 10,000 |
| Total companies (`discovered` / `verified` / `quarantined` / `actively_hiring`) | 10,053 (10,050 / 2 / 1 / 0) |
| Website queues (`missing_seed` / `ready` / `verified` / `inactive`) | 10,049 / 0 / 2 / 1 |
| Priority distribution (`P0` / `P1` / `P2` / `P3` / `P4`) | 0 / 2 / 7,061 / 2,937 / 53 |
| Missing Indian states (reduced offline from `2,640`) | 445 |
| Researched dataset sources (`with_websites` / `manual_download` / `enrichment_only` / `ineligible`) | 15 (2 / 2 / 1 / 12) |
| Verified employer domains (`#131` Torus Digital, `#1640` VuNet Systems) | 2 |
| Confirmed verified career pages / rejected (`collection_allowed=0`) | 2 / 4 |
| ATS 19-platform matrix (`implemented & fixture-tested` / `detection-only`) | 12 / 7 |
| Registry rows (`validated` / `restricted` / `candidate` / `approved (0 rights)`) | 58 (22 / 15 / 19 / 2) |
| Permission rows (`terms_documented` / `robots_only` revoked / `unverified`) | 57 (2 / 2 / 53) |
| Canonical vacancies (`pending` / `quarantined` / `rejected` / `published` / `verified`) | 64 (58 / 3 / 3 / 0 / 0) |
| Job FTS5 rows (`job_fts` == `jobs`) | 64 |
| Automation enabled / Auto-publish / Emergency stop (`4` HTTP / `1` browser caps) | Disabled / Disabled / Off |

Current SQLite revision is `c2e4f8a1d309` (upgraded cleanly after verified backups `data/backups/jobfinder-20261219T171315402606Z.sqlite3`, `jobfinder-20261219T173421571950Z.sqlite3`, `jobfinder-20261220T150455797697Z.sqlite3`, and post-3.1D backup `jobfinder-20261220T150818469277Z.sqlite3`, SHA-256 `55f019d5de70950ef942e0ee8bc960fde5bb143990833f77dc0a384fef07a757`, disposable restore verified). Read `GET /api/v1/admin/acquisition/overview` and `GET /api/v1/admin/control` for live metrics.

## Phase 3.1D recovery, dataset research & ATS onboarding summary

- **Recovery from Antigravity interruption**: After Antigravity paused on credit exhaustion (`908f4ba` working tree), verified recovery bundles (`data/backups/recovery-31d.s2ohmY`, `data/recovery/`), fixed all 6 test failures (`batch.py` Select `.all()` & strict `supported_target` candidate guards, `acquisition.py` dataset pagination & thread-safe SQLite WAL seeding, `seed_importer.py` registration ID & alias fixes, `onboarding.py` `log(...)` args, `feeds.py` explicit leading Indian city extraction, and `test_phase31d.py` WAL session lock), and expanded regression coverage (`82` passing pytest cases, `0` warnings).
- **Controlled 15-source dataset research (`50 / 100` external HTTP requests)**: Verified real licenses & robots restrictions across `Startup India`, `Data.gov.in` (`GODL-India`, web `robots.txt` Disallow, no website column), `MCA V3` (`robots` Disallow), `STPI`, `SEZ India` (`robots` Disallow), `NASSCOM` (proprietary membership), `BSE` (`robots` Disallow), `NSE` (cross-host redirect/timeout), `Invest India`, `MIDC`, `Startup Karnataka` (old domain redirects outside gov -> caught by SSRF guard), `T-Hub`, `IITM Research Park` (~9 client links statically present but `Copyright All Rights Reserved` — legally ineligible without written consent), `GLEIF L1/L2` (`CC0 1.0`, `enrichment_only`, zero websites), and `Wikidata Entities Dump` (`CC0 1.0`, `query.wikidata.org/robots.txt` disallows `/sparql`, full dumps `43.9–157.8 GB` exceed 8 GB M2 laptop limits). Per Fail-Closed Rules 10 & 19, no unlicensed datasets were scraped or fabricated.
- **Seed importer, ATS expansion & Admin Acquisition Center**: Added streaming CSV/XLSX/JSON seed importer (`<=500` rows, 18-field mapper, 100-row preview, dry run, license gate, 6-tier intelligent matching keeping ambiguous rows separate, verified preservation, batch rollback, CSV/JSON reports), 8-category Website Input Queue (`missing_website_seed=10,049` isolated from external batches), `Recruitee`/`Workable`/`Oracle Recruiting`/`Teamtailor RSS` fixture-tested adapters (`12` total adapters / `19` detected platforms), 14-point Source Onboarding Checklist, reusable permission email draft templates (`zero auto-send`), and `/admin/acquisition`.

<!-- ai:phase -->
All India recruitment expansion after the reviewed private checkpoint. Local operation only.

<!-- ai:implemented -->
Private scheduler and notice queue, reviewed central and state profiles, multilingual OCR review, searchable government collections, block impact review, local member alerts and existing career and employer tools.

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
