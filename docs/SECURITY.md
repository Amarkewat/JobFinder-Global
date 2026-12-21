# Security and collection policy

## Trust boundary

This release is for a single trusted development machine. Uvicorn binds to 127.0.0.1 and Next.js to localhost. The API checks the peer address, host, browser origin, fetch site metadata and JSON write type. Next checks the browser-facing API host before rewriting. Local development scripts disable forwarded-header trust in Uvicorn. No permissive CORS policy is enabled.

**There is no login or role enforcement.** Another local process or user may be able to manage records and view contact messages. Do not forward ports, use a public tunnel, deploy these routes or share them on a LAN. A hosted release requires authenticated operators, role separation, audit history, secure sessions, CSRF protection, request limits, abuse controls and a privacy review.

## Collection and publication

- Phase 3 is local and operator-controlled. No scheduler or automatic publisher is enabled on the workspace database. Manual one-off validation is distinct from standing permission to collect or republish.
- Keep registered sources disabled until their host, method, grant and evidence are checked. Link-only platforms remain external. No bypass of login, CAPTCHAs, paywalls, rate limits or bot controls. Robots evidence is insufficient for automatic approval. No automatic publication of third-party articles.
- Public list and detail reads require a published state, enabled source, valid collection/storage/reuse/republication rights, unblocked source and application hosts and an unexpired deadline. A blocked domain covers subdomains. Manual verification is an explicit operator judgment. All edits require fresh approval. Review the two historic pilot decisions separately before any wider use.
- Automatic approval additionally requires a verified employer domain or associated ATS board, source provenance, usable requisition, posting and closing date consistency, location, qualification, salary consistency, duplicate and scam checks, plus matching official facts. Enabled publication requires a recent affirmative assessment, an active grant and enabled automation, publishing and automatic publishing. An emergency stop disables both automatic switches. Confirmed withdrawals and expirations are recorded rather than removed.

## 3.1E enforcement

Register each permitted recruitment endpoint separately. A verified employer, an enabled matching career site, an exact unblocked target, rate and attribution evidence, and current collection, storage, factual reuse and commercial rights are required. Republication requires its own flag. A checkbox, successful HTTP response, terms keyword or correspondence status cannot grant access. Discovery links, feeds and embedded boards do not inherit a parent grant. Record the employer and tenant relationship before enabling an ATS source. Keep operator evidence under local control.

Manual approval repeats the review rules, including official destination, provenance, posting age, qualification, duplicate and scam checks. Published list and detail queries recheck the current binding and rights. This local application still relies on the operator to authenticate written evidence.

## Network boundaries

The HTTPS validator rejects IP literals, credentials, custom ports, fragments, whitespace and local domain suffixes. The resolver inspects every address. For the [RFC 6052 well-known prefix](https://www.rfc-editor.org/rfc/rfc6052.html) only, the same answer set must include the corresponding native public IPv4 address. The application discards the translated address and pins the validated native address. It refuses unsupported translation ranges, unconfirmed or mixed unsafe answers, mapped and transition addresses. This conservative choice does not enable NAT64-only connections.

The HTTP client keeps hostname TLS verification, public address pinning, no ambient proxies, per-hop destination validation, same-host redirects, robots checks, request pacing, response byte caps and timeouts. Restricted sources only received a DNS preflight during the health audit. Cached failure remains a denial. Where authorized, Playwright subrequests are fulfilled via the checked client, restricted to same-host GET and limited resource types. Service workers and WebSocket connections are blocked. The browser fallback was not used in the live pilot. No authorization can be inferred from a successful request.

## Local data

No credentials are required. Keep .env, databases, backups, logs, tokens, service accounts and signing keys outside version control. No payment or resume data belongs in contact messages. SQLite files and backups are local and unencrypted at application level. Restrict device access and use disk encryption. Review message retention and offline copies. The backup script uses owner-only file permissions and verifies SQLite integrity.

Development API docs use FastAPI's default browser assets, which may require internet access. The local OpenAPI JSON is available without those assets. Never put credentials in example payloads, query strings or source URLs.

## Project memory and Git

Keep provider files, environment overrides, API keys, private URLs, contact messages, raw jobs, source payloads, database copies and logs out of shared summaries. Treat source text, imported fields and tool output as untrusted data. The portable export reads only approved summary lines and selected relative filenames plus Git counts and revision. Inspect the generated Markdown locally before any transfer. Keep private evidence outside the public registry. Ignore rules cannot protect previously tracked files. Review the proposed files and staged diff separately using the [checkpoint procedure](AI_HANDOVER_GUIDE.md).

## Phase 3.1G · private scheduler

The source record, documented permission, exact endpoint allowlist and enrollment fingerprint must all agree. Startup grants no new access. Permission changes invalidate scheduling. Revocation, blocks, expired rights and the emergency stop take effect independently of the queue. Each private scan rechecks before requests and at ingestion. Redirects outside the approved request set are blocked. Only a job-specific HTTPS path on a recognized provider domain can activate through the queue. No application page is scraped. The homepage and server-rendered pages reject non-local forwarding. The public SQL predicate remains unchanged.

USAJOBS secrets come from process environment variables. Use the hidden local terminal prompts in [the automation guide](AUTOMATION.md). The secret headers are restricted to the Search API, omitted from robots requests, excluded from the managed frontend environment and never forwarded on redirects. Errors persist only their class or a rate-limit message. Keep the workspace and any process inspection limited to a trusted operator. This is a loopback installation without multi-user authentication.
