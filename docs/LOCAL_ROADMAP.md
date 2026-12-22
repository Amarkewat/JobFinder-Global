# Local career tools

This checkout includes the reviewed 3.1H scanner and subsequent local product work. Keep it on loopback. No external account, payment, messaging, indexing or publishing service is contacted by the career workspace.

## Start and access

Run `./start.sh` in the project root. Open [My career](http://localhost:3000/account) and choose **Create account**. Choose a unique local passphrase of at least 12 characters. Local email identifiers are unverified. There is no email delivery, recovery flow or Google login. Use [the job search](http://localhost:3000/jobs) to open a detail and choose **Track this opening**. Save it, update progress, add notes or an interview time and enable local reminders in Alerts. The visible Alerts tab refreshes every minute. Existing browser bookmarks remain separate.

Use the Resume tab for two single-column layouts, save, then print to PDF or download DOCX. Compare accepts an explicitly pasted role description. The overlap score counts unique shared words. Recommendations use cosine similarity against the titles, categories and skills of up to 2,000 recent eligible openings. Results depend on wording and language. Review keyword differences, draft letters and interview prompts manually. There is no claim to predict employer decisions or to run a trained model.

The Sandbox tab simulates INR 200 and INR 499 plans in integer paise. The Premium trial runs for 24 hours once per local account. A simulated purchase adds 30 days. Renewal uses the same plan. Use LOCAL10 to test a ten percent discount. The last active order is refundable. Receipts are JSON simulations. Real money, payment details, external gateways, auto-renewal and webhooks are absent. Default comparisons per UTC day are 3 free, 25 Premium, 100 Pro. Set nonnegative integer process values for `JOBFINDER_LIMIT_FREE`, `JOBFINDER_LIMIT_PREMIUM` and `JOBFINDER_LIMIT_PRO` before startup to override these local test defaults.

## Operator access

No operator account is seeded. Only the trusted machine owner should run this command after registering their own local account.

```sh
.venv/bin/python -m scripts.member_role
```

Enter the registered email in the terminal and type `grant` or `revoke`. The change ends existing sessions for that account. Sign in again. **Office** opens the local member list, simulated sales totals, trials, case inbox and editorial desk. Ordinary members can open and read their own support cases. Replies stay in the application. Existing legacy admin controls remain machine-local and outside this member role system.

Save an original guide with a unique lowercase slug. Expand the draft, check the text, mark it reviewed, then select a local release time or release immediately. Editing the slug's existing draft withdraws any previous release. Readers only see scheduled articles once due. The [guide library](http://localhost:3000/guides) lists the most recent 250. The [local sitemap](http://localhost:3000/sitemap.xml) includes those guides and up to 2,500 strictly public listings. Public job detail metadata and structured data require public visibility. Private details use noindex and never emit JobPosting markup. No search engine submission is made.

## Limits and data handling

Member information lives in the same local SQLite database and backups. It is excluded from Git. Only use data you consent to storing locally. Account JSON exports include user-provided content and job identifiers. No original provider job datasets, verification strings or session secrets are exported. Deletion needs the account passphrase and removes the live member, sessions, application tracker, support cases and simulated orders. Existing backups and previously downloaded exports remain. Protect the Mac account and avoid shared machines. Backups require the same protection as live data.

The general product roadmap remains open. External identity, full legacy admin access control, external employer onboarding, verified billing, outbound alerts, cloud synchronization, commercial listing rights and deployment have no live activation here.

## Hiring and walk-in interviews

**My career → Hiring** supports a local request to represent an existing company. A separate operator records evidence of authority. The company must be verified with an independently verified, unblocked domain. No approval is granted from the applicant's email or the company's name alone.

A verified representative can submit a draft with an official HTTPS destination and closing date. A walk-in requires a future date, time and venue before closing. Drafts do not create live vacancies. The operator uses the existing manual workflow to verify the facts, source, permission and destination. Linking requires the same company, title, URL and deadline on an eligible private manual job. Withdrawing the link, disabling the employer or revoking source rights removes access to active applications. Featured labels are opt-in operator choices within the local Free hiring list only. The placement has no payment or external advertising connection.

Applicants can share an explicit introduction with that local employer account, see its status and withdraw it. The employer sees only that text, the vacancy title, a record number and stage. No resume or account address is attached. The local board is bounded to 100 current reviewed openings. The existing Account JSON covers the career workspace, excluding employer-specific records. Account deletion also cascades to employer requests, drafts and introductions. The live setup contains no seeded employer accounts or test submissions.
