# Security and collection policy

## Trust boundary

This release is for a single trusted development machine. Uvicorn binds to 127.0.0.1 and Next.js to localhost. The API checks the peer address, host, browser origin, fetch site metadata and JSON write type. Next checks the browser-facing API host before rewriting. Local development scripts disable forwarded-header trust in Uvicorn. No permissive CORS policy is enabled.

**There is no login or role enforcement.** Another local process or user may be able to manage records and view contact messages. Do not forward ports, use a public tunnel, deploy these routes or share them on a LAN. A hosted release requires authenticated operators, role separation, audit history, secure sessions, CSRF protection, request limits, abuse controls and a privacy review.

## Collection and reuse

- Phase 1 makes no automated collection requests. No fetch endpoint, scheduler, paid API or cloud billing is enabled. Website scanner stores preferences and history stores manual reports.
- A source marked official must be the actual employer. Confirm the application destination and permission to publish for each role. A valid URL alone establishes neither ownership nor accuracy.
- All other source kinds need evidence, scope notes, collection and reuse flags and an unexpired grant for manual publishing. Revocation removes eligibility from public reads. No automated third-party access without explicit documentation covering both activities, the paths, attribution, frequency and permitted downstream use.
- Respect terms, robots directives, licensing, login requirements and rate limits. Access availability is not permission to republish. Never bypass authentication, paywalls, CAPTCHAs, blocks or bot defenses.
- Blocked domains also cover subdomains. Blocks apply to job sources and application destinations. Company profile links remain operator-managed. Archival is the durable way to withdraw a job.

## SSRF safeguards and future transport

`backend/app/safety.py` validates HTTPS URLs with public-style ASCII hostnames, no literal IP address, credentials, fragment, custom port or backslash. Domain syntax checks do not prove public reachability. `review_target` accepts a configured site ID only and checks its host, enabled flags, block list and documented grant. `resolve_public` rejects empty or mixed unsafe DNS answers. These hooks are isolated from request handlers. Saving a URL performs no DNS or HTTP access.

Before adding a network worker, follow the [OWASP SSRF Prevention Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Server_Side_Request_Forgery_Prevention_Cheat_Sheet.html). In particular, enforce the following transport controls.

1. Restrict requests to explicitly approved hosts and paths. Recheck both permissions and blocks for each attempt. Validate every IPv4 and IPv6 DNS answer and fail closed on errors.
2. Pin the connection to a validated address. Preserve the original hostname for TLS verification and verify the peer. Never use a client that silently resolves the hostname again or inherits untrusted proxies.
3. Disable redirects, arbitrary headers, cookies and credential forwarding. If redirects are later needed, validate every destination from the beginning. Deny local, special-purpose, metadata and private network egress independently at the network boundary.
4. Bound time, bytes, decompression, MIME types, concurrency and retries. Test mixed answers, rebinding, redirect chains, grant expiry and revocation before enabling a worker.

## Local data

No credentials are required. Keep .env, databases, backups, logs, tokens, service accounts and signing keys outside version control. No payment or resume data belongs in contact messages. SQLite files and backups are local and unencrypted at application level. Restrict device access and use disk encryption. Review message retention and offline copies. The backup script uses owner-only file permissions and verifies SQLite integrity.

Development API docs use FastAPI's default browser assets, which may require internet access. The local OpenAPI JSON is available without those assets. Never put credentials in example payloads, query strings or source URLs.
