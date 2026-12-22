# Engineering decisions

## All India recruitment expansion · 22 December 2026

Keep one search result per authorized advertisement. Deduplicate role names by case and whitespace for the role metric, keeping departments and counts intact. Preserve missing vacancy totals as unknown. Do not attribute central notices to all states. Require a reviewed source method, original authority and validated application path. See [review decisions](GOVERNMENT_RECRUITMENT.md).

## Government recruitment · 22 December 2026

Store one result per issuer advertisement. Keep individual department entries and advertised seats separate from listings. Do not infer ownership from a government hostname, industry or public stock listing. Separate an authorized local file review from a scheduled network grant. Keep the tax feed on hold across the robots redirect and honor host blocks even when they affect local counts.

These decisions summarize the current implementation and the founder's constraints. The [roadmap](../PROJECT_ROADMAP.md) distinguishes the proposed releases.

| Decision | Why | Consequence |
|---|---|---|
| One Next.js installation and one loopback API | An 8 GB Mac needs bounded local processes. | Admin shares the web server. Avoid parallel builds, additional workers or public port forwarding. |
| SQLite WAL, SQLAlchemy, Alembic and FTS5 | Local review and searchable records need little operating overhead. | Use reviewed upgrades, verified backups and disposable migration tests. Keep eligibility in SQL even for indexed queries. |
| Separate identity, rights, freshness and publication | A legitimate employer can appear on a board without a reuse license. | Require evidence for each decision. Review ambiguous applications manually. Keep historic approvals visible to the operator. |
| Guarded network access and opt-in dispatch | A working endpoint can still be restricted or unsafe. | Respect blocks, robots, pinned DNS, limits and per-source evidence. Emergency stop and recovery are tested in isolation. |
| Store the project memory in this checkout | Chat limits and editor changes can interrupt a task before a Git commit. | One writer maintains six state documents incrementally. Keep the specification, live observations and approvals distinct. Preserve untracked work. |
| Separate Phase 3.1 read-only audit from 3.1B remediation, 3.1C discovery engine, 3.1D acquisition foundation, and 3.1E collection | Live DB contained legacy Phase 2 pilot releases lacking employer verification and non-robots licenses, normalizer bugs, HTML nav false positives, plus unrelated port `8765`, and external dataset research found zero open-licensed downloadable website seed files. | Completed 3.1A read-only audit (`017de55`), 3.1B backup-protected remediation (`f3b19c4d2e10`), 3.1C company discovery/priority/verification engine & 25-company controlled pilot (`a4c8d1e2b709`), and 3.1D dataset intelligence, seed matching/rollback importer, 19-platform honest ATS matrix, onboarding checklist, outreach drafts, and `/admin/acquisition` UI (`c2e4f8a1d309`, recovered & completed by Codex after Antigravity credit pause) while leaving `automation_enabled=0`, `auto_publish=0`, `0` sources authorized for collection/publication, and port `8765` untouched. Wait for explicit founder approval before Phase 3.1E manual/licensed seed imports, next verification batches, ATS vacancy collection, or automation. |
| Export explicit summaries and reviewed paths only | Diffs, runtime records, arbitrary filenames and logs may contain private material. | Inspect summaries locally. A private temporary index supports a dry run with no staging in the real checkout. |
| Use project rules and skills in Antigravity 2.42.0 | The installed App supports workspace skills and marks older workflow files as deprecated. | Keep shared [instructions](../AGENTS.md) and [handover](../HANDOVER.md) usable outside this App. |
| Defer the public data projection | Desktop availability cannot support an always-on public website. | [Incremental synchronization](DEPLOYMENT.md) is a proposal. No cloud activation or billing is implied. |

When a decision changes, record the date, reason, affected files, migration impact, risks, approval and verification. Preserve the earlier decision in [history](PROJECT_HISTORY.md).

## 3.1E controlled pilot

An operator-curated fact can seed a website candidate. Website access or platform detection never implies vacancy rights. An operator records a grant separately from the correspondence log. Authorize one exact employer endpoint and recheck permission on every scan and save. Keep seed provenance when verification updates a candidate. Use the existing acquisition view and batch audit. This requires no new service, scheduled task or migration.

## 3.1F private localhost vs public commercial export split

Documented developer APIs (`#100` Remotive, `#101` Remote OK, `#102` Himalayas, `#103` Arbeitnow) grant free non-commercial GET access with attribution and direct backlinks while prohibiting third-party commercial syndication. Coupling localhost display to `commercial_reuse_allowed` blocked every useful vacancy feed. Phase 3.1F introduces explicit SQL-enforced visibility separation (`Permission.local_display_allowed` + `Job.visibility_scope='private_local'` vs `'public_export'`), allowing localhost research and browsing without exposing non-commercial jobs on public APIs, exports, or future cloud sync (`e7b2c9a4d510`).

## 21 December 2026 · Phase 3.1G

The founder approved continuous private scanning and the prior 52-file checkpoint. The commercial scheduler also permits tasks outside job collection, so a separate private queue shares its event loop, memory guard and emergency stop. A database-specific ownership lock prevents two backends from recovering the same queue. The approved API set has persistent per-endpoint cooldowns. A single current window per source bounds memory and traffic. Deduplication is incremental and SQLite triggers index each new record in the same transaction. This can miss very short-lived jobs between windows. No permission to publish, contact employers, pay for APIs or deploy was added.

Use provider posting timestamps for recency and keep discovery and activation independent. Report unknown locations separately. A country-specific result can include multiple eligible countries. Company headquarters and applicant preferences never supply a missing workplace. See [test evidence](TEST_REPORT.md) and [source terms](SOURCE_REGISTRY.md).

## Private source expansion

Prefer fixed public developer endpoints with explicit reuse evidence over unreviewed employer routes. A country query supplies no location evidence by itself. Company sector defaults do not establish private ownership. Stream home totals through the same eligibility rules as search. Keep candidate-only endpoints in review and private jobs out of public projections.

## Local roadmap decisions

- Retain private browser bookmarks alongside per-account tracking. Store job identifiers in personal data. Recheck job visibility at read time.
- Use a standalone local role command. No public registration can choose the operator role. Ordinary member access does not authorize case review or editorial changes.
- Keep account expiry, usage counters and simulated order state server-side. Replacement login revokes older sessions. Only explicit, local transactions can simulate renewal.
- Derive sitemap job entries and metadata from the existing public projection. Keep private feed content out of structured data and use a loopback canonical origin during development.
