# India employer pilot · 20 December 2026

**Stopped after one pilot.** JobFinder can identify employers and their recruitment sites. No source demonstrated all rights needed for commercial vacancy collection. The operator must approve any outreach, expansion, live collection, publication or automation separately.

## Baseline and outcome

The starting checkout was clean at `b11bf093e7cc07df4801a49a7469092487dff754` on main. Alembic current and head both read `c2e4f8a1d309`. No schema changes were necessary. The requested baseline matched the live database and 82 tests passed. Historical handovers predated two operator toggles and two reopened records.

| Measure | Before | After |
|---|---:|---:|
| Companies | 10,053 | 10,080 |
| Missing website seeds | 10,049 | 10,044 |
| Verified websites | 2 | 32 |
| Verified recruitment pages | 2 | 24 |
| Employers with verified recruitment pages | 2 | 21 |
| Seed rows applied | 0 | 32 |
| Registry sources / disabled | 58 / 56 | 99 / 99 |
| Permission records / usable collection endpoints | 57 / 0 | 87 / 0 |
| Unsent permission drafts | 0 | 32 |
| Canonical vacancies / preview rows | 64 / 176 | 64 / 176 |
| Pending / quarantined / rejected | 58 / 3 / 3 | 56 / 3 / 5 |
| Eligible to publish / published | 0 / 0 | 0 / 0 |
| Dataset registry / ATS and format catalog / fixture-tested adapters | 15 / 19 / 12 | 15 / 19 / 12 |

Rehearsed corrections on a restored copy. Review events 289–292 restored sources 57 and 58 to validated and disabled, then rejected two reopened non-vacancies. VuNet reserved rights and Torus prohibited reproduction. Neither provided a grant. The matching tool at `/jobs/matches` (60) and statistics at `/remote-work-statistics/jobs/countries` (64) still lacked individual requisitions and official application destinations. See the [source registry](SOURCE_REGISTRY.md). No records were deleted.

## What was imported

Screened 50 operator-selected employers. Used only original factual references checked against first-party HTTPS pages. Existing GLEIF CC0 identifiers, locations and legal names applied only to five exact registration matches. The batch permission records the founder's approval to import this original factual compilation locally. No website-content or vacancy license was assigned. Unsupported fields stayed blank. The 15-column source CSV and separate reviewed CSV are local under `data/pilot31e/`. Verification and ATS fields cannot confer trust on import.

The disposable dry run and the Acquisition Center preview agreed on 32 distinct rows, five exact matches, 27 new companies, zero ambiguous matches and zero row errors. The upload without a content type returned 415. Repeating it as an octet stream succeeded. All 32 applied rows have source URLs and evidence. The matched records were Acsia Technologies (Kerala), AgNext (Punjab), Aissel (Karnataka), Actis (Maharashtra) and Aliste (Uttar Pradesh). New rows use employer brands without inferring legal names or headquarters. The pilot did not establish coverage of every state or sector.

| Outcome | Employers |
|---|---|
| Verified site and at least one verified careers page | Acsia, Aissel, Actis, Wipro, Tech Mahindra, Mphasis, Tata Elxsi, Razorpay, Zerodha, Groww, PhonePe, CRED, TVS Motor, Maruti Suzuki, Hero MotoCorp, Mahindra, Lupin, Firstsource, WNS |
| Verified website only | AgNext, Aliste, Zoho, Persistent Systems, KPIT, Coforge, Ather Energy, Apollo Hospitals, Nykaa, Airtel, Delhivery |
| Identity review | Pine Labs and Blue Dart had inconsistent organization tokens. Neither was promoted. |

Checked linked career navigation and official subdomains. Actis and PhonePe each had a separately verified openings page. Tech Mahindra had two verified career destinations. Campus pages for Acsia and Mphasis lacked sufficient recruitment signals under the verifier. KPIT's graduate link remains unverified and its terms flag consent requirements. No dedicated internship, apprenticeship or recruitment notice passed verification. Persistent and Coforge career hosts timed out on robots checks. An Apollo link redirected outside the approved host. No vacancy details were harvested.

## Platform and permission evidence

