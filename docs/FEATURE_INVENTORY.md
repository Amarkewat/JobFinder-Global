# Feature inventory

The founder’s 144 requirements are indexed below in their original order. Counts refer to capabilities, not activation or live source coverage. See [specification](../PROJECT_MASTER.md), [phase plan](../PROJECT_ROADMAP.md) and [verification](TEST_REPORT.md).

**22 partial** · **51 implemented** · **67 planned** · **4 blocked**

Implemented means a local code path exists. Partial means part of the requested scope or live acceptance is missing. Planned means no working end-to-end path exists. Blocked marks an external dependency or explicit activation gate. A pricing card or an installed dependency provides no entitlement.

Evidence map

- Discovery uses public.py, frontend/src/components/results.tsx and frontend/src/app. Companies use discovery/, routers/discovery.py and scripts/india_directory.py.
- Collection uses ats/, scanner/, net.py, safety.py and routers/scanner.py. Processing uses extraction/, review.py, admin.py and automation/scheduler.py under backend/app.
- Administration uses routers/control.py and frontend/src/components/admin. Browser features use theme-provider.tsx, bookmarks.tsx, globals.css and app/pricing. The user, billing, cloud and portal services are proposals.

## Job discovery

| ID | Capability | Status | Evidence or remaining scope |
|---:|---|---|---|
| 1 | Worldwide job search | Partial | International results and location keywords exist. Worldwide coverage and localization remain open. |
| 2 | Indian state-wise and city-wise job search | Partial | State selector and location search work. City filtering is also available in the jobs API. |
| 3 | Government jobs | Implemented | Government category and sector filter. |
| 4 | Private jobs | Implemented | Private category and sector filter. |
| 5 | Fresher jobs | Implemented | 20 active fresher roles in the 21 December snapshot. Positive minimum experience excludes fresher status. |
| 6 | Experienced jobs | Implemented | 202 active roles with documented positive experience minimum. No fresher overlap. Unknown requirements stay unclassified. |
| 7 | IT and non-IT jobs | Implemented | Structured `job_category` classifier (`engineering_it`, `data_ai`, `product_design`, `sales_marketing`, `finance_hr`, `operations_support`, `healthcare_science`, `general`), public filter, and FTS5 coverage. |
| 8 | Remote and hybrid jobs | Implemented | Remote and hybrid filters. 233 remote and 12 hybrid in the 21 December snapshot. |
| 9 | Internships and apprenticeships | Partial | 14 active internships. Separate apprenticeship workflow remains open. |
| 10 | International and visa sponsorship jobs | Partial | 458 primary non-IN job codes. Unknown countries are separate. Visa sponsorship verification is still open. |
| 11 | Walk-in interviews | Planned | Requires event dates, attendance details and expiry rules. |
| 12 | Official application links | Partial | Direct HTTPS provider posting links, credit and destination validation. Individual employer confirmation remains separate. |

## Company discovery

| ID | Capability | Status | Evidence or remaining scope |
|---:|---|---|---|
| 13 | Indian company database | Implemented | 10,027 Indian employers including 10,000 GLEIF records. 472 Indian records lack state data. |
| 14 | Worldwide company database | Partial | Multi-country sourcing and explicit eligibility. Worldwide registry coverage remains incomplete. |
| 15 | Bulk CSV, XLSX and JSON import | Implemented | Import preview, mapping, chunking, resume, errors and export. |
| 16 | Official website discovery | Partial | 32 applied website seeds, 30 new verified sites, 10,044 remaining missing seeds and two identity conflicts. |
| 17 | Company identity verification | Partial | Five existing entities matched by registration ID. Conflicting names and domains require review. Seed references survive checks. |
| 18 | Career website discovery | Partial | 24 verified pages across 21 employers. Eleven verified employers still need recruitment destinations. |
| 19 | Company directory | Implemented | Paginated public profiles (hiding unverified URLs/inactive labels) and admin discovery filters (`priority_tier`, `industry`, `state`, `city`, duplicate merge). |
| 20 | Industry classification | Implemented | Existing industry taxonomy covers the 10,080 local company records. Unsupported detail remains unknown. |
| 21 | Active hiring status | Implemented | Synchronized flag plus `active_vacancies_count` from live published jobs; never displayed without verified active openings. |
| 22 | Company priority engine | Implemented | Persistent configurable 0–100 (`P0–P4`) scorer (`priority.py`, weights in `settings`, reasons JSON, India-first metro & industry weights, scored all `10,053` records). |

