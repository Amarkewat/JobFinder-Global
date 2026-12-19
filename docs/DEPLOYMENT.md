# Deployment boundary and proposed cloud design

## Current checkout

The runtime executes strictly on one trusted Mac (`127.0.0.1:8000` backend and `localhost:3000` frontend). Checkpoint `d6a381a76fa79adc8f35065e14dbed8e7f809947` is synchronized on `main` with the private GitHub repository `https://github.com/Amarkewat/JobFinder-Global.git` (`0` ahead / `0` behind). An unrelated local application (`KEWAT AI VIDEO ANALYZER PRO`, Python 3.13) binds `127.0.0.1:8765` with zero conflict. No cloud deployment job, Firebase provisioning, or live payment implementation exists in this checkout, and external account/billing states were not queried. The GitHub Actions workflow `.github/workflows/ci.yml` defines read-only local-dependency CI tests on pushes, pull requests, and manual dispatch; it does not deploy or publish any site. Keep `data/`, `.env`, backups, logs, and credentials excluded from Git and keep services restricted to loopback.

## Proposed topology after approval

| Owner | Responsibility |
|---|---|
| Local Mac | Company and website discovery, collection, SQLite, evidence review, queue, automation workers and verified backups. |
| GitHub | Source, documentation, history, tests and reviewed release workflows. Exclude local data, credentials, contact messages and backups. |
| Firebase | Authentication, cloud database, user profiles, entitlement state and minimal public job projection. |
| Google Cloud | Public web hosting, secure backend services, production APIs, payment verification, secrets and observability. |

Use stable record IDs and monotonically ordered changes. A proposed transactional outbox would capture only eligible public fields and withdrawal tombstones. Sync incrementally in bounded, replayable batches, acknowledge durable writes, retain the cursor after success, reconcile counts and alert on lag. Filter expired or withdrawn items in the hosted API even during local downtime. Do not mirror operator data, raw pages, contact records or permission notes.

The hosted site should serve the last safe synchronized state while the Mac is off. Local discovery, scans and local sync wait until it returns. Report sync age and stop serving stale records according to an approved freshness policy. Daily data changes should only update the projection. Deploy software when code or configuration changes.

Phase 5 must establish identity, access separation and privacy boundaries before Phase 6. Test with emulators, staged datasets and reversible changes. Validate withdrawal latency, backup restoration, incident response and cost ceilings before requesting cloud authorization. No provisioning, account access, deployment or billing takes place during handover.
