# Local development

## Installation

Use macOS ARM64 with Python 3.12, Node.js 22 and npm. The source uses no paid services. The checked workspace already contains a Python virtual environment, installed Node packages and a migrated database. On a fresh clone, run the following at the repository root.

```bash
cd "$HOME/Downloads/JobFinder"
./scripts/setup.sh
```

Setup creates .venv if missing, installs the pinned Python packages, performs a clean npm install from the lockfile and upgrades the schema. Stop dev servers before reinstalling dependencies. The existing Python pins include optional future tooling, but the API starts a scheduler loop with dispatch disabled by default. Playwright rendering is loaded on demand.

Use the default configuration or copy .env.example to an untracked .env when no local override file exists. The backend reads JOBFINDER_DB from that file or the environment. The launcher reads JOBFINDER_API. Default URLs are in the [README](../README.md). The browser origin policy covers localhost and 127.0.0.1 on ports 3000 and 8000. Rebuild the frontend after a deployment API URL change.

## Starting and stopping

| Task | Command |
| --- | --- |
| Start managed services on macOS | `./start.sh` |
| Stop managed services | `./stop.sh` |
| Start both in the foreground | `./scripts/dev.sh` |
| Initialize or upgrade the schema | `./scripts/init-db.sh` |
| API only after initialization | `./scripts/backend.sh` |
| Web only | `./scripts/frontend.sh` |
| Check for schema drift | `./scripts/migrate.sh check` |
| Create a development revision | `./scripts/migrate.sh revision "describe change"` |
| Apply reviewed migrations | `./scripts/migrate.sh upgrade` |
| Create and check an online backup | `./scripts/backup.sh` |
| Test, lint, type-check and build | `./scripts/test.sh` |
| Rebuild the background SVG | `.venv/bin/python scripts/landscape.py` |

Use one launcher. Ctrl+C stops the foreground pair. The background launcher checks its process records before stopping services. See [STARTUP](STARTUP.md) for VS Code tasks and logs. The API runs a single worker without hot reload. Restart after Python edits. Next runs in development mode and updates on frontend edits. The shell scripts disable Next telemetry and default to a 2304 MB Node heap. Production builds use two workers. Avoid multiple simultaneous builds on the 8 GB machine.

## Database maintenance

Back up first. The backup utility uses SQLite's online backup API and writes a new UTC-stamped owner-only file under data/backups. Inspect revisions for generated operations, data-preservation requirements, constraints and indexes. Apply to a copy first. Use Alembic for schema changes. Never remove the database to fix a migration error.

To inspect a backup safely, copy it to a **new** private working file outside tracked paths. Set JOBFINDER_DB to that copy for a separate process before testing migrations. Confirm the revision and integrity and examine expected counts. Keep the original and existing live database intact. Restoring over live records requires explicit approval.

## Verification

```bash
.venv/bin/python -m pytest -q
npm --prefix frontend run lint
npm --prefix frontend run typecheck
npm --prefix frontend run build
.venv/bin/python tests/browser_smoke.py
.venv/bin/python scripts/check_site.py
```

The Python suite creates fresh temporary databases using the real Alembic migration. The optional browser workflow requires Google Chrome, the project Playwright package and a completed production build. It runs two temporary loopback servers against a disposable database. Client API calls are routed to that database to keep fixtures out of the regular development environment. The read-only site check needs the normal local services running and verifies their real proxy and rendered routes.

The GitHub workflow in .github/workflows/ci.yml installs dependencies, checks migrations and runs the core suite for pull requests, main pushes and manual dispatch. It has read-only repository access. There is no deploy job, credential configuration or cloud provisioning. Browser tests remain local.

## Troubleshooting

- Empty homepage with working health means there are no eligible listings. Inspect Job vacancies, Permissions, Blocked websites, Verification queue and Publishing queue.
- An unavailable API panel is distinct from an empty directory. Check the backend process, /health, database path and migrations.
- For a 409, inspect the error message, unique URLs, references, queue state, publication switch and grant validity. A 422 includes field details.
- Jobs disappear at the end of their deadline in UTC. Updated jobs need verification again. Restoring source eligibility may reveal previously published roles.
- If a port is busy, inspect it before starting anything else. Do not terminate unrecognized processes.

## Switching tools

Use [the startup sequence](../AGENTS.md) before edits and the [handover checklist](AI_HANDOVER_GUIDE.md) after meaningful changes. Preserve local data and in-progress work. Use `./scripts/project-status.sh` for read-only Git and database inspection and `./scripts/check-project.sh` for memory and integrity checks. With the existing managed services running, `./scripts/check-project.sh --full` adds migration drift, the main suite, isolated browser testing and live loopback HTTP checks. Run only one build at a time.

Treat official sources, directories, APIs and third-party boards as separate permission scopes. Check actual rights and explicit operator approval before requests, storage or publication. The handover commands never require new source probes.
