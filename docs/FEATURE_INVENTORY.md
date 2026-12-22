# Feature inventory

The founder’s 144 requirements are indexed below in their original order. Counts refer to capabilities, not activation or live source coverage. See [specification](../PROJECT_MASTER.md), [phase plan](../PROJECT_ROADMAP.md) and [verification](TEST_REPORT.md).

**62 partial** · **68 implemented** · **10 planned** · **4 blocked**

Implemented means a local code path exists. Partial means part of the requested scope or live acceptance is missing. Planned means no working end-to-end path exists. Blocked marks an external dependency or explicit activation gate. A pricing card or an installed dependency provides no entitlement.

Evidence map

- Discovery uses public.py, frontend/src/components/results.tsx and frontend/src/app. Companies use discovery/, routers/discovery.py and scripts/india_directory.py.
- Collection uses ats/, scanner/, net.py, safety.py and routers/scanner.py. Processing uses extraction/, review.py, admin.py and automation/scheduler.py under backend/app.
- Administration uses routers/control.py and frontend/src/components/admin. Browser features use theme-provider.tsx, bookmarks.tsx, globals.css and app/pricing. Member, editorial, support and sandbox paths use backend/app/routers/members.py, frontend/src/app/account and frontend/src/app/guides. See [local roadmap](LOCAL_ROADMAP.md). Cloud and employer portal work remains open.

## Job discovery

| ID | Capability | Status | Evidence or remaining scope |
|---:|---|---|---|
| 1 | Worldwide job search | Partial | International results and location keywords exist. Worldwide coverage and localization remain open. |
| 2 | Indian state-wise and city-wise job search | Partial | State selector and location search work. City filtering is also available in the jobs API. |
| 3 | Government jobs | Implemented | Government search, restricted profiles, multilingual notice review and field locations, local queue activation, state and district navigation, counts and calendar reminders. Indian government network enrollment remains on hold. |
| 4 | Private jobs | Implemented | Private category and sector filter. |
| 5 | Fresher jobs | Implemented | Explicit or inferred entry-level eligibility without a positive experience minimum. |
| 6 | Experienced jobs | Implemented | Positive minimum experience only. Unknown requirements stay unclassified. |
| 7 | IT and non-IT jobs | Implemented | Title-first role grouping includes education, manufacturing, logistics, retail, engineering, finance and healthcare. |
| 8 | Remote and hybrid jobs | Implemented | Remote and hybrid filters and live remote totals. |
| 9 | Internships and apprenticeships | Implemented | Separate internship and apprenticeship classification and filters. Zero results are possible. |
| 10 | International and visa sponsorship jobs | Partial | Primary foreign countries and explicit eligibility filters. Visa sponsorship verification remains open. |
| 11 | Walk-in interviews | Partial | Local hiring walk-ins require a future time and venue. Past events disappear. No live walk-ins verified. |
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
| 27 | ATS detection | Implemented | 21 platforms and formats. Structured feeds only on authorized Keka, Darwinbox, SuccessFactors and Oracle boards. No direct tenant grants inferred. |
| 28 | RSS and Atom integration | Implemented | RSS and Atom parser. Only RSS has a recorded live pilot. |
| 29 | Authorized API integration | Implemented | 31 reviewed scheduled windows across seven providers including three new API providers. USAJOBS remains disabled. |
| 30 | Sitemap discovery | Implemented | Robots sitemap hints and bounded traversal. |
| 31 | JSON-LD JobPosting extraction | Implemented | Schema.org parser with test coverage. |
| 32 | Permitted HTML extraction | Implemented | HTTPX and BeautifulSoup for permitted HTML. |
| 33 | Playwright browser automation | Partial | Opt-in fallback with host restrictions. No live rendering claim. |
| 34 | Source management | Implemented | CRUD, source status, method, priority and exports. |
| 35 | Source permission management | Implemented | 131 registered endpoints. Review queue, identity checks, permission digest and local dashboard safeguards. |
| 36 | Domain blocking and unblocking | Implemented | Host and subdomain controls with local impact estimates, reason, date, source grants and explicit unblock confirmation. |
| 37 | Scan scheduling | Implemented | Separate private queue, provider cooldowns, retry, recovery, single worker and start, pause, resume and stop controls. |
| 38 | Scan history and error logs | Implemented | Persistent scan history and latest 50 private runs in the automation registry. |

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
| 48 | Expired vacancy detection | Implemented | Eligibility at read time, local expiry and explicit Jobicy status synchronization. |
| 49 | Publication rollback | Implemented | Return published jobs to queue or unpublish. No content-version restore. |
| 50 | Source attribution | Implemented | Credited direct links on listing cards and details. Himalayas application links remain unchanged. |
| 51 | Data provenance | Partial | Applied seed evidence and registry IDs retained. No active grant for legacy job records. |

