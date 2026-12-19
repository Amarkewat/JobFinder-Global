# Proposed commercial model

The current pricing UI in frontend/src/app/pricing/page.tsx offers free browsing and displays future plans. No accounts, entitlement ledger, trial timer, ads, checkout or paid access enforcement exist. Today’s search filters are available without a subscription.

| Offering | Intended experience | Controls still required |
|---|---|---|
| Free | Basic job search, official application links, limited advanced features and ads | Decide free limits, consent, ad placements and attribution rules. |
| One-time 24-hour Premium trial | One per eligible account, with controlled Premium access | Server owns eligibility and start and expiry timestamps. Expire automatically. Never charge without valid authorization. |
| Premium · ₹200 per month | Advanced filters, personalized matching, job alerts, application tracking, ad-free access and configurable resume and ATS analysis allowances | Founder-approved entitlements and quotas enforced on the server. |
| Premium Pro · ₹499 per month | All Premium benefits plus higher AI usage, advanced resume analysis, cover letters, mock interviews, skill gaps, priority alerts and advanced career tools | Configure separate limits and resource budgets. No fixed quotas have been approved. |

Additional proposed revenue includes Google AdSense, labeled sponsored jobs, employer job postings, featured listings and future recruitment services. Promotion must never bypass vacancy checks or influence verification. Commercial reuse needs its own evidence. Both pilot source grants currently lack the commercial flag.

Phases 7–8 cover entitlements and payment integration. Plan Razorpay test-mode validation, server verification, signed event processing, replay protection, idempotent renewal, expiry, cancellation, invoices, refunds and reconciliation. No live payment, API purchase, advertising, external marketing or billing is authorized by this plan.
