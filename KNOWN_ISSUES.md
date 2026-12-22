# Limits and open evidence

## All India recruitment expansion · 22 December 2026

The 557 Indian references span 36 jurisdictions for source review. They do not establish 36 jurisdictions with active jobs. Only Goa has state-specific listings. Local Maharashtra counts remain zero. Two reviewed central summaries lack counts. The official RSS paths are on hold after destination robots denials. Source terms, application routes and deadlines can change. OCR can misread digits or omit fields and always needs human confirmation. Marathi and Hindi cover recruitment navigation, counts and key detail labels. Shared search controls, other categories and original evidence retain their source language. Existing account, network and deployment limits remain. [Three blocks](docs/BLOCK_IMPACT.md) are unchanged.

## Government recruitment · 22 December 2026

There are two active Indian notices from Goa and zero from Maharashtra at this checkpoint. India's new recruitment profiles have no live scheduled web feed. The Income Tax subscription has a cross-host robots redirect. District policies require permission. Complex PDFs can omit or misorder text and need review. The local site trusts the operator on loopback. Private approval never authorizes publication. Three local application or source blocks predate migration. They hide 965 earlier jobs and restrict the Swedish schedule. Previous network and account limitations still apply.

## Phase 3.1H · Latest verified local state

Historical failures are retained. 24 schedules have retry counters pending a real successful scan. Unverified sectors, direct Indian government feeds, full administrative authorization and third-party integrations remain outstanding. No external deployment, messages or paid transactions.

## Phase 3.1H · Recovery and employer verification

33 historical scan failures remain visible. All holds passed rechecks. 24 schedules are waiting for a successful retry. No Indian government listings, new direct tenant grants or live employer submissions. Unknown locations and sectors stay explicit. Legacy admin remains machine-trusted.

## Phase 3.1H · Local roadmap continuation

Original network failures cannot be attributed conclusively from historical error classes. No new government or direct tenant grants. Legacy admin uses trusted loopback. Identity verification, full AI evaluation, gateway integration, external messaging, employer portal and deployment remain open.

## Phase 3.1H · Verification and handoff

No new direct employer, government or USAJOBS grants. Aggregated listings are source-reported, with no individual employer confirmation. Five thousand and higher targets remain open.

## Phase 3.1H · Expanded private discovery

The feed windows are deliberately bounded. Government and private sector counts exclude unclassified employers. Country eligibility can overlap. New direct employer and Indian government rights are outstanding.

## Phase 3.1H · Approved baseline

India government vacancy-level rights and tenant-specific grants remain unresolved. Geographic queries alone do not establish coverage.

## Phase 3.1G · Verified local release · 21 December 2026

The scheduler depends on the local services and an awake Mac. It consumes bounded current windows. The initial 50 rejected rows have aggregate diagnostics only. 72 searchable vacancies lack a reliable primary country. Feed origin, route, freshness and eligibility checks do not certify each employer or guarantee an external application is still live. There are zero domestic government roles in local search. USAJOBS registration and more Indian source rights remain open. The two employer identity conflicts, unsent outreach, commercial rights and multi-user authentication risks remain unchanged.

## Phase 3.1G · Worker verification · 21 December 2026

The free feeds expose bounded result windows. Provider links are checked against known URL patterns. Destination checks do not certify each employer independently. USAJOBS requires operator registration. Direct Indian sources remain on hold.

## Phase 3.1G · Checkpoint and review

One fresher overlaps the experienced filter and local activation drives recency. USAJOBS setup is missing. Existing consent and identity holds remain.

## Phase 3.1F · 20 December 2026

