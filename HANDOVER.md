# JobFinder Global handover

Open this working directory directly in Codex or Google Antigravity. The local checkpoint on main preserves Phase 1 and adds Phase 2, Phase 3 and the multi-AI memory system. Git excludes the local database, backups, dependencies, logs and private settings. Check `git status -sb -uall` after the six startup files. Never reset, clean, stash, stage or overwrite concurrent work. Use only one editor agent at a time.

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

Use [the site](http://localhost:3000/), [companies](http://localhost:3000/companies), [the control center](http://localhost:3000/admin), [website review](http://localhost:3000/admin/website-review) and [API docs](http://127.0.0.1:8000/docs). Reuse the running services. The API needs a restart after Python edits. Use `./stop.sh` and `./start.sh` only for this checkout's managed processes.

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
The local checkpoint covers Phases 1 through 3 and the multi-AI memory system. No remote push or further product implementation is approved. Wait for the founder.

### Local checkpoint · 19 December 2026

The checkpoint is **Complete Phase 3 and permanent multi-AI project memory system** on `main`, directly after Phase 1 commit `cc60fea3a4fe`. The [manifest](docs/CHECKPOINT_FILES.txt) records the exact 111 paths reviewed against that parent. The generated Git counts below and in AI_CONTEXT.md describe the inputs before staging. Check the live status and resolve the checkpoint ID even if later commits exist.

```bash
git log -1 --format='%H %s' --fixed-strings --grep='Complete Phase 3 and permanent multi-AI project memory system' main
git status -sb -uall
git remote
```

A separate SQLite backup from 15:50:56 UTC passed integrity, foreign key and full logical comparison checks. Keep it local under the ignored backup directory. No remote was configured or push authorized. Review the older commit's personal author metadata and machine-specific startup path before sharing any history. The new commit uses a project-only identity. The [work log](PROGRESS.md) records the checks and the earlier memory changes.

Read [the guide](docs/AI_HANDOVER_GUIDE.md), [latest work log](PROGRESS.md) and [recorded checks](docs/TEST_REPORT.md). Compare actual Git changes with [the review list](docs/CHECKPOINT_FILES.txt), inspect the relevant implementation, review migration head and confirm there is no other writer. The memory scripts only refresh reviewed summaries and the marked snapshot. No new database migration or business code change was needed.

**Exact next task, only after approval** — Audit the existing local evidence for both published Himalayas roles and the two pilot feeds, Himalayas and We Work Remotely. For each, document employer, official application destination, evidence for collection, storage, reuse, republication and commercial rights or unresolved gaps. The existing robots references are insufficient. Keep this first step read-only. External requests, edits to grants or release state, schedules and automatic publication need separate scope. See [TASKS.md](TASKS.md).

<!-- snapshot:start -->
Git at export · main · base `cc60fea3a4fe` · 0 staged · 35 modified · 76 untracked · 0 changed paths withheld. Recheck Git before editing.

Local migration head `c0326b7d3aa1`. Full reviewed paths are in [AI_CONTEXT.md](AI_CONTEXT.md).
<!-- snapshot:end -->
