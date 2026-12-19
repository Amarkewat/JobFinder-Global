# Limits and open evidence

- Local operator only. There is no account authentication. Do not expose these ports to a network.
- An unrelated Uvicorn service (`KEWAT AI VIDEO ANALYZER PRO`, PID `27969`, Python 3.13, ~9.9 MB RSS) listens on `127.0.0.1:8765`. It has zero conflict with JobFinder (`127.0.0.1:8000`, `localhost:3000`); do not terminate it without explicit approval.
- The 10,000 GLEIF records represent active private limited legal entities prioritizing India (`10,048` total `IN` records including `job_extraction`; `5,688` in 16 priority metro tokens). Exactly `2,688` Indian company records currently lack `state` metadata (higher than the earlier `2,640` figure once all `IN` records are counted). Two employer sites passed identity checks (`Torus Digital`, `VuNet`), one candidate (`Perceptyne #6087`) needs manual review, and `10,050` have `website_status='unknown'`. Wikidata SPARQL search was disallowed by robots.
- See [source health](docs/SOURCE_HEALTH.md) for four failed probes (`JobsCloud`, `MahaNMK`, `NCS`, `Job Bank Canada`). Redirects outside the approved host and uncorroborated NAT64-only answers fail closed.
- Phase 3.1B data remediation (`f3b19c4d2e10`) resolved the audited public exposure and normalizer bugs:
  - Previously published/verified pilot jobs `#1`, `#3`, and `#4` are now `quarantined` (public site lists `0` active openings; `/jobs/1`, `/jobs/3`, `/jobs/4` return HTTP `404` and FTS queries exclude them), and unsupported `actively_hiring` statuses on companies `#2` and `#3` were demoted to `discovered`.
  - Five non-vacancy navigation links (`#60–64` from Himalayas HTML scan `#7`) are `rejected` with diagnostic codes (`AI_TOOL_PAGE`, `CATEGORY_OR_DIRECTORY_PAGE`), and synthetic company `#53` (`Remote Job Board and Free AI Job Search Tools`) is `quarantined`.
  - Sources `#32` (`We Work Remotely`) and `#37` (`Himalayas`) have their `/robots.txt`-only `Permission` grants marked `evidence_quality='robots_only'` and `revoked_at` populated with all permission flags reset to `0` and collection paused; duplicate manual record `#56` (`www.wellfound.com`) is `restricted` and disabled.
  - Fixed [`backend/app/extraction/normalizer.py`](backend/app/extraction/normalizer.py) qualification boundaries (removing false `be`/`iti`/`me` tokens across all 59 feed roles; required vs preferred separation), removed the implicit `"IN"` country fallback (using `UNKNOWN_COUNTRY='ZZ'` for ambiguous `Remote`/`Not specified` and correcting `#5` -> `BR`, `#8` -> `FR`, `#16` -> `US`, `48` company rows -> `ZZ`), and hardened HTML extraction (`backend/app/ats/feeds.py`, `backend/app/scanner/service.py`).
  - Enabled documented official `rss` verification in [`backend/app/review.py`](backend/app/review.py) while strictly requiring verified employer/application ownership, non-robots valid grants, freshness, valid location & qualification, and non-quarantined state even for manual admin actions.
- Remaining live data gaps awaiting **Phase 3.1C approval**: all `56` remaining `pending` vacancies (`#2`, `#5–#59`) still lack verified employer domains, direct employer application URLs, and independent non-`/robots.txt` reuse permissions (all `58` sources remain disabled `enabled=0`); `0` published vacancies are live on the public portal today; `2,688` Indian GLEIF records lack `state` metadata; `10,050` companies remain `website_status='unknown'`.
- Salary range filtering uses recorded numbers and optional exact currency; no exchange-rate or pay-period conversion runs.
- Private GitHub repository `https://github.com/Amarkewat/JobFinder-Global.git` (`main...origin/main`) holds checkpoint `017de55` (Phase 3.1A). Neither GitHub nor local backups sync local SQLite runtime data, `.env`, logs, or contact inbox (`messages=0`). Historical Phase 1 commit `cc60fea` retains an earlier personal author email and machine path. A local `.github/workflows/ci.yml` exists for tests; no cloud deployment, live payments, or external billing run.

## Handover limits

<!-- ai:issues -->
Port 8765 runs an unrelated local app cleanly. Live database holds 0 published jobs, 3 quarantined, 5 rejected, and 56 pending lacking employer and reuse rights evidence. Admin lacks login isolation.

- Git history alone does not preserve later local changes, ignored runtime data or operating approvals. Review exported diffs locally before any commit or push.
- Installed Antigravity conventions and skill files were verified locally and Antigravity read-only handover succeeded; interactive IDE command menu execution remains manual.
- The local Node dependency tree reports three extraneous entries (`@emnapi/runtime`, `@img/sharp-wasm32` and `tslib`). Leave the installed workspace intact. Use `frontend/package-lock.json` for fresh installs.
