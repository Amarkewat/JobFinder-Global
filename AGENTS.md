# JobFinder Global contributor guide

## Before changing anything

1. Work from the existing repository root. Read this file, then [PROJECT_MASTER.md](PROJECT_MASTER.md), [PROJECT_STATUS.md](PROJECT_STATUS.md), [HANDOVER.md](HANDOVER.md), [TASKS.md](TASKS.md) and [KNOWN_ISSUES.md](KNOWN_ISSUES.md) in order. Use the same checkout when changing editors.
2. Inspect `git status -sb -uall`, `git log -5 --oneline`, `git diff`, `git diff --cached` and the relevant untracked paths locally. Avoid displaying private contents. Compare the active implementation to the documents. Check `./scripts/project-status.sh`, migration files, current revision and head before running a launcher that could migrate data.
3. Confirm there is one active writer. Identify the first incomplete task the founder actually approved. Resume it at its last recorded step. If nothing is approved, report the next proposal and wait. Do not rebuild completed phases or duplicate work. Phase 3 is the current product boundary. Phase 3.1E stopped after the controlled pilot. Further acquisition, external contact and later phases await approval.
4. Keep concurrent changes. Never automatically discard, reset, clean, overwrite, stage or stash another editor's work. Ask before destructive operations or a remote push. The handover checklist is in [docs/AI_HANDOVER_GUIDE.md](docs/AI_HANDOVER_GUIDE.md).

## Implementation and safety

- Use Python 3.12 via .venv/bin/python, the original pins in requirements.txt, Node 22 and frontend/package-lock.json. Read frontend/AGENTS.md and the relevant installed Next.js guides before frontend changes. Reuse the single Next.js process for /admin. Run one build at a time on the 8 GB machine.
- Bind local services to loopback. Keep local data, backups, logs, environment overrides, credentials, contact details and private source material out of Git and AI exports. No unauthorized network collection, CAPTCHA or access bypass, copyrighted reproduction or weakening of SSRF controls. Follow [docs/SECURITY.md](docs/SECURITY.md).
- Require separate explicit approval for third-party requests, scheduling, automatic publishing, cloud deployment, billing, paid APIs, live payments and external messages. A roadmap entry, existing record or successful fetch grants no permission.
- Use real, permissioned records only. Never invent companies, vacancies, test evidence or license terms. Tests use isolated temporary SQLite databases. Never insert fixtures into the workspace database.
- Keep employer identity separate from source rights. Publication is enforced in the backend. Use the shared eligibility predicate for listing and detail, invalidate verification after edits and preserve existing functionality.
- Review reversible Alembic revisions, constraints, indexes and compatibility. Back up and verify existing data before migration. Test a disposable copy first. Never downgrade live data.
- Run ./scripts/test.sh after changes, ./scripts/migrate.sh check for schema changes and .venv/bin/python tests/browser_smoke.py after web rebuilds. Add relevant tests. Record what actually ran, including failures and checks skipped. No changes to startup or business behavior are part of memory maintenance.

## Checkpoint after each significant step

Update PROJECT_STATUS.md, HANDOVER.md, TASKS.md, PROGRESS.md, CHANGELOG.md and KNOWN_ISSUES.md together. State any unchanged risks. Record paths, actual tests, schema and migration decisions, blockers, current task, approval limits and the next concrete action. Update docs/DECISIONS.md, the API, feature inventory, technical guides, docs/PROGRESS.md and PROJECT_ROADMAP.md when affected. Never wait until phase end. Review the export summaries and path manifest, then run ./scripts/update-handover.sh and ./scripts/check-project.sh. The scripts do not infer approvals or write test claims. Leave the workspace ready for one next editor.
