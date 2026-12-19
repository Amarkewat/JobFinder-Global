# JobFinder Global handover

Open this working directory directly in Codex or Google Antigravity. Checkpoint `017de55` (Phase 3.1A audit & project memory) on `main` is synchronized with the private GitHub repository `https://github.com/Amarkewat/JobFinder-Global` (`origin/main`), preserving Phase 1 (`cc60fea`) and Phase 3 (`d6a381a`). Phase 3.1B data remediation, schema migration `f3b19c4d2e10`, extraction/verification hardening, and admin quality controls have been implemented and applied cleanly locally; wait for separate approval before Phase 3.1C external website discovery, ATS probes, or bulk collection. Git excludes the local database, backups, dependencies, logs and private settings. Check `git status -sb -uall` after the six startup files. Never reset, clean, stash, stage or overwrite concurrent work. Use only one editor agent at a time.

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
Completed Phase 3.1B data remediation, migration f3b19c4d2e10, normalizer and verification hardening, and admin quality controls. Automation remains off. Awaiting Phase 3.1C approval.

### Phase 3.1B completion and handover · 19 December 2026

Phase 3.1A (`017de55b58f34be4de5ddc0b71d4c95f975d4be6`) was verified and pushed to private `origin/main` (`https://github.com/Amarkewat/JobFinder-Global.git`). Live SQLite schema is migrated to `f3b19c4d2e10` (`head`), protected by verified online backup `data/backups/jobfinder-20261219T162139328562Z.sqlite3`. Check live Git status dynamically at any handover:

```bash
git status -sb -uall
git remote -v
git rev-list --left-right --count HEAD...origin/main
git log -5 --oneline
```

**State after Phase 3.1B remediation**: All 64 canonical vacancies remain non-public (`0` published, `3` quarantined `#1/#3/#4`, `5` rejected `#60–#64`, `56` pending `#2/#5–#59`), `#53` is quarantined (`1` company quarantined, `2` verified `#131/#1640`, `10,050` discovered, `0` actively_hiring), `#32` We Work Remotely and `#37` Himalayas have revoked `robots_only` permissions and are disabled, and `#56` duplicate `www.wellfound.com` is `restricted` / disabled.

**Next actions awaiting explicit founder approval** — Execute Phase 3.1C India-first discovery, official website verification, career page discovery, authorized ATS board integration (starting from verified Indian metro corporations and `#131` Torus Digital, `#1640` VuNet Systems, `#6087` Perceptyne), and genuine vacancy collection on `4` HTTP / `1` browser worker limits toward [docs/PHASE_3_1_PLAN.md](docs/PHASE_3_1_PLAN.md). Do not run external scans, automation schedules, or automatic publishing without explicit permission.

<!-- snapshot:start -->
Git at export · main · base `017de55b58f3` · 0 staged · 40 modified · 3 untracked · 0 changed paths withheld. Recheck Git before editing.

Local migration head `f3b19c4d2e10`. Full reviewed paths are in [AI_CONTEXT.md](AI_CONTEXT.md).
<!-- snapshot:end -->
