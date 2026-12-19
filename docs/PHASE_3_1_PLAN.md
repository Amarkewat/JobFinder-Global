# Phase 3.1 Implementation Plan · Genuine Vacancy Expansion and Controlled Automation

Status: **Phase 3.1A audit (`017de55`) & Phase 3.1B remediation/engine upgrades (`f3b19c4d2e10`) complete locally; Phase 3.1C external website discovery, ATS probes, and collection await explicit founder approval**. Prepared originally from Checkpoint `d6a381a76fa79adc8f35065e14dbed8e7f809947` / `c0326b7d3aa1`.

## 0. Scope, Hardware & Security Guardrails

- **Target host**: MacBook Air M2, 8 GB RAM, macOS ARM64, localhost only (`127.0.0.1:8000` API, `localhost:3000` Next.js).
- **Concurrency & resource limits**: Max `4` concurrent HTTP workers (`http_worker_limit=4`), max `1` browser worker (`browser_worker_limit=1`, Playwright only on explicitly granted JS-only pages), `MEMORY_SOFT_LIMIT_MB = 1500.0`, single production build at a time, incremental SQLite batch commits (50–250 rows).
- **Zero-cost & zero-bypass**: Zero paid APIs, zero cloud billing/deployment, zero proxy evasion, zero CAPTCHA/paywall/login bypass, zero automatic scraping of restricted boards, zero fabricated company/job/license data.
- **Safety gates**: Keep `automation_enabled=0` and `auto_publish=0` until each remediation and dry-run acceptance gate passes on a disposable copy first; keep separate explicit approval before any external scan batch, live DB update, schedule activation, auto-release, or Git commit/push.

### Aspirational Phase 3.1 Milestones (Never Fabricate to Meet Targets)