## Job collection

| ID | Capability | Status | Evidence or remaining scope |
|---:|---|---|---|
| 23 | Smart website URL scanner | Implemented | Exact registered and authorized URLs only. Rechecks grant before preview storage and manual save. |
| 24 | Bulk website scanner | Implemented | URL file intake, progress, pause, cancel and retry. |
| 25 | Recruitment website scanner | Partial | Generic parsers only for allowed sources. No blanket support for candidate sites. |
| 26 | Official career page scanner | Implemented | Career scanner and manual candidate approval. Employer sources remain disabled. |
| 27 | ATS detection | Implemented | 19 ATS and format capabilities, 12 fixture-tested adapters. Five live signals including Keka and Darwinbox link hints, zero verified vendor boards. |
| 28 | RSS and Atom integration | Implemented | RSS and Atom parser. Only RSS has a recorded live pilot. |
| 29 | Authorized API integration | Implemented | Seven scheduled windows across four providers. USAJOBS uses server-only registered credentials and is disabled pending setup. |
| 30 | Sitemap discovery | Implemented | Robots sitemap hints and bounded traversal. |
| 31 | JSON-LD JobPosting extraction | Implemented | Schema.org parser with test coverage. |
| 32 | Permitted HTML extraction | Implemented | HTTPX and BeautifulSoup for permitted HTML. |
| 33 | Playwright browser automation | Partial | Opt-in fallback with host restrictions. No live rendering claim. |
| 34 | Source management | Implemented | CRUD, source status, method, priority and exports. |
| 35 | Source permission management | Implemented | 107 registered endpoints. Seven reviewed private schedules, 99 legacy holds and one registered-key hold. No scheduled feed has commercial or publication rights. |
| 36 | Domain blocking and unblocking | Implemented | Host and subdomain controls in admin and backend. |
| 37 | Scan scheduling | Implemented | Separate private queue, provider cooldowns, retry, recovery, single worker and start, pause, resume and stop controls. |
| 38 | Scan history and error logs | Implemented | Persistent scan jobs and task executions. Dashboard includes timestamps, retry and duplicate totals. |

## Data processing

| ID | Capability | Status | Evidence or remaining scope |
|---:|---|---|---|
| 39 | Job normalization | Implemented | Bounded required/preferred qualification parser, explicit country/remote-scope normalization (`UNKNOWN_COUNTRY='ZZ'` removes `"IN"` fallback) and HTML false-vacancy filters with diagnostics. |
| 40 | Duplicate detection | Implemented | Canonical URLs, fingerprints, requisition checks and source references. |
| 41 | Employer verification | Partial | Identity evidence checked. Grant and application ownership still require operator judgment. |
| 42 | Official application verification | Partial | Provider-specific destination checks and employer evidence controls. No claim of end-to-end employer validation for aggregator feeds. |
| 43 | Scam indicators | Implemented | Rule-based flags only. No guarantee against fraud. |
| 44 | Job freshness verification | Implemented | Provider posting and first discovery dates, deadline and exact expiry gates. Local calendar-day filters. |
| 45 | Original job summary generation | Implemented | Original rule-based summary template, no paid AI. |
| 46 | Manual approval queue | Implemented | Shared evidence checks for manual transitions, reversible rejection and quarantine, rights and freshness checks on public reads. |
| 47 | Automatic publishing | Partial | Automatic local activation for eligible private jobs. Public automatic release remains off and requires independent evidence. |
| 48 | Expired vacancy detection | Implemented | Eligibility checked on read plus minute-by-minute local expiry while running. Feed omissions alone never prove closure. |
| 49 | Publication rollback | Implemented | Return published jobs to queue or unpublish. No content-version restore. |
| 50 | Source attribution | Implemented | Credited direct links on listing cards and details. Himalayas application links remain unchanged. |
| 51 | Data provenance | Partial | Applied seed evidence and registry IDs retained. No active grant for legacy job records. |

## User features