- Public/commercial exports intentionally remain `0` (`published=0`): all `354` live collected jobs come from non-commercial/attribution-only developer APIs (`#100` Remotive, `#101` Remote OK, `#102` Himalayas, `#103` Arbeitnow) strictly partitioned under `visibility_scope='private_local'` for localhost display only. `/api/v1/public-export/jobs` and `/api/v1/jobs?scope=public` return `0`.
- Domestic Indian government/employer portals (`#1..#30`, `#57..#99`) remain disabled for automated collection (`0` written employer consent grants; `32` outreach drafts unsent). National Indian jobs remain `0` in local automated search unless entered manually via `/admin/job-imports` or searched externally via `/external-search`.
- `USAJOBS Search API` (`#104`) requires free operator-supplied `USAJOBS_API_KEY` + `USAJOBS_USER_AGENT` env configuration before activation.
- All `64` legacy Phase 3.1B audit records preserve their exact reviewed states (`56 pending`, `3 quarantined`, `5 rejected` after restoring two UI-reopened `#63/#64` rejections with logged audit events); one fetched API item (`#78`, >30 days old) remains `pending` under the active freshness gate.
- `KEWAT AI VIDEO ANALYZER PRO` (`PID 27969`, Python 3.13, ~9.9 MB RSS on `127.0.0.1:8765`) remains running undisturbed alongside localhost-only JobFinder (`127.0.0.1:8000` / `localhost:3000`). See [Phase 3.1F details](docs/PHASE_3_1F.md).

## Phase 3.1E · 20 December 2026 (prior baseline)

No commercial vacancy grant exists for any of the 99 disabled sources. The public feed is empty by design. Pine Labs and Blue Dart remain in identity review. Eleven verified employers still lack a verified recruitment page. ATS markers and links have no confirmed board ownership. The public-link registry and factual seeds carry no vacancy license. The 27 new records have no inferred state or city. Restricted sites, failed DNS, TLS and robots checks were left untouched. There is no multi-user authentication. Keep both servers local. See [remaining evidence](docs/PHASE_3_1E.md).

## Earlier records (historical)

- Local operator only. There is no account authentication. Do not expose these ports to a network.
- An unrelated Uvicorn service (`KEWAT AI VIDEO ANALYZER PRO`, PID `27969`, Python 3.13, ~9.9 MB RSS) listens on `127.0.0.1:8765`. It has zero conflict with JobFinder (`127.0.0.1:8000`, `localhost:3000`); do not terminate it without explicit approval.
- The `10,000` GLEIF Indian records plus `53` other rows (`10,053` total) now have offline geo/industry enrichment (`2,195` missing Indian states populated via city/district and 2/3-digit PIN prefix maps across `33` states/UTs; `445` remain missing due to genuine city ambiguity such as `Aurangabad` across Maharashtra/Bihar or unmapped small towns; `6,906` remain `other` industry lacking explicit evidence tokens). In Pilot Batch #1 (`25` companies, `37/100` external HTTP requests), `2` employer websites passed multi-signal verification (`#131` Torus Digital, `#1640` VuNet Systems), `1` (`#6087` Perceptyne) resolved to an inactive/under-construction placeholder (`website_status='inactive'`), and all `22` prioritized firms lacking local website URLs (`#146..#533`) were cleanly skipped as `unknown` because `https://www.wikidata.org/robots.txt` disallows `/w/api.php` automated searches (`0` budget exceeded, `0` crashes).
- Pilot Batch #1 also caught two real-world discovery noise patterns that were immediately fixed and regressed-tested: `torusdigital.com/sitemap.xml` listed stock-ticker pages containing `"career"` (`/stocks/career-point-edutech-ltd-share-price`), now excluded cleanly from career candidates (`career_finder.py`), and homepage policy scanning ranked generic API blog/product links ahead of Terms/Privacy pages, now fixed to prioritize `terms` -> `legal` -> `privacy` (`permissions_finder.py`). Sources `#57` (`vunetsystems.com/terms-of-service`, `"All Rights Reserved"`) and `#58` (`www.torusdigital.com/terms-and-conditions`, `"No reproduction"` prohibition) remain strictly blocked (`collection_allowed=False`, `storage_allowed=False`, `republication_allowed=False`, `commercial_reuse_allowed=False`) even after a pre-recovery operator toggle (`approved:True`) in `review_events #285–#286` — onboarding evaluates `eligible_for_collection=False` and `eligible_for_publication=False` awaiting explicit commercial/operator licensing review.
- See [source health](docs/SOURCE_HEALTH.md) for four failed probes (`JobsCloud`, `MahaNMK`, `NCS`, `Job Bank Canada`). Redirects outside the approved host and uncorroborated NAT64-only answers fail closed.
- Phase 3.1B data remediation (`f3b19c4d2e10`) resolved the audited public exposure and normalizer bugs:
  - Previously published/verified pilot jobs `#1`, `#3`, and `#4` are now `quarantined` (public site lists `0` active openings; `/jobs/1`, `/jobs/3`, `/jobs/4` return HTTP `404` and FTS queries exclude them), and unsupported `actively_hiring` statuses on companies `#2` and `#3` were demoted to `discovered`.
  - Non-vacancy navigation links (`#61–63` from Himalayas HTML scan `#7`) remain `rejected` with diagnostic headings while `#60` and `#64` were reopened by an operator action to `pending` on 19 December 2026 (`review_events #287–#288`) and remain unpublished (`published=0`), and synthetic company `#53` (`Remote Job Board and Free AI Job Search Tools`) remains `quarantined`.
  - Sources `#32` (`We Work Remotely`) and `#37` (`Himalayas`) have their `/robots.txt`-only `Permission` grants marked `evidence_quality='robots_only'` and `revoked_at` populated with all permission flags reset to `0` and collection paused; duplicate manual record `#56` (`www.wellfound.com`) is `restricted` and disabled.
  - Fixed [`backend/app/extraction/normalizer.py`](backend/app/extraction/normalizer.py) qualification boundaries (removing false `be`/`iti`/`me` tokens across all 59 feed roles; required vs preferred separation), removed the implicit `"IN"` country fallback (using `UNKNOWN_COUNTRY='ZZ'` for ambiguous `Remote`/`Not specified` and correcting `#5` -> `BR`, `#8` -> `FR`, `#16` -> `US`, `48` company rows -> `ZZ`), and hardened HTML extraction (`backend/app/ats/feeds.py`, `backend/app/scanner/service.py`).
  - Enabled documented official `rss` verification in [`backend/app/review.py`](backend/app/review.py) while strictly requiring verified employer/application ownership, non-robots valid grants, freshness, valid location & qualification, and non-quarantined state even for manual admin actions.
