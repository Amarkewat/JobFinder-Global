# JobFinder Global handover

Open this working directory directly in Codex or Google Antigravity. Checkpoint `f4c3246` (Phase 3.1B data remediation & quality upgrades) on `main` is synchronized with the private GitHub repository `https://github.com/Amarkewat/JobFinder-Global` (`origin/main`), preserving Phase 1 (`cc60fea`), Phase 3 (`d6a381a`), and Phase 3.1A (`017de55`). Phase 3.1C (company priority engine, offline geo/industry enrichment, multi-signal official website verification, career/ATS platform identification, source permission evidence engine, controlled pilot batch, admin discovery dashboard & profile updates, and schema migration `a4c8d1e2b709`) has been implemented and verified locally with a completed 25-company controlled pilot batch (`37/100` external HTTP requests). Wait for explicit founder approval before Phase 3.1D larger batches, live ATS vacancy collection, scheduled automation, or automatic publishing. Git excludes the local database, backups, dependencies, logs and private settings. Check `git status -sb -uall` after the six startup files. Never reset, clean, stash, stage or overwrite concurrent work. Use only one editor agent at a time.

Read AGENTS.md, PROJECT_MASTER.md, PROJECT_STATUS.md, HANDOVER.md, TASKS.md and KNOWN_ISSUES.md in order. Phase 3 is complete locally. Phase 3.1 and later phases await founder approval. Do not enable automation, publishing automation, billing or deployment. Keep data, .env, backups, logs and credentials local. Check the live database revision before restarting, since start.sh applies migrations.

## Start and check the local installation

```bash
cd "$HOME/Downloads/JobFinder"
git status --short --branch -uall
git log -5 --oneline
git diff --stat
git diff --cached --stat
./scripts/project-status.sh
./scripts/check-project.sh
./start.sh
curl -fsS http://127.0.0.1:8000/health
curl -fsS http://localhost:3000/api/v1/admin/control
.venv/bin/python scripts/check_site.py
```

Use [the site](http://localhost:3000/), [companies](http://localhost:3000/companies), [the control center](http://localhost:3000/admin), [website review](http://localhost:3000/admin/website-review) and [API docs](http://127.0.0.1:8000/docs). Reuse the running services (`127.0.0.1:8000` backend and `localhost:3000` frontend). An unrelated workstation Uvicorn service (`KEWAT AI VIDEO ANALYZER PRO`, Python 3.13, PID `27969`) listens on `127.0.0.1:8765` with zero port conflict — leave it untouched. The API needs a restart after Python edits. Use `./stop.sh` and `./start.sh` only for this checkout's managed processes.

## Verification

```bash
./scripts/migrate.sh check
./scripts/test.sh
.venv/bin/python tests/browser_smoke.py
.venv/bin/python -m scripts.benchmark_search
```

Back up with `./scripts/backup.sh` before any reviewed migration. Do not repeat network collection, an import or publication as part of startup. The normal tests require no third-party data. Never downgrade the live database. A clone alone does not carry the local data. The operator can use the same directory in another editor without transferring databases or granting remote access.

## Memory work checkpoint

<!-- ai:task -->
Completed Phase 3.1C company priority engine, offline enrichment, multi signal website and career verification, 19 platform ATS detection, permission evidence engine, migration a4c8d1e2b709 and controlled 25 company pilot batch. Automation remains off. Awaiting Phase 3.1D approval.

### Phase 3.1C completion and handover · 19 December 2026

Phase 3.1B (`f4c324667f1ca97ea1c7d503c5de0c43dde35436`) is preserved on private `origin/main` (`https://github.com/Amarkewat/JobFinder-Global.git`). Live SQLite schema is migrated to `a4c8d1e2b709` (`head`), protected by verified pre-3.1C backup `data/backups/jobfinder-20261219T164548103013Z.sqlite3` and post-pilot backup `data/backups/jobfinder-20261219T170542063041Z.sqlite3` (SHA-256 `2035d164050dcc348965be158d86f9ec51b6289768f984ffdf8dff9cc837e029`, disposable restore verified). Check live Git status dynamically at any handover:

```bash
git status -sb -uall
git remote -v
git rev-list --left-right --count HEAD...origin/main
git log -5 --oneline
```

**State after Phase 3.1C controlled pilot**: Batch #1 (`Phase 3.1C Controlled Pilot`) finished `completed` (`37/100` external HTTP requests, `25` processed, `2` verified `#131` `www.torusdigital.com` & `#1640` `vunetsystems.com`, `1` `inactive` `#6087` Perceptyne placeholder, `22` skipped `unknown` with zero candidate URLs because `wikidata.org/robots.txt` disallows `/w/api.php`, `0` crashes/failed), `2,195` Indian state rows enriched offline (`445` ambiguous/unmapped remaining), `10,053` companies scored (`P0=0, P1=2, P2=7061, P3=2937, P4=53`), `2` verified disabled career pages (`0` rejected in final live filter + 4 retained `rejected` rows), `2` terms-documented disabled company sources (`#57` `/terms-of-service`, `#58` `/terms-and-conditions` `"No reproduction"`), `0` published vacancies (`64` total: `56` pending, `3` quarantined, `5` rejected), and `automation_enabled=0` / `auto_publish=0`.

**Next actions awaiting explicit founder approval (Phase 3.1D)** — Ingest approved Indian employer website sources (e.g., operator-supplied MCA RoC `Company Master Data` / startup directories or explicit employer CSV/XLSX URL batches) to resolve the `10,050` unknown domains (`wikidata.org/robots.txt` disallows `/w/api.php` automated search), run bounded follow-up discovery batches, review Perceptyne & career/ATS permissions, and obtain separate explicit approval before external vacancy collection, scheduling, or automatic publishing.

<!-- snapshot:start -->
Git at export · main · base `f4c324667f1c` · 0 staged · 34 modified · 6 untracked · 0 changed paths withheld. Recheck Git before editing.

Local migration head `a4c8d1e2b709`. Full reviewed paths are in [AI_CONTEXT.md](AI_CONTEXT.md).
<!-- snapshot:end -->
