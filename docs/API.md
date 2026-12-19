# Local API

Use [Swagger UI](http://127.0.0.1:8000/docs) for request schemas or [OpenAPI JSON](http://127.0.0.1:8000/openapi.json) for tooling. The backend exposes 48 method/path combinations across 28 paths, including the service index and health endpoint. The generated documentation routes are additional.

## Conventions

- Send JSON for POST and PUT, including `{}` for job actions. PUT replaces all editable fields. Send real JSON booleans and numbers. Unknown fields fail validation.
- Positive IDs fit the JavaScript safe integer range. Job and company country codes use two letters. Calendar dates use YYYY-MM-DD. Omit optional dates or send null. Timestamps use UTC.
- Collections use `page` starting at 1 and `size` from 1 to 100. Omitting size uses the configured default, initially 12. Results have `items`, `page`, `size` and `total`. Empty lists are successful. Invalid limits return 422.
- Creates return 201, deletes return 204 and successful reads and edits return 200. Failures use an error object with code, message and a fields array. A 403 indicates local access restrictions, 404 an absent or unavailable record, 409 a conflict, 415 a non-JSON write, 422 invalid input and 503 a database failure.
- Clients use the same origin via Next.js rewrites for `/api/v1/*` and `/api/health`. Both [the frontend health check](http://localhost:3000/api/health) and [its shorter alias](http://localhost:3000/health) forward to [FastAPI readiness](http://127.0.0.1:8000/health). The [admin health page](http://localhost:3000/admin/health) displays the result.

## Public routes

| Method | Path | Result |
| --- | --- | --- |
| GET | / | Service, version and navigation paths |
| GET | /health | Readiness, database status, Alembic revision and automation state |
| GET | /api/v1/jobs | Currently visible jobs in descending publication order |
| GET | /api/v1/jobs/{job_id} | Visible listing, employer and official application URL |
| GET | /api/v1/companies | Company directory sorted by name, optional q |
| GET | /api/v1/companies/{company_id} | Profile, website, sector and description |
| POST | /api/v1/contact | Store email and message in the local inbox |

Job search accepts `q` for title, employer or description, `location` for location text or exact country code, plus `company_id`, up to 50 repeated `ids` and one `category` from government, private, remote, fresher or international. Filters combine. SQL wildcard characters in text are treated literally.

```bash
curl -fsS http://127.0.0.1:8000/health
curl -fsS 'http://127.0.0.1:8000/api/v1/jobs?category=remote&location=IN&page=1&size=10'
curl -fsS http://127.0.0.1:8000/api/v1/admin/stats
```

## Administration

All paths below are relative to `/api/v1/admin`. On each row, collection methods operate on the resource path. Item methods append `/{key}`. Use the key from the record's id.

| Resource | Collection | Item | Editable data |
| --- | --- | --- | --- |
| /companies | GET, POST | GET, PUT, DELETE | name, sector, country, website, description |
| /sources | GET, POST | GET, PUT, DELETE | name, kind, url, enabled |
| /permissions | GET, POST | GET, PUT, DELETE | source_id, collection_allowed, reuse_allowed, evidence_url, notes, expires_on |
| /career-sites | GET, POST | GET, PUT, DELETE | company_id, source_id, url, enabled |
| /blocks | GET, POST | GET, PUT, DELETE | host, reason. DELETE unblocks the domain |
| /scans | GET, POST | GET | source_id, result, found, notes. Append-only operator log |
| /messages | GET | GET, DELETE | Submitted by the public contact form |
| /jobs | GET, POST | GET, PUT | company_id, source_id, title, location, country, work_mode, employment_type, is_fresher, description, apply_url, deadline |

Search admin lists with q by company or source name, permission notes, career URL, blocked host, contact email or job title. Scans do not have text filtering. The jobs list takes an optional state. Create and edit always enter pending review. Remove a vacancy from service with archive.

| Method | Path | Purpose |
| --- | --- | --- |
| GET | /sources/{key}/policy | Enabled, blocked, documented and automation flags |
| POST | /jobs/{key}/{action} | verify, reject, enqueue, publish, archive or reopen |
| GET | /publishing-queue | Paginated oldest-first entries containing job and queued_at |
| GET | /stats | Counts of companies, vacancies, sources, career sites, blocks, scans, pending jobs, queued jobs, visible jobs and messages |
| GET, PUT | /settings | Read or replace publishing_enabled and page_size |

Source kinds are official, third_party, ats, rss and api. Linked sources cannot switch URL or kind. Career URLs must match the exact source host. A permission cannot move between sources. Collection and reuse must both be documented and current for any non-official source to pass verification. Approval of a manual official listing does not authorize automated access.

A job proceeds from pending through verify, enqueue and publish. Reject returns pending, verified or queued roles to a rejected state. Archive accepts any nonarchived role. Reopen returns a nonpending role to pending. A state conflict or failed eligibility check returns 409 without changing the queue.