- **Remaining live data supply blocker awaiting Phase 3.1E approval**: Across `15` researched datasets (`50/100` HTTP research requests cleanly respecting `robots.txt` & SSRF redirects), `0` directly downloadable, license-clear files containing Indian company official websites are available without manual keys/intervention (`Data.gov.in` GODL API key required & RoC CSVs lack website URLs; `IIT Madras Research Park` has ~9 website links statically but asserts `Copyright All Rights Reserved`; `Wikidata` `query.wikidata.org/robots.txt` disallows `/sparql` and CC0 full dumps are `43.9–157.8 GB`; `Startup Karnataka` old domain redirected outside gov -> caught by SSRF guard; `MCA`/`SEZ`/`BSE` disallow bots; `Startup India`/`STPI`/`NASSCOM`/`Invest India`/`MIDC`/`T-Hub` lack open bulk datasets). Consequently `10,049` companies remain in `missing_website_seed` (protected cleanly from verification request waste), all sources have `0` authorized collection/publication grants (`56` sources `enabled=0`; `#57` VuNet & `#58` Torus pass `8/14` onboarding checks with `(0,0,0,0)` permission flags pending explicit commercial/collection rights), and `0` live vacancies are published (`64` canonical: `58` pending, `3` quarantined, `3` rejected).
- Salary range filtering uses recorded numbers and optional exact currency; no exchange-rate or pay-period conversion runs.
- Private GitHub repository `https://github.com/Amarkewat/JobFinder-Global.git` (`main...origin/main`) holds checkpoint `908f4ba` (Phase 3.1C). Neither GitHub nor local backups sync local SQLite runtime data, `.env`, logs, or contact inbox (`messages=0`). Historical Phase 1 commit `cc60fea` retains an earlier personal author email and machine path. A local `.github/workflows/ci.yml` exists for tests; no cloud deployment, live payments, or external billing run.

## Handover limits

<!-- ai:issues -->
Indian government web schedules are on hold after robots denials. State specific records cover only Goa. Two central totals are unknown. OCR needs human review. Three local host blocks remain active.

- Git history alone does not preserve later local changes, ignored runtime data or operating approvals. Review exported diffs locally before any commit or push.
- Installed Antigravity conventions and skill files were verified locally and Antigravity read-only handover succeeded; interactive IDE command menu execution remains manual.
- The local Node dependency tree reports three extraneous entries (`@emnapi/runtime`, `@img/sharp-wasm32` and `tslib`). Leave the installed workspace intact. Use `frontend/package-lock.json` for fresh installs.
