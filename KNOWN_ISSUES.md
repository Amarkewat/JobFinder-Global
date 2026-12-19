# Limits and open evidence

- Local operator only. There is no account authentication. Do not expose these ports to a network.
- An unrelated Uvicorn service (`KEWAT AI VIDEO ANALYZER PRO`, PID `27969`, Python 3.13, ~9.9 MB RSS) listens on `127.0.0.1:8765`. It has zero conflict with JobFinder (`127.0.0.1:8000`, `localhost:3000`); do not terminate it without explicit approval.
- The 10,000 GLEIF records represent active private limited legal entities prioritizing India (`10,048` total `IN` records including `job_extraction`; `5,688` in 16 priority metro tokens). Exactly `2,688` Indian company records currently lack `state` metadata (higher than the earlier `2,640` figure once all `IN` records are counted). Two employer sites passed identity checks (`Torus Digital`, `VuNet`), one candidate (`Perceptyne #6087`) needs manual review, and `10,050` have `website_status='unknown'`. Wikidata SPARQL search was disallowed by robots.
- See [source health](docs/SOURCE_HEALTH.md) for four failed probes (`JobsCloud`, `MahaNMK`, `NCS`, `Job Bank Canada`). Redirects outside the approved host and uncorroborated NAT64-only answers fail closed.
- Read-only Phase 3.1 audit ([docs/PHASE_3_1_AUDIT.md](docs/PHASE_3_1_AUDIT.md)) found **0 of 64 canonical jobs** currently meet independent publication standards:
  - Both published roles (`#3` Salesfive Consulting, `#4` K2 Space) and verified role (`#1`) point to `himalayas.app` aggregator apply URLs, lack official employer domain verification, lack requisition IDs, rely on `/robots.txt` (`commercial_reuse_allowed=0`), and are recommended for quarantine/unpublishing pending approval.
  - Five pending records (`#60–64` from HTML scan `#7` on `https://himalayas.app/`) are non-vacancy site navigation pages attached to synthetic company `#53` (`Remote Job Board and Free AI Job Search Tools`) and should be rejected.
  - All 50 We Work Remotely RSS records (`#10–59`) lack `posted_at`, deadline, salary, and employer domains, rely on `/robots.txt` (`commercial=0`), and trigger `unsupported_verification_method` (`permitted_method='rss'`) in [`backend/app/review.py`](backend/app/review.py).
- Two extraction bugs in [`backend/app/extraction/normalizer.py`](backend/app/extraction/normalizer.py) were observed directly against the 64 jobs (fix awaiting approval):
  - `extract_qualification()` lacks word boundaries on `B.?E.?` and `ITI`, emitting spurious `be, iti` tokens across all 59 feed jobs (`#1–59`).
  - `infer_country()` falls back to `"IN"` when location is `"Remote"` (`#10–59`, misclassifying `US ONLY` / `Canada` roles as `IN`) or `"Not specified"` (`#60–64`), and jobs `#5` (`Brazil`) and `#8` (`France`) plus their company rows (`#4`, `#6`) were stored with `country='IN'`.
- One manually enabled `www.wellfound.com` source (`#56`, `candidate`, `manual_only`, unchecked, no grant) conflicts in intent with restricted `wellfound.com` (`#36`, `external_search_link`). Disable `#56` upon approval.
- Salary range filtering uses recorded numbers and optional exact currency; no exchange-rate or pay-period conversion runs.
- Private GitHub repository `https://github.com/Amarkewat/JobFinder-Global.git` (`main...origin/main`) is synchronized at `d6a381a`. Neither GitHub nor local backups sync local SQLite runtime data, `.env`, logs, or contact inbox (`messages=0`). Historical Phase 1 commit `cc60fea` retains an earlier personal author email and machine path. A local `.github/workflows/ci.yml` exists for tests; no cloud deployment, live payments, or external billing run.

## Handover limits

<!-- ai:issues -->
Port 8765 runs an unrelated local app cleanly. Audit found 0 of 64 jobs publishable today: 3 quarantine candidates, 5 nav rejects, 56 needing employer and rights proof, plus normalizer country and qualification bugs. Admin lacks login isolation.

- Git history alone does not preserve later local changes, ignored runtime data or operating approvals. Review exported diffs locally before any commit or push.
- Installed Antigravity conventions and skill files were verified locally and Antigravity read-only handover succeeded; interactive IDE command menu execution remains manual.
- The local Node dependency tree reports three extraneous entries (`@emnapi/runtime`, `@img/sharp-wasm32` and `tslib`). Leave the installed workspace intact. Use `frontend/package-lock.json` for fresh installs.