1. **500** verified official company websites (starting from India's priority metros across the `10,053` records).
2. **200** verified official career websites / career portals.
3. **20** authorized, documented, passing job collection endpoints (official career feeds, ATS boards, or licensed public APIs).
4. **5,000** genuine normalized canonical vacancies (deduplicated with multi-source provenance).
5. **1,000** authorized, verified, publishable vacancies passing every [`backend/app/review.py`](../backend/app/review.py) gate.

---

## 1. Company Priority Engine

- **Extend [`backend/app/discovery/engine.py`](../backend/app/discovery/engine.py) & [`india_geo.py`](../backend/app/discovery/india_geo.py)**:
  - Add a deterministic priority scorer (no external calls) scoring the `10,053` companies by:
    1. `country == 'IN'` (`10,048` rows) prioritized ahead of non-Indian entries.
    2. Priority city clusters (`Mumbai`, `Navi Mumbai`, `Thane`, `Pune`, `Bengaluru`, `Hyderabad`, `Chennai`, `Delhi`, `New Delhi`, `Noida`, `Gurugram`, `Ahmedabad`, `Surat`, `Kolkata`, `Nagpur`, `Nashik` — already `5,688` matched records).
    3. Prior verification progress (`website_status == 'candidate'` like Perceptyne `#6087` -> `verified` `#131, #1640` without active career collection yet).
    4. Active hiring signals or clean legal-entity metadata (`discovery_source == 'GLEIF CC0'` with LEI & state).
  - Enrich missing Indian `state` metadata (`2,688` of `10,048` `IN` records) purely locally from `CITY_TO_STATE` and optional user-approved Ministry of Corporate Affairs (`RoC-wise Company Master Data`) local CSV/XLSX import documented in [`docs/DATABASE.md`](DATABASE.md).
- **Queue exposure**: Add read-only priority sorting/filtering in `/api/v1/discovery/companies` and `/admin/website-review` so operators process highest-value Indian employers first in bounded batches (e.g., 25–100 per run).

## 2. Official Company Website Discovery

- **Enhance [`backend/app/discovery/website_finder.py`](../backend/app/discovery/website_finder.py)**:
  - Keep strict policy: never guess or fabricate domains (`company.com` pattern guessing remains strictly forbidden).
  - Expand permitted discovery inputs before live probes:
    1. User-imported authorized directories (MCA RoC / startup / MSME datasets via CSV/XLSX/JSON bulk mapper).
    2. Permitted public entity Knowledge Graph lookups (e.g., Wikidata P856 API when robots-allowed, using multi-token entity + country `India`/jurisdiction matching to avoid name collisions).
    3. Verified employer mentions in authorized ATS board metadata (`boards-api.greenhouse.io` / `api.lever.co` `website` / `careers` backlinks where verified).
  - Store candidate domain with provenance URL and score `< 1.0` in `website_status='candidate'` until verified; distinguish `candidate`, `verified`, `unreachable`, `invalid`, and `unknown`.

## 3. Employer Identity Verification

- **Harden `website_finder.py` (`_assess_website`) & `review.py`**:
  - Require two independent corroborating signals before upgrading `candidate` -> `verified`:
    1. Registrable host matches normalized company brand tokens or official entity legal name on homepage `<title>`, `<meta>`, JSON-LD `Organization`/`Corporation`, `rel=canonical`, or Legal/About footer (explicitly handling corporate suffixes `Pvt Ltd`, `Private Limited`, `LLP`, `India`).
    2. Exact HTTPS 2xx response via `SafeHttpClient` pinned DNS (`resolve_public()`), no cross-domain redirect outside the brand apex domain, no blocklist/parked-domain patterns, and non-zero content hash.
  - Conflicting org metadata, cross-host redirects (e.g. parent conglomerate vs subsidiary), or low confidence route strictly to `/admin/website-review` manual queue (`candidate`), recording `ReviewEvent` before/after evidence.

## 4. Career Page Discovery

- **Refine [`backend/app/discovery/career_finder.py`](../backend/app/discovery/career_finder.py)**:
  - Fix keyword false positives learned from Torus Digital mutual-fund pages (`career_sites #3–#5`): require recruitment navigation context (header/footer/nav links, dedicated `/careers` or `careers.<domain>` subdomain, sitemap URLs matching recruitment segments) and penalize investment/product paths (`/mutual-funds/`, `/blog/`, `/news/`, `/products/`).
  - Verify discovered URLs via `SafeHttpClient` (`HEAD`/`GET`), `robots.txt` evaluation, ATS host detection (`boards.greenhouse.io`, `jobs.lever.co`, `jobs.ashbyhq.com`, `jobs.smartrecruiters.com`, permitted `*.myworkdayjobs.com`, career RSS/JSON-LD pages), and store `CareerSite` disabled (`enabled=0`) until reviewed.

## 5. Authorized ATS Integration

- **Expand & test [`backend/app/ats/adapters.py`](../backend/app/ats/adapters.py) & `feeds.py`**:
  - Maintain strict contract: **no adapter claim without passing live/contract integration tests AND verified robots/terms permission**.
  - Priority Phase 3.1 ATS adapters on Indian/remote verified employers:
    - **Greenhouse** (`boards-api.greenhouse.io/v1/boards/{token}/jobs?content=true`) — already sampled cleanly on DoorDash India & DevRev; bind board token directly to verified `Company` + `CareerSite(page_type='ats_board')` so `review.official_target()` passes.
    - **Lever** (`api.lever.co/v0/postings/{slug}?mode=json`) — already sampled on Drivetrain, Z1 Tech, Zoox; bind board slug to verified `Company` + `CareerSite`.
    - **Ashby** (`jobs.ashbyhq.com` / public GraphQL/posting API where robots & ToS permit) & **SmartRecruiters** (`api.smartrecruiters.com/v1/companies/{id}/postings`).
    - **Workday** (`wday/cxs/{tenant}/{board}/jobs` JSON POST only where robots/terms explicitly allow) and **Official Employer JSON-LD (`JobPosting`) / Sitemap / RSS**.
  - Exclude any aggregator/restricted host from ATS auto-binding unless documented in an approved `Permission`.

## 6. Source Permission Management

- **Fix existing permission gaps surfaced in Phase 3.1 Audit**:
  - Audit all `sources` (`58`) and separate `collection_allowed`, `storage_allowed`, `reuse_allowed` (factual metadata), `republication_allowed` (user-facing directory listing), and `commercial_reuse_allowed`, alongside `api_available`, `rss_available`, `robots_status`, `terms_summary`, `evidence_url` (never `/robots.txt`), `expires_on`, and `rate_limit_rpm`.
  - Enforce in [`backend/app/safety.py`](../backend/app/safety.py) + `review.py`: auto-created employer sources (`#57`, `#58`, future verified Indian companies) start `enabled=0`, `status='validated'`, creating a `Permission` row ONLY after explicit operator/ToS review of that company/ATS board (e.g., documented open API terms + robots `Allow` for collection/factual listing).
  - Immediately quarantine/disable `#32 We Work Remotely`, `#37 Himalayas` (until independent ToS/rights beyond `/robots.txt` are confirmed), and disable duplicate `#56 www.wellfound.com`.

## 7. Real Vacancy Collection

- **Bounded single-source & batch collection via `scanner/service.py`**:
  - Tighten HTML scanner (`feeds.py` / `scanner/service.py`) to reject site navigation / statistics links (remediating `scan_job #7` jobs `#60–#64` where `AI job matching` etc. were saved as jobs). Require at least JSON-LD `JobPosting`, documented ATS API, RSS/Atom with `<item>`/`<entry>` job semantics, or explicit job-detail container heuristics with valid non-generic employer identity.
  - Keep strict separation between aggregator discovery leads (which link to external ATS/employer pages for follow-up domain resolution) vs official verified collection (which inserts clean vacancies tied to verified `Company` and `Source`).

## 8. Job Normalization

- **Immediate bug fixes in [`backend/app/extraction/normalizer.py`](../backend/app/extraction/normalizer.py)**:
  1. Replace unanchored `extract_qualification()` pattern with strict word boundaries (`\bB\.?E\.?\b`, `\bITI\b`, case-aware checks avoiding English `"be"`/`"iti"` substrings inside words like `"being"`, `"abilities"`, `"opportunities"`). Re-run normalization regression suite + cleanup on stored drafts.
  2. Fix `infer_country(location_text, fallback=...)` so `"Remote"`, `"Worldwide"`, `"Anywhere"`, and `"Not specified"` map to `fallback=None` or `"GL"` / `"REMOTE"` / explicit `country` field rather than silently defaulting to `"IN"`, and audit country lookup order so `"Brazil"` -> `"BR"` and `"France"` -> `"FR"` never regress to `"IN"`.
  3. Extend salary/experience/work-mode parsers to cleanly capture hourly/monthly USD/INR disclosures (`$16+/hr`, `$90-$170/hr`, `₹ LPA`) when explicitly present, while strictly leaving undisclosed attributes `None`.
  4. Never invent missing dates, salaries, qualifications, or companies (`company #53` cleanup).

## 9. Duplicate Detection

- **Strengthen [`backend/app/extraction/dedup.py`](../backend/app/extraction/dedup.py) & `review.py`**:
  - Preserve multi-signal deduplication: exact `(company_id, requisition_id)`, `canonical_apply_url` (stripped tracking params + lowercase host + normalized path), normalized `(company_name, title, location)` SHA-256 `dedup_fingerprint`, and token-Jaccard `content_hash` / description similarity.
  - Cross-source merging: when the same role is seen on an aggregator AND an official ATS/career board, prefer the verified official employer source & application destination as the canonical record while keeping both provenance links in `JobSourceReference`.

## 10. Official Application Verification

- **Enforce official-destination invariant**:
  - Require `apply_url` host to resolve to either `company.official_domain` or an approved `CareerSite(page_type='ats_board')` belonging to that `company_id`.
  - Use `SafeHttpClient` (`same_host` or verified redirect chain within employer -> bound ATS domain) to verify live HTTP 200 status of application URLs; never resolve aggregator links into unverified off-domain redirects silently (`redirect_review`).
  - Surface unconfirmed aggregator `apply_url`s clearly in `/admin` review queues; disallow automatic verification or release while `apply_host` differs from employer/ATS hosts.

## 11. Expired Vacancy Detection

- **Operationalize `review.py` (`monitor=True`) without outage false positives**:
  - Check due active/verified/published roles against `freshness_days` (`30` days default), explicit `deadline < today` (`deadline_passed`), and official URL probe status:
    - Expire deterministically on `404` / `410` (`removed_404`, `removed_410`), explicit `CLOSED` notice regex (`closed_notice`), or ATS JSON status `{closed, removed, withdrawn, expired}` (`ats_removed`).
    - Never expire on transient timeouts, 429/5xx, DNS hiccups, or one partial feed omission (`temporary_or_restricted`, `temporary_error`, `access_restricted`).
  - Log every monitoring check in `ReviewEvent` and strip expired items cleanly from `PublishingQueue` and `job_fts`/public queries.

## 12. Publication Eligibility

- **Align [`backend/app/review.py`](../backend/app/review.py) + [`backend/app/safety.py`](../backend/app/safety.py) predicates**:
  - Maintain single backend eligibility predicate across `/jobs`, `/jobs/{id}`, `/companies`, `/companies/{id}`, and FTS5 search (`Job.state == 'published'`, active deadline, active company, enabled & `approved` non-blocked source with valid `Permission` flags and non-expired `expires_on`).
  - Decide explicitly how `permitted_method == 'rss'` interacts with `review.py` line 73: keep strict rule that aggregator RSS alone cannot pass automated verification (`unsupported_verification_method`) unless the official employer/ATS destination itself is verified via `ats_api` / `api` / `html_permitted` or dedicated official employer RSS with valid non-robots license.
  - Ensure editing any verified/published vacancy or revoking source/domain approval immediately resets/hides public visibility.

## 13. Permission Revocation

- **Immediate enforcement**:
  - Editing or disabling a `Source`, flipping any `Permission` flag (`collection`, `storage`, `reuse`, `republication`) to `0`, setting past `expires_on`, marking a `Source` `restricted`/`blocked`, or adding a `Block` entry instantly excludes all dependent jobs from public SQLite/FTS queries (`eligible()`), triggers monitoring `rights_withdrawn` / `source_withdrawn` expiration, and blocks scheduler tasks targeting that source.
  - Add one-click "Quarantine source & unpublish dependent jobs" action in `/admin` Source & Control views, logging `ReviewEvent` audit trails.

## 14. Review Dashboard

- **Extend `frontend/src/components/admin/` & [`backend/app/routers/control.py`](../backend/app/routers/control.py)**:
  - Surface audit classifications (`Quarantine`, `Reject`, `Needs Evidence`, `Ready`) and specific `ReviewEvent` blocking reasons (`unconfirmed_employer_or_application`, `permission_or_block`, `missing_requisition`, etc.) directly inside Verification & Control Center queues.
  - Support bulk reject/quarantine for invalid extractions (like `#60–#64`), side-by-side employer domain vs apply URL comparison, one-click ToS/evidence entry validation (warning if `/robots.txt` is entered as evidence), and milestone progress widgets toward 500/200/20/5,000/1,000 without inflating counts.

## 15. Controlled Automation

- **Graduated local activation (only after explicit approval)**:
  - Keep [`backend/app/automation/scheduler.py`](../backend/app/automation/scheduler.py) caps strict (`MAX_HTTP_WORKERS=4`, `MAX_BROWSER_WORKERS=1`, `MEMORY_SOFT_LIMIT_MB=1500.0`, per-host RPM rate limiting, exponential backoff + failure auto-pause, SQLite WAL online backups before scheduled batches).
  - Run trial schedules in disposable SQLite copies first across:
    1. `company_discovery` / `website_verify` / `career_discover` batches (small chunks: 25 companies/run, India metros first).
    2. `source_scan` / `health_recheck` ONLY on explicitly approved official/ATS endpoints.
    3. `job_verify` / `expiry_monitor` / `backup`.
  - Keep `auto_publish=0` until automated `assess` -> `matched` accuracy is validated across a bounded operator-audited pilot sample (`>= 20` real roles with zero false positives).

## 16. Emergency Stop

- **Fail-closed kill switch**:
  - Maintain instant `/api/v1/automation/emergency-stop` setting `emergency_stop=1`, `automation_enabled=0`, cancelling active asyncio HTTP/browser tasks, pausing running `ScanJob` / `ScheduledTask` records, and logging an operator audit event.
  - Surface sticky banner and Emergency Stop button globally in `/admin` layout header (`control-center.tsx` & `automation-panel.tsx`), keeping all public/admin reads available even when automation is stopped.

## 17. Rollback and Recovery

- **Deterministic reversibility before any state mutation**:
  1. Run `./scripts/backup.sh` (SQLite online backup API) + integrity/FK verification before any remediation script, batch import, schema change, or scheduler enablement.
  2. Test every remediation (unpublishing `#3, #4`, quarantining `#1`, rejecting `#60–#64`, normalizer re-runs, ATS batch imports) on an isolated `JOBFINDER_DB` copy first.
  3. Keep `ReviewEvent` immutable before/after snapshots for every vacancy/company state transition so any incorrect quarantine/rejection can be inspected and reversed cleanly.
  4. Never run Alembic `downgrade` on live data; keep every Alembic schema extension forward-reversible and smoke-tested on copies first (`upgrade -> downgrade -> upgrade` + row comparison).
