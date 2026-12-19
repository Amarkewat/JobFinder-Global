# JobFinder Global roadmap

The founder’s current sequence supersedes the previous grouping recorded in [history](docs/PROJECT_HISTORY.md). A future milestone does not authorize execution. The product is at Phase 3. See [current status](PROJECT_STATUS.md) for evidence and [the backlog](TASKS.md) for the approval gate.

| Phase | State | Scope and exit evidence |
|---|---|---|
| 1 | Implemented locally | Foundation, public and admin UI, local services, theme, permissions, manual workflow and backups. |
| 2 | Implemented locally | Company discovery, imports, 55-source catalog, scanner, ATS and feed adapters, deduplication and local scheduling controls. |
| 3 | Implemented locally | 10,000 GLEIF companies, domain and career checks, verification, FTS5, expiration, audit, control center, disabled automatic release, and GitHub sync (`main` at `d6a381a`, Antigravity handover verified). Live acceptance limits remain. |
| 3.1 | 3.1A audit & 3.1B remediation complete; 3.1C awaiting approval | **3.1A** (`017de55`): read-only audit ([docs/PHASE_3_1_AUDIT.md](docs/PHASE_3_1_AUDIT.md)) and 17-part India-first plan ([docs/PHASE_3_1_PLAN.md](docs/PHASE_3_1_PLAN.md)). **3.1B** (`f3b19c4d2e10`): backup-protected remediation (quarantined `#1, #3, #4`, unpublished live aggregator roles, rejected `#60–64` & quarantined `#53`, revoked/paused `#32/#37/#56`), bounded required/preferred qualification parsing, country/remote classification (`ZZ` fallback removed), HTML fake-vacancy filtering, RSS & manual-gate enforcement, and admin quality controls (`0` published today). **3.1C** (external discovery, website/career verification, ATS collection toward 500/200/20/5,000/1,000 aspirational milestones) awaits explicit approval. |
| 4 | Proposed | Advanced search, canonical public pages, SEO, active vacancy structured data, XML sitemaps and editorial CMS with review and scheduling. |
| 5 | Proposed | Authentication, profiles, administrative roles, least privilege, production API isolation, privacy controls, auditing and account deletion. |
| 6 | Proposed | GitHub collaboration and reviewed CI/CD, Firebase emulator-first incremental sync, public projection and Google Cloud hosting with rollback, monitoring and cost approval. |
| 7 | Proposed | One-time 24-hour trial, ₹200 Premium and ₹499 Premium Pro, server-side entitlements, expiry and configurable quotas. |
| 8 | Proposed | Razorpay test mode, signature validation, idempotent webhooks, renewals, invoices, refunds and payment reconciliation. Live payments require explicit approval. |
| 9 | Proposed | Consent-based resume builder, templates, PDF/DOCX export, ATS analyzer, comparison and keyword guidance. |
| 10 | Proposed | Matching, skill gaps, cover letters, interview preparation, mock interviews and career recommendations. Evaluate accuracy and cost. |
| 11 | Proposed | Opt-in Telegram, email and push, reminders, preferences, delivery limits and unsubscribe. |
| 12 | Proposed | AdSense and marketing, analytics consent, referrals, campaigns, attribution and clearly labeled sponsorships. |
| 13 | Proposed | Commercial launch after quality, security, reliability, data rights, recovery, support and billing reviews. |

Worldwide discovery, employer recruiting services, accessibility, localization and resource management span releases. The employer portal and exact quotas have no approved release date. No task beyond the current phase is active.
