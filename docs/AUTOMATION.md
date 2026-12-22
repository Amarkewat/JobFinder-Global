# Local automation guide

## All India recruitment expansion · 22 December 2026

No Indian website subscription is currently enrolled. Income Tax and PIB have isolated scheduled regression coverage and a one-day minimum interval if later activated. Their robots checks failed on the destination. The live queue accepts confirmed local entries, monitors the existing Goa inbox and rechecks expiry every minute during operation. The [dashboard](http://localhost:3000/admin/government) distinguishes eligible schedules, manual grants, inactive candidates and PDF progress. Its PDF counters are relative to worker startup.

## Government recruitment · 22 December 2026

The existing private worker drains up to three due reviews and checks the [local PDF inbox](GOVERNMENT_RECRUITMENT.md) every five minutes when running. No additional daemon or unrestricted crawler. Approved remote adapters use the existing rate floors, retry and stop controls. RSS is covered by isolated tests, with no live Indian network enrollment. The Swedish route respects application-host blocks.

Current state is recorded in [status](../PROJECT_STATUS.md). A scheduler loop starts with FastAPI. Dispatch depends on settings and enabled tasks. Private schedules operate independently of general automation and automatic publishing, which remain off. See the Phase 3.1G instructions below. Manual publication is a separate switch. An operator-triggered scanner request can still perform network I/O. Never use it as a startup check.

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

## Phase 3.1G private scans

Use `./start.sh` and [Admin → Automation](http://localhost:3000/admin/automation). The FastAPI lifespan owns a single advisory lock by database path. The launcher waits for a live scheduler. `./stop.sh` stops only the two managed processes and cancels the in-process worker. No launch agent, cloud queue, or second Next.js instance is needed. The persisted private mode survives restart. Keep the Mac awake and connected for scheduled runs. Sleep or downtime produces at most one catch-up scan per overdue feed, respecting the saved cooldown.

- **Start Automation** enables only the reviewed private queue. **Pause** interrupts the current feed and retains queued work. **Resume** rechecks rights and runs overdue feeds. **Stop Automation** leaves schedules saved and requires Start. **Scan All Eligible Sources** advances eligible work to the next safe time. It cannot bypass a provider cooldown, a suspension, an emergency or a missing grant.
- **Emergency Stop** disables both schedulers and automatic publishing, and cancels active work. Clearing the stop leaves private scanning stopped. The general task switch controls a separate queue that can include commercial tasks. Keep it disabled for private use.
- A five-second dispatch cycle shares the HTTP pool and memory guard. One private request chain at a time checks robots, then reads one bounded current JSON window. Inputs use exact HTTPS URLs, pinned public DNS, block rules, size limits and the lower of two requests per minute and the stored grant. No browser fallback. Each successful batch advances its source clock. Unchanged canonical links skip reinsertion. Existing holds, publication states and original posting and discovery dates survive duplicates. A truncated feed is never evidence of closure.
- Recoverable failures back off from the provider minimum up to eight times that duration. Retry-After can extend the deadline and applies across feeds on the same host. Access denial suspends the grant. Review changed evidence and any suspended endpoint before explicitly replacing its grant. Editing intervals or restarting cannot clear it. Expiry runs once per minute while active and is also enforced on every read.
- Local schedule rows are separate from general tasks. The API exposes the scan job, attempts, outcomes, deduplication totals and eligibility. The dashboard refreshes every five seconds. Timestamps are stored in UTC. Calendar-day filters use the backend machine’s local midnight. The homepage refreshes the latest six visible jobs every 15 seconds while visible and on returning to the tab. Search is available at transaction commit.
- Enrollment is an operator action on a reviewed, migrated database. The original four approved sources must already exist with valid local permissions. Preview with `.venv/bin/python -m scripts.local_feeds`. With fresh approval and a verified backup, `--apply` also adds the three country searches and audits Phase 3.1F private API rows. This workspace is already enrolled. Never replay setup on startup.
- For optional USAJOBS, register at [OPM](https://developer.usajobs.gov/guides/authentication), stop private scanning in the dashboard and run `./scripts/configure-usajobs.sh` from the root. The two hidden prompts populate `USAJOBS_USER_AGENT` (registered email) and `USAJOBS_API_KEY` for this launch only. The script enrolls the reviewed, disabled Search source and restarts managed services. Use Start Automation after checking status. For future starts supply the variables again through a secure shell or rerun the helper. The backend never returns values to the dashboard. No paid API, public grant or live USAJOBS test is implied.

The first result window can miss high-volume or short-lived postings. All feeds use broad industry coverage, with no personal eligibility defaults. A valid board link and eligible feed record establish private source-level verification. They do not establish employer endorsement, link uptime or permission to release publicly.

## Phase 3.1H

After local setup, pause private automation in Admin → Automation. Preview the reviewed catalog from the project root using `.venv/bin/python -m scripts.expand_feeds`. This sends robots requests only. To install missing reviewed schedules use `.venv/bin/python -m scripts.expand_feeds --apply`. Resume once and leave the managed backend running. The current workspace has already been enrolled. Do not override suspended schedules. Check the registry, verify current terms and document approval before changing any existing grant.

A single worker shares a five-minute robots cache with path checks, respects per-host pacing, uses bounded provider-specific pages, stops on an entirely known page, and writes scan history. The schedule minimum, retry delay, grant digest and availability status are independent of the public publishing controls. Source review and scan history lists recent results and additional detected endpoints. Unregistered endpoints receive no network requests or inferred permission. See [source evidence](SOURCE_REGISTRY.md).

## Rechecking a network hold

Unresolved DNS stops the current request and schedules a bounded backoff. A private, mixed or otherwise unsafe answer, denied robots policy, revoked grant or unexpected destination still fails closed. Historical failures remain visible after recovery. Do not reset permission hashes or shorten cooldowns.

After reviewing a held provider's current rights and the specific failure, pause private automation. Run `.venv/bin/python -m scripts.review_schedules SOURCE_ID` with the reviewed numeric IDs separated by spaces. This validates failed scan history and uses the guarded client to recheck the host and robots policy without requesting vacancies. Use the same command with `--apply` only for reviewed transport holds and resume the queue. It cannot override a disabled source, changed permission digest, revoked grant, host block, emergency stop or failed current robots check. A subsequent real scan must succeed to clear the retry count.
