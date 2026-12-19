# JobFinder Global handover

Open this working directory directly in Codex or Google Antigravity. Checkpoint `d6a381a` on `main` is synchronized with the private GitHub repository `https://github.com/Amarkewat/JobFinder-Global` (`origin/main`), preserving Phase 1 (`cc60fea`) and adding Phases 2–3 and the multi-AI memory system. Antigravity read-only handover is verified. Git excludes the local database, backups, dependencies, logs and private settings. Check `git status -sb -uall` after the six startup files. Never reset, clean, stash, stage or overwrite concurrent work. Use only one editor agent at a time.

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
Completed post handover memory refresh, port 8765 runtime check, Phase 3.1 read only audit and 17 part plan. Zero DB writes, external scans, automation, commits or pushes ran. Wait for founder approval.

### GitHub sync and Phase 3.1 audit · 19 December 2026

Checkpoint `d6a381a76fa79adc8f35065e14dbed8e7f809947` (**Complete Phase 3 and permanent multi-AI project memory system**) is verified and pushed to private `origin` (`https://github.com/Amarkewat/JobFinder-Global.git`, `main...origin/main`, `0` ahead / `0` behind). Check live Git status dynamically at any handover:

```bash
git status -sb -uall
git remote -v
git rev-list --left-right --count HEAD...origin/main
git log -5 --oneline
```

Review historical Phase 1 (`cc60fea3a4fe`) personal author metadata if repository visibility ever changes. All follow-up post-handover documentation updates, the [Phase 3.1 read-only audit](docs/PHASE_3_1_AUDIT.md) (covering all 64 canonical vacancies, 58 sources, and port `8765`), and the [Phase 3.1 implementation plan](docs/PHASE_3_1_PLAN.md) remain uncommitted in the working tree awaiting review and explicit founder approval before staging/committing or executing any code/DB changes.

**Exact next actions awaiting explicit approval** — (1) Approve a backup-protected remediation step on a disposable copy first: quarantine `#1, #3, #4` (unpublishing `#3, #4` due to unverified employer domains, aggregator `himalayas.app` apply links, and `/robots.txt`-only evidence), reject `#60–64` HTML nav-page false positives and remove/quarantine company `#53`, disable/pause `#32` WWR, `#37` Himalayas & duplicate `#56` `www.wellfound.com`, and fix [`backend/app/extraction/normalizer.py`](backend/app/extraction/normalizer.py) (`extract_qualification` boundaries & `infer_country` `"Remote"`/`Brazil`/`France` handling); (2) approve the India-first Phase 3.1 execution sequence toward the aspirational 500/200/20/5,000/1,000 milestones in [docs/PHASE_3_1_PLAN.md](docs/PHASE_3_1_PLAN.md) and review proposed Git checkpoint changes in [TASKS.md](TASKS.md).

<!-- snapshot:start -->
Git at export · main · base `d6a381a76fa7` · 0 staged · 15 modified · 2 untracked · 0 changed paths withheld. Recheck Git before editing.

Local migration head `c0326b7d3aa1`. Full reviewed paths are in [AI_CONTEXT.md](AI_CONTEXT.md).
<!-- snapshot:end -->
