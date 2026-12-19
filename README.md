# JobFinder Global

Run `./start.sh` and open [JobFinder](http://localhost:3000/). Stop both services with `./stop.sh`. See [local startup and VS Code tasks](docs/STARTUP.md) for setup, checks and troubleshooting.

## Phase 1 · Local foundation

JobFinder Global is a local vacancy directory with an operator-reviewed publishing workflow. It uses Next.js App Router, TypeScript, Tailwind CSS, FastAPI, Pydantic, SQLAlchemy, Alembic and SQLite. It starts with **no companies or job listings**. Add only real, authorized records.

| Service | Address |
| --- | --- |
| Job search | [localhost:3000](http://localhost:3000) |
| Local admin | [localhost:3000/admin](http://localhost:3000/admin) |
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

Use [local admin](http://localhost:3000/admin) to create a company and enabled source. Document permissions for third-party collection and reuse. Add the actual job, inspect it in Verification queue, verify it and move it to Publishing queue. Publish and check the public result. See the [operator walkthrough](admin-dashboard/README.md) for details.

Search supports keywords, company names, locations, country codes and five category views. International means outside India. Bookmarks stay in this browser, up to 50. Contact goes to the local inbox. Pricing describes future plans. No crawler, payment, cloud, external messaging or account service runs.

### Maintenance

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
- [Future phases](PROJECT_ROADMAP.md)
- [Contributor instructions](AGENTS.md)