## User features

| ID | Capability | Status | Evidence or remaining scope |
|---:|---|---|---|
| 52 | Google login | Planned | Proposed Firebase authentication. |
| 53 | Email authentication | Partial | Local email identifier and passphrase login. Ownership verification and recovery remain open. |
| 54 | User profile | Implemented | Account-scoped structured profile, resume and preferences. |
| 55 | Saved jobs | Implemented | Existing device bookmarks and separate account tracking. |
| 56 | Advanced job filters | Implemented | FTS5, location and eligibility, work mode, posted or discovered recency, distinct experience filters, exact normalized qualification matches and cursor pagination. |
| 57 | Personalized recommendations | Partial | Explicit comparison returns cosine similarity recommendations over up to 2,000 eligible jobs. Ranking evaluation remains open. |
| 58 | Application tracker | Implemented | Account-scoped notes, progress stages and interview times. Unavailable openings stay hidden. |
| 59 | Interview calendar | Partial | Tracker stores local interview date and time, sorted by next event. Calendar integration is open. |
| 60 | Job deadline reminders | Partial | Opt-in in-app reminders for tracked openings closing within three days. No off-device delivery. |
| 61 | Job alerts | Partial | Opt-in title matching, Indian government and district preferences, and a one-minute visible alerts refresh. Email and push integrations remain open. |
| 62 | Notification preferences | Implemented | Explicit opt-in and opt-out for local alerts. External channels stay off. |
| 63 | Account deletion and data export | Implemented | Account JSON export, reauthentication and live deletion cascade. Backup retention is documented. |

## AI career tools

| ID | Capability | Status | Evidence or remaining scope |
|---:|---|---|---|
| 64 | AI resume builder | Partial | User-authored local resume builder with structured fields and saved preview. No generative model. |
| 65 | ATS-friendly resume templates | Implemented | Two printable single-column templates with alternate section order. |
| 66 | Resume PDF and DOCX export | Implemented | Print to PDF and local DOCX export of the saved profile. |
| 67 | ATS compatibility analyzer | Partial | Section and keyword checks. No validated third-party scoring or imported document parser. |
| 68 | Job description comparison | Implemented | Pasted role description compared with the saved resume on request. |
| 69 | Resume keyword analysis | Implemented | Unique keyword coverage, matches and gaps. |
| 70 | AI job matching | Partial | Local term-frequency retrieval and cosine ranking. Model-based matching and evaluation remain open. |
| 71 | Skill gap analysis | Partial | Unmatched terms for manual review. No verified skills ontology. |
| 72 | AI cover letter generator | Partial | Editable draft from saved experience and skills. No external model or claims of generated achievements. |
| 73 | HR interview preparation | Partial | Role and behavior practice prompts. Response coaching remains open. |
| 74 | Technical interview preparation | Partial | Matched-term practice question. No domain-specific evaluation yet. |
| 75 | Mock interviews | Partial | Local practice answers and questions. No interactive grading. |
| 76 | Career roadmap recommendations | Partial | Keyword-based practice steps. Long-term planning remains open. |
| 77 | Salary insights where reliable data is available | Planned | Salary fields and filters are present. No comparative salary analytics. |

## Monetization