| ID | Capability | Status | Evidence or remaining scope |
|---:|---|---|---|
| 52 | Google login | Planned | Proposed Firebase authentication. |
| 53 | Email authentication | Planned | Proposed identity provider flow. |
| 54 | User profile | Planned | Needs authenticated identity and privacy controls. |
| 55 | Saved jobs | Implemented | Browser-local bookmarks, no account synchronization. |
| 56 | Advanced job filters | Implemented | FTS5, location and eligibility, work mode, posted or discovered recency, distinct experience filters, exact normalized qualification matches and cursor pagination. |
| 57 | Personalized recommendations | Planned | Needs consent and evaluated ranking. |
| 58 | Application tracker | Planned | Private per-user records. |
| 59 | Interview calendar | Planned | Candidate-controlled event calendar. |
| 60 | Job deadline reminders | Planned | Opt-in reminders with time zones. |
| 61 | Job alerts | Planned | User-controlled delivery channels. |
| 62 | Notification preferences | Planned | Per-channel consent and unsubscribe. |
| 63 | Account deletion and data export | Planned | User data lifecycle and export controls. |

## AI career tools

| ID | Capability | Status | Evidence or remaining scope |
|---:|---|---|---|
| 64 | AI resume builder | Planned | Requires opt-in handling of candidate data, evaluation and approved resource limits. |
| 65 | ATS-friendly resume templates | Planned | Requires opt-in handling of candidate data, evaluation and approved resource limits. |
| 66 | Resume PDF and DOCX export | Planned | Requires opt-in handling of candidate data, evaluation and approved resource limits. |
| 67 | ATS compatibility analyzer | Planned | Requires opt-in handling of candidate data, evaluation and approved resource limits. |
| 68 | Job description comparison | Planned | Requires opt-in handling of candidate data, evaluation and approved resource limits. |
| 69 | Resume keyword analysis | Planned | Requires opt-in handling of candidate data, evaluation and approved resource limits. |
| 70 | AI job matching | Planned | Requires opt-in handling of candidate data, evaluation and approved resource limits. |
| 71 | Skill gap analysis | Planned | Requires opt-in handling of candidate data, evaluation and approved resource limits. |
| 72 | AI cover letter generator | Planned | Requires opt-in handling of candidate data, evaluation and approved resource limits. |
| 73 | HR interview preparation | Planned | Requires opt-in handling of candidate data, evaluation and approved resource limits. |
| 74 | Technical interview preparation | Planned | Requires opt-in handling of candidate data, evaluation and approved resource limits. |
| 75 | Mock interviews | Planned | Requires opt-in handling of candidate data, evaluation and approved resource limits. |
| 76 | Career roadmap recommendations | Planned | Requires opt-in handling of candidate data, evaluation and approved resource limits. |
| 77 | Salary insights where reliable data is available | Planned | Salary fields and filters are present. No comparative salary analytics. |

## Monetization

| ID | Capability | Status | Evidence or remaining scope |
|---:|---|---|---|
| 78 | Free plan | Partial | Free browsing works. No entitlement engine, quotas or ads. |
| 79 | One-time 24-hour Premium trial | Planned | One trial per eligible account. Server owns expiry. |
| 80 | ₹200 monthly Premium plan | Planned | Price shown only. No subscription checkout. |
| 81 | ₹499 monthly Premium Pro plan | Planned | Price shown only. No subscription checkout. |
| 82 | Configurable feature quotas | Planned | Founder-controlled limits still undefined. |
| 83 | Server-side entitlement verification | Planned | Requires server-side identity and subscription state. |
| 84 | Subscription expiration | Planned | Server expiry and access revocation. |
| 85 | Subscription renewal | Planned | Authorized renewals only. |
| 86 | Razorpay payment integration | Blocked | Awaiting explicit payment scope and test-mode integration. |
| 87 | Secure payment webhooks | Blocked | Requires provider credentials, signed event validation and idempotency. |
| 88 | Coupons and promotional offers | Planned | Promotion eligibility and controls pending. |
| 89 | Payment history | Planned | Needs a transaction ledger. |
| 90 | Invoices and refunds | Planned | Needs payment reconciliation and support process. |
| 91 | Google AdSense | Blocked | Requires consent, policy review and approval. |
| 92 | Ad-free premium access | Planned | Depends on entitlements and ads. |
| 93 | Sponsored listings | Planned | Requires labeling and independent review. |
| 94 | Future employer recruitment services | Planned | Broader recruitment tools after employer identity. |

## Marketing and content

