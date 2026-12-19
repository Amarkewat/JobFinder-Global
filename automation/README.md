# Automation boundary

The local scheduler now runs under `backend/app/automation`. The [automation guide](../docs/AUTOMATION.md) describes dispatch and the emergency stop. No schedules were registered at the Phase 3 handover. For future extensions consider source scope, a cursor and an idempotency key. Recheck current blocks and permissions on every attempt. Apply per-source rate limits and bounded retries, record terminal outcomes in scan history and route extracted vacancies to review. Keep publication, sync, marketing and alerts separate and off by default.