| ID | Capability | Status | Evidence or remaining scope |
|---:|---|---|---|
| 78 | Free plan | Implemented | Free access and daily comparison limits, enforced on the server. |
| 79 | One-time 24-hour Premium trial | Implemented | One 24-hour Premium trial per local account, using server time. |
| 80 | ₹200 monthly Premium plan | Partial | INR 200 for simulated 30-day access, no live payment. |
| 81 | ₹499 monthly Premium Pro plan | Partial | INR 499 for simulated 30-day access, no live payment. |
| 82 | Configurable feature quotas | Implemented | Operator-configurable daily limits per simulated plan. |
| 83 | Server-side entitlement verification | Implemented | Server computes remaining daily entitlement from the account plan and expiry. |
| 84 | Subscription expiration | Implemented | Expired simulation access falls back to Free at read time. |
| 85 | Subscription renewal | Partial | Idempotent local renewal only. No gateway integration. |
| 86 | Razorpay payment integration | Blocked | Awaiting explicit payment scope and test-mode integration. |
| 87 | Secure payment webhooks | Blocked | Requires provider credentials, signed event validation and idempotency. |
| 88 | Coupons and promotional offers | Partial | LOCAL10 applies to simulated orders. Promotion administration remains open. |
| 89 | Payment history | Partial | Local simulated order history only. |
| 90 | Invoices and refunds | Partial | Downloadable sandbox receipts and idempotent refunds of the latest active order. No tax or bank reconciliation. |
| 91 | Google AdSense | Blocked | Requires consent, policy review and approval. |
| 92 | Ad-free premium access | Partial | Premium plans suppress featured labels in the local hiring list. No external ads or ad inventory activated. |
| 93 | Sponsored listings | Partial | Operator-reviewed featured flag, restricted to eligible manual jobs in local hiring. No sponsorship billing. |
| 94 | Future employer recruitment services | Partial | Local employer representation requests, drafts and introductions. Live service activation remains open. |

## Marketing and content

| ID | Capability | Status | Evidence or remaining scope |
|---:|---|---|---|
| 95 | Career article CMS | Implemented | Local guide authoring, review, scheduling, release, edit reset and withdrawal. |
| 96 | Company hiring guides | Partial | Reviewable company guide type exists. Verified content not seeded. |
| 97 | Interview preparation articles | Partial | Interview guide category, editor and release path. No seeded articles. |
| 98 | Resume guidance articles | Partial | Resume guide category, editor and release path. No seeded articles. |
| 99 | Article scheduling | Implemented | Timezone-aware schedule with read-time release enforcement. |
| 100 | SEO metadata | Partial | Local guide metadata, public job metadata and private noindex. Production verification pending. |
| 101 | Google Search Console | Planned | No property or verification flow in the checkout. |
| 102 | Google Analytics | Planned | No client analytics SDK wired. |
| 103 | Google for Jobs structured data | Partial | Public detail only, with posting date, known country and city. Remote markup and public validation pending. |
| 104 | Dynamic XML sitemaps | Partial | Local XML from released guides and capped public job projection. No indexing submission or large-site pagination. |
| 105 | Canonical URLs | Partial | Local guide and eligible public job canonical URLs. Production origin pending. |
| 106 | Referral system | Planned | Consent, tracking and abuse controls needed. |
| 107 | Email marketing | Planned | Outbound marketing requires consent and authorization. |
| 108 | Telegram marketing | Planned | No bot or channel automation enabled. |
| 109 | Conversion analytics | Partial | Trial and simulated buyer totals. No external tracking or attribution. |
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
| 118 | User management | Partial | Local suspension, session revocation and terminal role controls. Legacy admin is separate. |
| 119 | Subscription management | Partial | Operator plan visibility. No provider management. |
| 120 | Payment management | Partial | Sandbox balances and member refunds only. |
| 121 | Revenue analytics | Partial | Net simulated order and trial counts. No actual revenue. |
| 122 | Advertisement management | Partial | Operator can apply or withdraw a local featured flag. No campaign delivery or billing. |
| 123 | CMS management | Partial | Role-gated local editor, approval and withdrawal. Multi-editor audit remains open. |
| 124 | Customer support | Partial | Local ticket inbox, status and in-app operator reply. No external helpdesk integration. |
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
| 139 | Employer registration | Implemented | Per-account representation request for an existing company. No automatic grant. |
| 140 | Employer verification | Partial | Independent operator evidence and verified domain checks. Real ownership proof and acceptance pending. |
| 141 | Employer job posting | Partial | Employer drafts with HTTPS and deadlines require operator linkage to an eligible manual job. |
| 142 | Application management | Partial | Consented local introductions, withdrawal and stages. External ATS submission remains off. |
| 143 | Featured job listings | Partial | Featured designation for approved local hiring records. No paid promotion. |
| 144 | Recruitment analytics | Partial | Live counts by stage for the verified representative. Broader cohort analytics remain open. |
