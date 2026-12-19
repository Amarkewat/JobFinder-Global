# JobFinder Global · Canonical project specification

<!-- ai:vision -->
Build a commercial job discovery and career assistance service. Begin with India and expand worldwide through genuine vacancies, permissioned data, factual summaries and clear application destinations.

The solo founder develops locally on a MacBook Air M2 with 8 GB of memory. A public hosted service and a commercial offering are future objectives. The local installation has no public hosting requirement. [Current status](PROJECT_STATUS.md) records measured results. [The feature inventory](docs/FEATURE_INVENTORY.md) classifies all 144 requirements. [Roadmap](PROJECT_ROADMAP.md) controls sequencing and [business model](docs/BUSINESS_MODEL.md) defines proposed plans.

## Product and data contracts

1. Accept licensed public and government datasets, permitted company directories and operator imports. Preserve entity identity, provenance, rights and timestamps. The first target is 10,000 distinct Indian companies. Prioritize Mumbai, Navi Mumbai, Thane, Pune, Bengaluru, Hyderabad, Chennai, Delhi NCR, Ahmedabad, Surat, Kolkata, Nagpur and Nashik. Support all 28 states and eight union territories. Do not infer worldwide coverage from a country field.
2. Confirm employer identity and domain before finding career pages. Treat an official-looking link, ATS board, sitemap or structured posting as a candidate. Prefer official employer and government recruitment sources. Use authorized APIs, RSS, Atom and permitted third-party, fresher, international and remote job boards. Restricted sources stay link-only.
3. Record collection, storage, reuse, republication and commercial rights separately. Enforce permission, host blocks, DNS pinning, TLS, redirects, rate and size limits. Do not bypass restrictions. No speculative employer, salary, license, link or test result.
4. Normalize facts and preserve references. Deduplicate by application destination, requisition and supporting signals. Recheck employer, eligibility, freshness, deadlines, scam indicators and rights. Review uncertainties manually. Use original factual summaries and clear attribution. Never copy unlicensed source prose.
5. Keep verification and publication separate. Enforce eligibility in backend list and detail queries. Approval can be withdrawn. Job edits reset review. Track expiry, rollback and history. Default to manual approval. The automated path needs independent evidence and explicit authorization.
6. Serve responsive search, job and company details, bookmarks, application links, local administration and accessible light and dark themes. Future candidate, employer, editorial, commercial and hosted services follow the roadmap and founder approvals.

## Runtime and code map

<!-- ai:architecture -->
Next.js App Router with React, TypeScript and Tailwind serves public and admin pages. FastAPI, SQLAlchemy, Alembic and SQLite FTS5 handle policy, data and search. Both services use loopback.

| Responsibility | Primary paths |
|---|---|
| Public pages and shared admin | frontend/src/app, frontend/src/components/admin, frontend/src/lib/data.ts, frontend/src/proxy.ts, frontend/next.config.ts |
| Theme | frontend/src/components/theme-provider.tsx, layout.tsx and header.tsx |
| Services | start.sh, stop.sh, scripts/services.py and .vscode/tasks.json |
| Data and policy | backend/app/main.py, database.py, models.py, schemas.py, public.py, admin.py, review.py, safety.py and routers/ |
| Collection | backend/app/discovery/, data/candidate_sources.py, scanner/, ats/, extraction/, net.py |
| Local scheduling | backend/app/automation/scheduler.py and routers/automation.py |
| Operations | backend/migrations/, scripts/india_directory.py, scripts/source_health.py, scripts/benchmark_search.py and tests/ |

The root admin-dashboard, automation, firebase and local-engine directories contain historical notes or future interfaces. Active features live under frontend and backend. [Architecture](docs/ARCHITECTURE.md), [database](docs/DATABASE.md), [API](docs/API.md), [security](docs/SECURITY.md), [source registry](docs/SOURCE_REGISTRY.md), [automation](docs/AUTOMATION.md) and [deployment](docs/DEPLOYMENT.md) specify operational boundaries.

## Memory ownership

Read [AGENTS.md](AGENTS.md) first. Use [HANDOVER.md](HANDOVER.md) for the immediate restart point, [TASKS.md](TASKS.md) for priority and approval, [KNOWN_ISSUES.md](KNOWN_ISSUES.md) for risks and [PROGRESS.md](PROGRESS.md) for checkpoints. Use [history](docs/PROJECT_HISTORY.md), [decisions](docs/DECISIONS.md), [test evidence](docs/TEST_REPORT.md) and [operator guide](docs/AI_HANDOVER_GUIDE.md) when changing tools. AI_CONTEXT.md is a reviewed summary. Current code, live checks and the founder's latest authorization determine what can actually run.
