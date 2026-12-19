# Architecture

## Runtime and boundaries

```text
Browser on localhost:3000
    ├─ Public pages → Next.js server components ─────────────┐
    └─ Admin, contact and bookmarks → same-origin API proxy ├─ FastAPI on 127.0.0.1:8000
                                                           └─ SQLAlchemy → local SQLite
```

Next.js renders public data without a persistent response cache. Client components handle form submissions, bookmarks, theme and local administration. The browser holds at most 50 saved job IDs and a theme preference. The public API filters those IDs against the same visibility policy as normal search. Next serves its own fonts, icons and SVG. UI and administration share a process to reduce memory use. No background worker or external database is necessary.

| Directory | Responsibility |
| --- | --- |
| frontend/src/app | Public routes, navigation shell, admin route and themes |
| frontend/src/components | Search, cards, bookmark actions, editor, module registry and admin views |
| frontend/src/lib | Typed request client, parameter normalization and category paths |
| backend/app | FastAPI routers, database session, SQLAlchemy tables, Pydantic inputs and policy functions |
| backend/migrations | Reviewed Alembic schema and deployment environment |
| admin-dashboard | Local operator procedure for the shared Next.js dashboard |
| local-engine | Future discovery, extraction and review interfaces without transport |
| automation, firebase | Reserved boundaries for later scheduling and public synchronization |
| config, data | Configuration notes and ignored runtime data |
| scripts, tests, .github/workflows | Operations, verification and CI |

## SQLite schema

Revision `0d6f3485b22e` creates ten application tables and Alembic manages its version table. Each application table uses an integer primary key. All records except settings include a UTC creation timestamp. Stored datetimes use UTC without a suffix. Dates are inclusive through the end of the UTC day.

| Table | Fields and constraints |
| --- | --- |
| companies | Unique case-insensitive name, unique website, description, indexed two-letter country and checked sector |
| sources | Unique name and URL, indexed kind and normalized host, enabled flag |
| permissions | Unique source foreign key, collection and reuse flags, evidence URL, notes and optional expiry |
| career_sites | Company and source foreign keys, unique URL, indexed host, enabled preference |
| blocked_websites | Unique normalized host and reason, including subdomain matching |
| jobs | Indexed company and source foreign keys, title, location, country, work mode, employment type, fresher flag, description, unique application URL, application host, deadline, state and verification/publication timestamps |
| publishing_queue | Unique job foreign key and enqueue time, one row per queued job |
| scans | Source foreign key, checked outcome, nonnegative count, notes and composite source/time index |
| settings | Singleton ID 1, publishing flag and page size checked between 1 and 50. Defaults enabled and 12 |
| messages | Local contact email, message body and submission timestamp |

Jobs have composite state/publication and country/work-mode indexes plus title, deadline, application host and fresher indexes. Exact URLs prevent repeat imports of identical application links. Different URLs for the same vacancy require later duplicate detection. SQLite foreign keys are enabled on connection. The API rejects removal of referenced records. Database cascades cover queue membership and source permissions. Jobs use archival so old bookmarks cannot point at reused vacancy IDs.

## Publication workflow

```text
pending → verified → queued → published → archived
   └──────── review failure ─→ rejected → pending
```

A pending job requires manual confirmation. Verification, enqueue and publication recheck the deadline, source activation, permission rules and blocked hosts. Publication also checks the settings switch. One transaction updates the state and queue membership. Reject, reopen, archive or an edit removes any applicable queue entry. Editing a job resets review timestamps.

Visibility is evaluated on reads. Disabling a source, revoking required rights, blocking a host or passing the deadline suppresses a published record. Restoring eligibility may make it visible again. Archive it to keep it offline. Admin totals distinguish stored vacancies from visible openings. Government and private filters use the employer sector. International uses the job country outside IN.

## Scaling path

Phase 1 uses one Uvicorn process, a small connection pool, bounded pages and two Next.js build workers. Leading-wildcard search remains suitable for a pilot. Profile representative volumes before adding full-text search, cursor pagination, a job worker or a hosted database. Keep authorization and review decisions independent of connector implementations.
