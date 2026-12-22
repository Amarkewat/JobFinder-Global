# JobFinder Global

## All India recruitment expansion · 22 December 2026

Use `./start.sh` from the project root. Open [India government jobs](http://localhost:3000/government-jobs?country=IN), [recruitment operations](http://localhost:3000/admin/government) or [domain review](http://localhost:3000/admin/blocks). See [source grants and limitations](docs/GOVERNMENT_RECRUITMENT.md). Government polling is currently on hold. Verified local submissions use the running private queue.

## Government recruitment · 22 December 2026

Open [Indian government jobs](http://localhost:3000/government-jobs?country=IN) or [Government recruitment](http://localhost:3000/admin/government). See [the private recruitment guide](docs/GOVERNMENT_RECRUITMENT.md) for PDF imports, grants, schedule constraints and deadlines. No public deployment.

When switching editors, follow [AGENTS.md](AGENTS.md) and the [AI handover guide](docs/AI_HANDOVER_GUIDE.md) first. The Phase 3.1H checkpoint and later local roadmap changes share this checkout. Use this checkout for existing records. Git excludes local data and backups.

On the existing installation, verify the migration head with `./scripts/project-status.sh`. Run `./start.sh` and open [JobFinder](http://localhost:3000/). Stop both services with `./stop.sh`. See [local startup and VS Code tasks](docs/STARTUP.md) for setup, checks and troubleshooting.

See [the project guide](PROJECT_MASTER.md), [current snapshot](PROJECT_STATUS.md), [handover](HANDOVER.md) and [test report](docs/TEST_REPORT.md) for Phase 3. Startup applies reviewed migrations. Back up an existing database before starting after schema changes.

[Automation](http://localhost:3000/admin/automation) controls the private feed queue. Its state persists across service restarts. Read the [schedule rules and USAJOBS setup](docs/AUTOMATION.md) before enabling new sources.

## Current local application · Phase 3

JobFinder Global is a local vacancy directory with an operator-reviewed publishing workflow. It uses Next.js App Router, TypeScript, Tailwind CSS, FastAPI, Pydantic, SQLAlchemy, Alembic and SQLite. A fresh database starts with **no companies or job listings**. The current workspace already contains data. Discovery, scanning, verification, FTS5, audit and local controls are implemented. Add only real, authorized records.

| Service | Address |
| --- | --- |
| Job search | [localhost:3000](http://localhost:3000) |
| My career | [localhost:3000/account](http://localhost:3000/account) |
| Reviewed guides | [localhost:3000/guides](http://localhost:3000/guides) |
| Local admin | [localhost:3000/admin](http://localhost:3000/admin) |
| Companies | [localhost:3000/companies](http://localhost:3000/companies) |
| Website review | [localhost:3000/admin/website-review](http://localhost:3000/admin/website-review) |
| Backend | [127.0.0.1:8000](http://127.0.0.1:8000) |
| OpenAPI explorer | [127.0.0.1:8000/docs](http://127.0.0.1:8000/docs) |
| Health | [127.0.0.1:8000/health](http://127.0.0.1:8000/health) |

The API root is a service origin. Use the documentation or health path to check it.

### Foreground development

From the repository root with Python 3.12 and Node.js 22, run the following for a fresh installation. The existing Mac workspace is already installed and migrated.

```bash
./scripts/setup.sh
./scripts/dev.sh
```

Use Ctrl+C to stop foreground development. Choose one launcher at a time. The background launcher tracks its own processes. The foreground launcher only manages the processes it starts.

### First publication

Use [local admin](http://localhost:3000/admin) to register the employer and source. Confirm identity, application destination and permissions for collection, storage, reuse and republication before enabling any source. Review commercial rights separately. Add the actual job, inspect it in Verification queue, verify it and move it to Publishing queue. Publish and check the public result. See the [operator walkthrough](admin-dashboard/README.md) for details.

Search supports keywords, company names, locations, country codes and five category views. International means outside India. Bookmarks stay in this browser, up to 50. Contact goes to the local inbox. Pricing links to the local simulator. Collection and publishing automation default off. No payment, cloud, external messaging or account service runs.

### Maintenance

Use the migration check for routine inspection. Initialization can apply schema changes. Back up the existing database before an approved migration.

```bash
./scripts/init-db.sh
./scripts/migrate.sh check
./scripts/test.sh
./scripts/backup.sh
```

Data and backups live under the ignored `data/` directory. Read [Security](docs/SECURITY.md) before adding integrations. Keep both services on loopback. Local admin has no account authentication.

### Project guides

- [Architecture and schema](docs/ARCHITECTURE.md)
- [API reference](docs/API.md)
- [Development and verification](docs/DEVELOPMENT.md)
- [Phase 1 progress and results](docs/PROGRESS.md)
- [Roadmap](PROJECT_ROADMAP.md), [feature inventory](docs/FEATURE_INVENTORY.md) and [business model](docs/BUSINESS_MODEL.md)
- [Source register](docs/SOURCE_REGISTRY.md), [automation](docs/AUTOMATION.md) and [deployment](docs/DEPLOYMENT.md)
- [Tasks](TASKS.md), [known issues](KNOWN_ISSUES.md), [progress](PROGRESS.md) and [portable context](AI_CONTEXT.md)
- [Contributor instructions](AGENTS.md)

See [member account setup, operator role and local services](docs/LOCAL_ROADMAP.md). Never forward these local ports.
