# Private domain impact review

The [local block report](http://localhost:3000/admin/blocks) is the current source of truth. Open a domain to see its original reason, timestamp, source IDs, matched records, enabled state, grant flags, expiry, revocation and evidence. Raw operator-entered notes are kept in the private database. The saved reasons were short strings with no clear business rationale. The application does not infer why the operator entered them.

## Reconciliation

Two SQLite backups were restored separately and checked with the visibility rules at their snapshot times. Both contained 1,716 jobs and matching FTS counts. The first, taken on 21 December 2026 at 16:57 UTC, had 1,651 visible jobs and no blocks. The second, at 17:11 UTC, had 686 visible jobs. The three blocks hid 965 listings. The 700 snapshot was taken after 12 more feed records and two state notices became searchable. Later the private worker saved 210 additional records from Arbeitnow. Two reviewed central notices brought the observed count to 912.

| Domain | Blocked on 21 December 2026 UTC | Source | Initially hidden | Still otherwise eligible at review |
|---|---|---|---:|---:|
| devglobaljobs.com | 17:00:16 | Dev Global Jobs global and India | 443 | 443 |
| himalayas.app | 17:01:03 | Himalayas API and regional endpoints | 332 | 331 |
| arbetsformedlingen.se | 17:04:41 | Arbetsförmedlingen JobSearch application domain | 190 | 190 |
| **Total** | | | **965** | **964** |

Recorded grants for the matched feeds allowed private collection, storage and local display. None granted commercial or public distribution. Blocks override these grants. A matched job can independently fail the current freshness, expiry or eligibility checks.

## How to review

The read-only endpoint counts the same private search predicate with all blocks present, then omits one block in a statement-scoped comparison. It also computes the combined effect separately to handle overlap. No unblocked records are returned. The totals can change as jobs expire, permissions change or new jobs arrive.

Review each grant and original reason in the local panel before using the existing Unblock button on the corresponding row. The confirmation also covers subdomains. All three blocks were retained. This investigation made no requests to the excluded hosts.
