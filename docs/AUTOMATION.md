# Local automation guide

Current state is recorded in [status](../PROJECT_STATUS.md). A scheduler loop starts with FastAPI. Dispatch depends on settings and enabled tasks. The workspace has no saved schedules, automation is off and automatic publishing is off. Manual publication is a separate switch. An operator-triggered scanner request can still perform network I/O. Never use it as a startup check.

| Task type | Scope and dependency |
|---|---|
| company_discovery | Approved dataset under data/ or existing extracted employers. Keep cursor, mapping and provenance. |
| website_verify | Candidate and unreachable employer sites in bounded batches. Website evidence is separate from job rights. |
| career_discovery | Verified employer websites, career and feed candidates, saved disabled for review. |
| source_scan, incremental_refresh | An enabled, approved, unblocked source with a permitted method and collection and storage scope. Use the configured target. |
| source_validate | Health observations only. Restricted sources stay link-only. |
| job_verify | Assess pending records and authorized destinations. Uncertain results stay pending. |
| publish | Only positive recent automated assessments satisfying evidence, freshness, grant and emergency-stop checks. Manual queue decisions remain distinct. |
| expiry_check | Recheck verified, queued and published roles. Confirmed removals and rights withdrawal are audited. Ambiguous outages are retried. |
| backup | Verified local SQLite online backup. Keep owner-only files outside Git. |

The scheduler uses persisted task and execution tables, bounded batches, attempt counts, exponential backoff and due timestamps. Missed work runs on the next eligible cycle. Exhausted retries require review. On restart interrupted executions are logged, stale tasks reset and interrupted scans pause. Limits are four HTTP workers and one browser worker. The resource monitor reports peak process memory. Use one build or benchmark at a time.

Admin → Automation displays activity, retries and the emergency stop. The stop turns off scheduler dispatch and automatic publishing, requests cancellation and marks interrupted work. Confirm state and inspect logs before resuming. Never reactivate after a handover without explicit instructions. Publication rollback returns the job to the manual queue. Unpublishing returns it to verified. Neither restores prior content versions.

Read [API operations](API.md), [security](SECURITY.md) and [source evidence](SOURCE_REGISTRY.md) before any authorized activation. No handover script performs a scan, creates schedules or changes settings.
