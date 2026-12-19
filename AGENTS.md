# JobFinder Global contributor guide

- Work from this root. Inspect Git status and the relevant files first. Preserve concurrent changes and ask before destructive actions. The original dependency pins are in requirements.txt.
- Use Python 3.12 via .venv/bin/python, Node 22 and the lockfile in frontend. Read frontend/AGENTS.md for framework conventions. Reuse the existing Next.js process for /admin.
- Keep local services on loopback. No billing, deployment, third-party requests, scheduling or messages without explicit scope. Never commit credentials, environment overrides, database files, backups or private source material.
- Use real, permissioned records only. Tests must use isolated temporary SQLite files. Never write test listings to the workspace database. Follow docs/SECURITY.md for URL and grant checks.
- Keep publication rules in the backend. Use the shared eligibility predicate for both lists and details. Job edits invalidate prior verification. No automatic publication in Phase 1.
- Model changes need a reviewed Alembic revision with indexes, constraints and a reversible migration tested against a disposable database. Do not downgrade live data. Take a backup before migrating existing records.
- Run ./scripts/test.sh after changes, ./scripts/migrate.sh check after schema changes and tests/browser_smoke.py with the project Python after rebuilding the web workflow. Add focused tests and update the API guide and docs/PROGRESS.md when behavior changes.
- Document proposed extensions in PROJECT_ROADMAP.md. Wait for approval before starting Phase 2.
