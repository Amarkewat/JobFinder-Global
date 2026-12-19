# Deployment boundary and proposed cloud design

## Current checkout

The application is for one trusted Mac. No deployment job, cloud sync, active payment implementation or configured Git remote was found. Account-level billing and provider settings were not queried. The GitHub workflow named Phase 1 checks is a local source definition for tests on pushes, pull requests or manual dispatch. It does not publish a site. Keep both ports private. The local UI and workers are unavailable when the Mac is off.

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