| Signal | Evidence and disposition |
|---|---|
| SAP SuccessFactors | Wipro, Hero MotoCorp and Lupin career pages showed integration markers. No board ownership established. |
| Lever | CRED's career page contained a marker. No verified tenant. |
| Greenhouse | Razorpay and Groww linked to boards. The links remain unvisited candidates. |
| Keka | [AgNext](https://agnext.com/) linked to its named tenant. Candidate only. |
| Darwinbox | TVS Motor linked to an applicant portal. Candidate only. |

Five distinct provider signals across eight employers, zero verified vendor boards and zero authorized endpoints. The 19-entry catalog describes support. Keka and Darwinbox are link hints only. No new adapter was added. The 41 registry additions comprise 30 official hosts, seven career subdomains and four disabled vendor links.

Of 30 new employer policy records, 14 have policy page references and 16 have robots evidence only. Five policy pages flagged consent or reproduction restrictions (Tech Mahindra, Tata Elxsi, KPIT, Coforge and Mahindra). Rechecking the [AgNext terms](https://agnext.com/general-terms-and-conditions) resolved a public-domain keyword as a confidentiality exception, with no positive grant. Privacy notices, public access and robots rules supply no affirmative vacancy rights. None of the 87 permission records has a positive rights flag.

Saved one draft per verified employer, including the two pre-existing employers. Each asks for automated discovery, storage of factual metadata, original summaries, official application links, commercial use, attribution and refresh frequency with a proposed ceiling of one request per minute. The review caught a draft pointing at an unverified Keka link. It now references the verified employer site and the draft selector prefers verified pages scoped to the selected source. No recipient addresses, transmissions, automation, payments, publication or deployment.

## Network and safety

The request ledger charges 84 initial HTTP attempts, one direct official web reference and 81 verification and policy attempts. **166 of 200** counted, including 14 redirect responses, five transport failures and repeated robots and policy checks. The web reference was counted once at the tool boundary. Its internal transport is not observable. Repeated error notifications for the same numbered HTTP attempt were counted once. Four HTTP workers during screening, one for verification, no external browser. Elapsed pilot time was 591.41 seconds, including local review pauses. Local tests and the separate private repository synchronization are outside the research budget. No expansion or follow-up crawl.

Seventeen targets failed access checks. Four had unconfirmed DNS64 results (Infosys, TCS, Bajaj Auto, Flipkart), four crossed hosts (AIMDek, ICICI Bank, Kotak, Axis Bank), three had unavailable robots or TLS checks (Abyeti, HCLTech, Biocon), and six returned access restrictions (Swiggy, Meesho, HDFC Bank, Tata Motors, Dr. Reddy's, Sun Pharma). Cipla returned insufficient identity evidence. No bypasses. The 32 retained candidates reused the original homepage responses in memory.

Employer submissions with explicit permission are the preferred alternative. Existing GLEIF records supply legal identity only. A small, permitted Wikidata extract or a government file with verified reuse scope could be reviewed later. No portal reruns, proprietary directory copies, paid services or full dumps.

## Acceptance and handover

The existing [Acquisition Center](http://localhost:3000/admin/acquisition) shows the latest request budget, applied seeds, employer matches, verified pages, providers, active permissions, pending requests, collected vacancies, eligible records and rejections. Its counters exclude dry runs, preview rows and rolled-back imports. See [test results](TEST_REPORT.md), [feature inventory](FEATURE_INVENTORY.md) and [security controls](SECURITY.md).

Backups before and after the pilot restored into disposable SQLite files. All 31 tables matched each respective live snapshot row for row. Integrity and foreign keys passed. All 64 FTS documents matched their source records and all 64 individual public job endpoints returned 404. The public list returned zero items. No live vacancy sample or live normalization claim is possible. Those pathways were exercised with isolated fixtures.

The founder can review the 32 drafts and select the first employers for separately approved contact. Start with employers that have verified openings links, such as Actis and PhonePe. Obtain written terms and confirm the exact employer or board, endpoint, rate, attribution and expiry before considering another bounded sample. Keep acquisition paused until separately authorized.
