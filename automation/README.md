# Automation boundary

No schedules are registered. Future tasks should take a source ID, cursor and idempotency key. Recheck current blocks and permissions on every attempt. Apply per-source rate limits and bounded retries, record terminal outcomes in scan history and route extracted vacancies to review. Keep publication, sync, marketing and alerts separate and off by default.
