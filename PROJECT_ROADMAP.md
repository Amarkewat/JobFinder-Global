# JobFinder Global roadmap

## Phase 1 · Local foundation

Implemented local discovery, company and vacancy management, source controls, manual verification and publishing, local history, settings, an inbox, backups and test automation. All later milestones below are proposals. No candidate sources, jobs, paid services or cloud projects have been activated.

## Phase 2 · Permissioned discovery pilot

1. Design a source register for **55+ initial job source candidates**. Track owner, country, allowed hosts and paths, intended operations, attribution, grant evidence, expiry and withdrawal. Candidate status grants no access.
2. Review an initial small set of official employer sites and one authorized RSS or API feed. Document commercial reuse separately from collection. Store written scope and retain the operator approval history.
3. Build one local connector using bounded responses, a pinned network transport and per-host limits. Test with saved fixtures and a controlled local service before an approved live pilot. Keep third-party recruitment website scanning disabled until provenance, permission and SSRF tests pass.
4. Add an official career website scanner, permissioned third-party recruitment scanner and ATS integrations behind the same controls. Support RSS and authorized APIs first. Respect access restrictions and rate limits.
5. Implement automatic job extraction into drafts with raw-source provenance, official application verification, duplicate detection using canonical IDs and URLs, and expired job detection using deadlines and authorized rechecks.

**Pilot acceptance** requires a repeat import with no duplicate drafts, a demonstrated permission revocation, no private-network access, bounded memory on the 8 GB Mac and a human-reviewable source trail. Keep publication manual.

## Phase 3 · Coverage and editorial operations

- Build incremental, resumable discovery toward **10,000+ Indian companies**. Validate employer identity, canonical domain and career host separately. Measure active, permissioned coverage and stale records.
- Expand worldwide company discovery by country with localized locations, languages, dates, attribution rules and region-specific approvals.
- Add automatic original job summary generation with factual comparisons, source links, rights checks and review. Pilot automatic publishing only for explicitly authorized sources after accuracy and withdrawal monitoring. Maintain manual override, a global pause and rollback.
- Establish a central super admin control center with role-based access, audit logs, consent controls, moderation, source budgets and health monitoring.

## Phase 4 · Hosted operations and identity

- Develop local SQLite to Firebase synchronization in an emulator with stable IDs, idempotent events, revocation tombstones and reconciliation. Publish a minimal public projection.
- Isolate public and admin APIs. Add Google authentication, least-privilege roles, secure sessions, retention controls and rate limiting.
- Extend GitHub CI/CD from local checks to reviewed staging and deployment jobs. Consider Google Cloud deployment after separate approval of account access, resource costs, backups, incident response and rollback. Keep billing disabled until explicitly authorized.

## Phase 5 · Candidate tools and subscriptions

- Add a private application tracker and opt-in Telegram and email alerts with unsubscribe and delivery limits.
- Pilot an AI resume builder, ATS analyzer and AI job matching with consent, deletion controls, explainable suggestions and evaluation of errors.
- Plan a 24-hour premium trial, ₹200 monthly Premium and ₹499 monthly Premium Pro. Use Razorpay test mode first. Verify payment events, entitlement expiry, refunds and cancellation handling before any live transaction.

## Phase 6 · Content and distribution

Create a career articles CMS with review and attribution. Extend SEO with canonical URLs, sitemaps and structured data for active vacancies only. Evaluate Google AdSense with privacy and consent controls. Gate marketing automation on opt-in preferences, frequency caps, unsubscribe and audit history.