| ID | Capability | Status | Evidence or remaining scope |
|---:|---|---|---|
| 95 | Career article CMS | Planned | Authoring, draft, review and publication flow pending. |
| 96 | Company hiring guides | Planned | Requires editorial verification. |
| 97 | Interview preparation articles | Planned | Editorial series planned. |
| 98 | Resume guidance articles | Planned | Editorial series planned. |
| 99 | Article scheduling | Planned | No editorial scheduling in the job scheduler. |
| 100 | SEO metadata | Partial | Next metadata and admin noindex exist. Dynamic detail metadata needs work. |
| 101 | Google Search Console | Planned | No property or verification flow in the checkout. |
| 102 | Google Analytics | Planned | No client analytics SDK wired. |
| 103 | Google for Jobs structured data | Planned | Extraction reads JobPosting. Public JobPosting output remains planned. |
| 104 | Dynamic XML sitemaps | Planned | Discovery consumes external sitemaps. Public generation is separate. |
| 105 | Canonical URLs | Planned | Job deduplication URLs do not implement canonical HTML metadata. |
| 106 | Referral system | Planned | Consent, tracking and abuse controls needed. |
| 107 | Email marketing | Planned | Outbound marketing requires consent and authorization. |
| 108 | Telegram marketing | Planned | No bot or channel automation enabled. |
| 109 | Conversion analytics | Planned | Consent and event design pending. |
| 110 | Social media marketing | Planned | No social posting configured. |

## Administration

| ID | Capability | Status | Evidence or remaining scope |
|---:|---|---|---|
| 111 | Solo Founder Control Center | Implemented | Control Center and Acquisition Center with measured import, verification, permission, vacancy and request counts. |
| 112 | Company management | Implemented | Directory CRUD, import and website review. |
| 113 | Job management | Implemented | Draft editing and lifecycle transitions. |
| 114 | Source management | Implemented | Registry, Scan Now authorized progress UI (`ScanNowPanel`) and export isolation in `/admin/sources`, plus `/admin/job-imports` for manual/URL/CSV/XLSX/JSON batch intake. |
| 115 | Verification dashboard | Implemented | Pending, verified and expired views plus evidence checks. |
| 116 | Publishing dashboard | Implemented | Manual queue, publish and rollback. |
| 117 | Automation dashboard | Implemented | Scheduler controls, executions and limits. |
| 118 | User management | Planned | No user accounts or roles. |
| 119 | Subscription management | Planned | Awaiting account and entitlement services. |
| 120 | Payment management | Planned | Requires payment integration. |
| 121 | Revenue analytics | Planned | No transaction data pipeline. |
| 122 | Advertisement management | Planned | Ad inventory and placement controls pending. |
| 123 | CMS management | Planned | CMS roles and review queue pending. |
| 124 | Customer support | Partial | Local contact inbox only. No ticketing or outbound replies. |
| 125 | System health monitoring | Implemented | Local service readiness, queue status, host limits, live worker activity and process memory. |
| 126 | Security monitoring | Partial | Local safeguards and failures. No central security alerting. |
| 127 | Database backups | Implemented | Verified SQLite backup script and optional task. |
| 128 | Audit logs | Partial | Review history and task executions. No full operator audit trail. |
| 129 | Emergency automation stop | Implemented | Global emergency latch cancels private and general work and turns off automatic publishing. |
| 130 | Cloud synchronization dashboard | Blocked | No linked cloud or sync infrastructure. |

## Website design

| ID | Capability | Status | Evidence or remaining scope |
|---:|---|---|---|
| 131 | Professional responsive website | Implemented | Responsive public and admin layouts. |
| 132 | Liquid Glass-inspired UI | Partial | Translucent surfaces exist. No separate design acceptance audit. |
| 133 | Light mode | Implemented | Light theme supported. |
| 134 | Dark mode | Implemented | System and stored dark theme choice. |
| 135 | Mobile optimization | Implemented | Responsive controls and mobile smoke workflow. |
| 136 | Accessibility | Partial | Labels and keyboard controls exist. Full accessibility audit outstanding. |
| 137 | PWA support | Planned | No installation or offline service worker workflow. |
| 138 | Multilingual architecture | Planned | No locale routing or translation catalog. |

## Future employer portal

| ID | Capability | Status | Evidence or remaining scope |
|---:|---|---|---|
| 139 | Employer registration | Planned | Separate employer account system. |
| 140 | Employer verification | Planned | Employer account ownership verification is separate from directory checks. |
| 141 | Employer job posting | Planned | Employer self-service posts need moderation. |
| 142 | Application management | Planned | Applications require consent and retention controls. |
| 143 | Featured job listings | Planned | Clearly identified promotion subject to approval. |
| 144 | Recruitment analytics | Planned | Aggregated employer metrics with privacy limits. |
