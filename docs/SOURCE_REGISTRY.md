# Source registry · 21 December 2026

Phase 3.1G has 107 registered endpoints and seven enrolled private schedules across four providers. The final section lists regional search definitions, rate policies and credit requirements. The earlier registry follows for provenance.

Phase 3.1F update against the local registry (`e7b2c9a4d510`). All 55 original candidate URLs remain present (`#1`–`#55`), alongside the Phase 3.1C–E employer/ATS registry rows (`#56`–`#99`) and five Phase 3.1F API endpoint records (`#100`–`#104`). Ninety-nine legacy/candidate rows plus `#104` USAJOBS Search API (awaiting free local credentials) remain disabled (`enabled=0`). Four documented public developer GET APIs (`#100`–`#103`) are approved strictly for **private localhost search and direct attribution (`private_local`)** with `republication_allowed=0` and `commercial_reuse_allowed=0`. See the [Phase 3.1E pilot report](PHASE_3_1E.md) and [Phase 3.1F local search report](PHASE_3_1F.md).

| Scope | Reachable | Restricted | Error or unreachable | Unchecked | Total |
|---|---:|---:|---:|---:|---:|
| Original candidate catalog | 36 | 15 | 4 | 0 | 55 |
| Phase 3.1E employer/ATS registry | 39 | 0 | 0 | 5 | 44 |
| Phase 3.1F API endpoints (`#100`–`#104`) | 4 | 0 | 0 | 1 | 5 |
| Entire local registry | 79 | 15 | 4 | 6 | 104 |

The method is a stored integration preference. Status and on/off are the registry fields. Last check is availability and UTC time, independent of the permission record. A restricted result can reflect a failed robots check even on a manual candidate. External search means link only. Manual-only sources must never be scheduled for scraping. No domain blocks were present at inspection.

The rights columns below use the order **collect / store / reuse / republish / commercial**. Zero means denied, one means the operator set the flag. No grant means no permission row. “Same URL” is the URL in that row’s source column, placed there by candidate seeding. Neither a URL nor a robots file establishes a license. All 55 permission rows have 10 requests per minute configured, no expiry date, and no browser permission. API and RSS hints are metadata, not grants. Robots values are the stored permission metadata and may predate the last health observation.

The two former pilot feed records (`#32` We Work Remotely and `#37` Himalayas) previously held affirmative collection/storage/reuse/republication flags backed solely by `/robots.txt` (`commercial=0`), and `#56` (`www.wellfound.com`) was an enabled manual duplicate. During Phase 3.1B remediation (`f3b19c4d2e10`), `#32` and `#37` were disabled (`validated · off`), reclassified to `evidence_quality='robots_only'`, and had their `/robots.txt`-backed permissions revoked (`0 / 0 / 0 / 0 / 0`) while retaining original evidence URLs; `#56` was disabled and marked `restricted · off` to match `#36`. The two employer sources below were temporarily enabled by operator toggles without grants. Phase 3.1E restored both to validated and disabled. Collection requires a documented grant for a specific reviewed endpoint. No legacy host maps automatically to a feed.

## Private Fresher

| ID | Source and registered URL | Kind and method | Registry | Rights | Evidence | Robots and hints | Last check (UTC) |
|---:|---|---|---|---|---|---|---|
| 1 | FreshersVoice · `https://www.freshersvoice.com/` | third_party · manual_only | validated · off | 0 / 0 / 0 / 0 / 0 | Same URL | allowed · RSS | reachable · 2026-12-19 15:07:27 |
| 2 | FreshersNow · `https://www.freshersnow.com/` | third_party · manual_only | validated · off | 0 / 0 / 0 / 0 / 0 | Same URL | partial · RSS | reachable · 2026-12-19 15:07:27 |
| 3 | OffCampusJobs4u · `https://offcampusjobs4u.com/` | third_party · manual_only | validated · off | 0 / 0 / 0 / 0 / 0 | Same URL | partial | reachable · 2026-12-19 15:07:29 |
| 4 | CampusToDrive · `https://campustodrive.com/` | third_party · manual_only | validated · off | 0 / 0 / 0 / 0 / 0 | Same URL | allowed · RSS | reachable · 2026-12-19 15:07:29 |
| 5 | FresherJobAlerts · `https://fresherjobalerts.com/` | third_party · manual_only | candidate · off | 0 / 0 / 0 / 0 / 0 | Same URL | unchecked | reachable · 2026-12-19 15:07:33 |
| 6 | ClassicJobs · `https://classicjobs.in/` | third_party · manual_only | candidate · off | 0 / 0 / 0 / 0 / 0 | Same URL | unchecked | reachable · 2026-12-19 15:07:33 |
| 7 | CareerForFreshers · `https://careerforfreshers.com/` | third_party · manual_only | candidate · off | 0 / 0 / 0 / 0 / 0 | Same URL | unchecked | reachable · 2026-12-19 15:07:35 |
| 8 | Freshersworld · `https://www.freshersworld.com/` | third_party · manual_only | candidate · off | 0 / 0 / 0 / 0 / 0 | Same URL | unchecked | reachable · 2026-12-19 15:07:36 |
| 9 | HireClap · `https://www.hireclap.com/` | third_party · manual_only | candidate · off | 0 / 0 / 0 / 0 / 0 | Same URL | unchecked | reachable · 2026-12-19 15:07:39 |
| 10 | PlacementDrive · `https://placementdrive.in/` | third_party · manual_only | validated · off | 0 / 0 / 0 / 0 / 0 | Same URL | partial · RSS | reachable · 2026-12-19 15:07:40 |
| 11 | Job4Freshers · `https://job4freshers.co.in/` | third_party · manual_only | validated · off | 0 / 0 / 0 / 0 / 0 | Same URL | partial · RSS | reachable · 2026-12-19 15:07:50 |
| 12 | JobUpdates · `https://jobupdates.in/` | third_party · manual_only | validated · off | 0 / 0 / 0 / 0 / 0 | Same URL | partial · RSS | reachable · 2026-12-19 15:07:50 |
| 13 | ConstructionPlacements · `https://www.constructionplacements.com/` | third_party · manual_only | candidate · off | 0 / 0 / 0 / 0 / 0 | Same URL | unchecked | reachable · 2026-12-19 15:07:50 |
| 14 | JobsCloud · `https://www.jobscloud.in/` | third_party · manual_only | candidate · off | 0 / 0 / 0 / 0 / 0 | Same URL | unchecked | error · 2026-12-19 15:07:49 · DNS failure |
| 15 | JobsKar · `https://www.jobskar.com/` | third_party · manual_only | candidate · off | 0 / 0 / 0 / 0 / 0 | Same URL | unreachable | restricted · 2026-12-19 15:08:05 · robots unavailable |

## Government

| ID | Source and registered URL | Kind and method | Registry | Rights | Evidence | Robots and hints | Last check (UTC) |
|---:|---|---|---|---|---|---|---|
| 16 | FreeJobAlert · `https://www.freejobalert.com/` | third_party · manual_only | validated · off | 0 / 0 / 0 / 0 / 0 | Same URL | partial · RSS | reachable · 2026-12-19 15:07:56 |
| 17 | SarkariResult · `https://www.sarkariresult.com/` | third_party · manual_only | candidate · off | 0 / 0 / 0 / 0 / 0 | Same URL | unchecked | reachable · 2026-12-19 15:07:57 |
| 18 | SarkariExam · `https://www.sarkariexam.com/` | third_party · manual_only | validated · off | 0 / 0 / 0 / 0 / 0 | Same URL | partial · RSS | reachable · 2026-12-19 15:07:57 |
| 19 | IndGovtJobs · `https://www.indgovtjobs.in/` | third_party · manual_only | validated · off | 0 / 0 / 0 / 0 / 0 | Same URL | partial · RSS | reachable · 2026-12-19 15:08:03 |
| 20 | RecruitmentGuru · `https://www.recruitment.guru/` | third_party · manual_only | candidate · off | 0 / 0 / 0 / 0 / 0 | Same URL | unchecked | reachable · 2026-12-19 15:08:08 |
| 21 | Adda247 Jobs · `https://www.adda247.com/jobs/` | third_party · manual_only | validated · off | 0 / 0 / 0 / 0 / 0 | Same URL | partial | reachable · 2026-12-19 15:08:03 |
| 22 | Testbook Jobs · `https://testbook.com/` | third_party · manual_only | validated · off | 0 / 0 / 0 / 0 / 0 | Same URL | partial | reachable · 2026-12-19 15:08:09 |
| 23 | MahaBharti · `https://mahabharti.in/` | third_party · manual_only | validated · off | 0 / 0 / 0 / 0 / 0 | Same URL | allowed · RSS | reachable · 2026-12-19 15:08:10 |
| 24 | MahaNMK · `https://www.mahanmk.com/` | third_party · manual_only | validated · off | 0 / 0 / 0 / 0 / 0 | Same URL | partial · RSS | error · 2026-12-19 15:08:06 · cross-host redirect |
| 25 | MajhiNaukri · `https://majhinaukri.in/` | third_party · manual_only | validated · off | 0 / 0 / 0 / 0 / 0 | Same URL | partial · RSS | reachable · 2026-12-19 15:08:12 |
| 26 | Employment News India · `https://employmentnews.gov.in/` | official · manual_only | candidate · off | 0 / 0 / 0 / 0 / 0 | Same URL | unchecked | reachable · 2026-12-19 15:08:14 |
| 27 | National Career Service · `https://www.ncs.gov.in/` | official · manual_only | candidate · off | 0 / 0 / 0 / 0 / 0 | Same URL | unchecked | error · 2026-12-19 15:08:10 · cross-host redirect |
| 28 | Apprenticeship India · `https://www.apprenticeshipindia.gov.in/` | official · manual_only | candidate · off | 0 / 0 / 0 / 0 / 0 | Same URL | unchecked | reachable · 2026-12-19 15:08:16 |
| 29 | AICTE Internship · `https://internship.aicte-india.org/` | official · manual_only | candidate · off | 0 / 0 / 0 / 0 / 0 | Same URL | unchecked | reachable · 2026-12-19 15:08:17 |
| 30 | NATS Education Portal · `https://nats.education.gov.in/` | official · manual_only | candidate · off | 0 / 0 / 0 / 0 / 0 | Same URL | unchecked | reachable · 2026-12-19 15:08:19 |

## International

| ID | Source and registered URL | Kind and method | Registry | Rights | Evidence | Robots and hints | Last check (UTC) |
|---:|---|---|---|---|---|---|---|
| 31 | RemoteOK · `https://remoteok.com/` | api · api | validated · off | 0 / 0 / 0 / 0 / 0 | Same URL | partial · API | reachable · 2026-12-19 15:08:22 |
| 32 | We Work Remotely · `https://weworkremotely.com/` | rss · rss | validated · off | 0 / 0 / 0 / 0 / 0 (revoked) | https://weworkremotely.com/robots.txt (`robots_only`) | partial · RSS | reachable · 2026-12-19 15:08:24 |
| 33 | Remotive · `https://remotive.com/` | api · api | validated · off | 0 / 0 / 0 / 0 / 0 | Same URL | partial · API | reachable · 2026-12-19 15:08:25 |
| 34 | Working Nomads · `https://www.workingnomads.com/` | api · manual_only | candidate · off | 0 / 0 / 0 / 0 / 0 | Same URL | unchecked · API | reachable · 2026-12-19 15:08:33 |
| 35 | Jobspresso · `https://jobspresso.co/` | third_party · manual_only | validated · off | 0 / 0 / 0 / 0 / 0 | Same URL | partial · RSS | reachable · 2026-12-19 15:08:29 |
| 36 | Wellfound · `https://wellfound.com/` | third_party · external_search_link | restricted · off | 0 / 0 / 0 / 0 / 0 | Same URL | unchecked | restricted · 2026-12-19 15:08:24 |
| 37 | Himalayas · `https://himalayas.app/` | api · api | validated · off | 0 / 0 / 0 / 0 / 0 (revoked) | https://himalayas.app/robots.txt (`robots_only`) | partial · API | reachable · 2026-12-19 15:08:30 |
| 38 | Y Combinator Jobs · `https://www.ycombinator.com/jobs` | third_party · manual_only | candidate · off | 0 / 0 / 0 / 0 / 0 | Same URL | unchecked | reachable · 2026-12-19 15:08:31 |
| 39 | EURES Europe · `https://eures.europa.eu/` | official · manual_only | candidate · off | 0 / 0 / 0 / 0 / 0 | Same URL | unchecked | reachable · 2026-12-19 15:08:42 |
| 40 | Job Bank Canada · `https://www.jobbank.gc.ca/` | official · manual_only | candidate · off | 0 / 0 / 0 / 0 / 0 | Same URL | unchecked | unreachable · 2026-12-19 15:08:39 · invalid redirect target |
| 41 | USAJOBS · `https://www.usajobs.gov/` | api · api | validated · off | 0 / 0 / 0 / 0 / 0 | Same URL | partial · API | reachable · 2026-12-19 15:08:41 |
| 42 | UK Find a Job · `https://www.gov.uk/find-a-job` | official · manual_only | validated · off | 0 / 0 / 0 / 0 / 0 | Same URL | partial | reachable · 2026-12-19 15:08:42 |
| 43 | GulfTalent · `https://www.gulftalent.com/` | third_party · external_search_link | restricted · off | 0 / 0 / 0 / 0 / 0 | Same URL | partial | restricted · 2026-12-19 15:08:39 |
| 44 | Bayt · `https://www.bayt.com/` | third_party · external_search_link | restricted · off | 0 / 0 / 0 / 0 / 0 | Same URL | partial | restricted · 2026-12-19 15:08:39 |
| 45 | NaukriGulf · `https://www.naukrigulf.com/` | third_party · external_search_link | restricted · off | 0 / 0 / 0 / 0 / 0 | Same URL | unreachable | restricted · 2026-12-19 15:08:40 |

## Major Platform

| ID | Source and registered URL | Kind and method | Registry | Rights | Evidence | Robots and hints | Last check (UTC) |
|---:|---|---|---|---|---|---|---|
| 46 | LinkedIn Jobs · `https://www.linkedin.com/jobs/` | third_party · external_search_link | restricted · off | 0 / 0 / 0 / 0 / 0 | Same URL | disallowed | restricted · 2026-12-19 15:08:40 |
| 47 | Naukri · `https://www.naukri.com/` | third_party · external_search_link | restricted · off | 0 / 0 / 0 / 0 / 0 | Same URL | disallowed | restricted · 2026-12-19 15:08:40 |
| 48 | Indeed · `https://www.indeed.com/` | third_party · external_search_link | restricted · off | 0 / 0 / 0 / 0 / 0 | Same URL | unchecked | restricted · 2026-12-19 15:08:40 |
| 49 | foundit · `https://www.foundit.in/` | third_party · external_search_link | restricted · off | 0 / 0 / 0 / 0 / 0 | Same URL | unchecked | restricted · 2026-12-19 15:08:40 |
| 50 | Glassdoor · `https://www.glassdoor.com/` | third_party · external_search_link | restricted · off | 0 / 0 / 0 / 0 / 0 | Same URL | unchecked | restricted · 2026-12-19 15:08:40 |
| 51 | Internshala · `https://internshala.com/` | third_party · external_search_link | restricted · off | 0 / 0 / 0 / 0 / 0 | Same URL | unchecked | restricted · 2026-12-19 15:08:40 |
| 52 | Cutshort · `https://cutshort.io/` | third_party · external_search_link | restricted · off | 0 / 0 / 0 / 0 / 0 | Same URL | partial | restricted · 2026-12-19 15:08:40 |
| 53 | Hirist · `https://www.hirist.tech/` | third_party · external_search_link | restricted · off | 0 / 0 / 0 / 0 / 0 | Same URL | unchecked | restricted · 2026-12-19 15:08:40 |
| 54 | Instahyre · `https://www.instahyre.com/` | third_party · external_search_link | restricted · off | 0 / 0 / 0 / 0 / 0 | Same URL | allowed | restricted · 2026-12-19 15:08:40 |
| 55 | TimesJobs · `https://www.timesjobs.com/` | third_party · external_search_link | restricted · off | 0 / 0 / 0 / 0 / 0 | Same URL | partial | restricted · 2026-12-19 15:08:41 |

## Other

| ID | Source and registered URL | Kind and method | Registry | Rights | Evidence | Robots and hints | Last check (UTC) |
|---:|---|---|---|---|---|---|---|
| 56 | wellfound · `https://www.wellfound.com/` | official · manual_only | restricted · off | No grant | None | — | unchecked · never |

## Employer

| ID | Source and registered URL | Kind and method | Registry | Rights | Evidence | Robots and hints | Last check (UTC) |
|---:|---|---|---|---|---|---|---|
| 57 | VUNET SYSTEMS PRIVATE LIMITED (vunetsystems.com) · `https://vunetsystems.com/` | official · manual_only | validated · off | 0 / 0 / 0 / 0 / 0 | `https://vunetsystems.com/terms-of-service` (`terms_documented`) | allowed | reachable · 2026-12-19 17:05 · verified employer + careers + terms |
| 58 | TORUS DIGITAL PRIVATE LIMITED (www.torusdigital.com) · `https://www.torusdigital.com/` | official · manual_only | validated · off | 0 / 0 / 0 / 0 / 0 | `https://www.torusdigital.com/terms-and-conditions` (`terms_documented`) | partial | reachable · 2026-12-19 17:05 · verified employer + careers + terms |

## Phase 3.1E employer sites and unvisited board links

These are public registration URLs. Reachability of an employer website or career host does not validate its ATS tenant. An evidence URL records where policy information was found. No grants were inferred. For the two earlier employers, the relevant policy references are [VuNet terms](https://vunetsystems.com/terms-of-service) and [Torus terms](https://www.torusdigital.com/terms-and-conditions).

| ID | Source and registered URL | Kind and method | Registry | Rights | Evidence | Robots and hints | Last check (UTC) |
|---:|---|---|---|---|---|---|---|
| 59 | ACSIA TECHNOLOGIES PRIVATE LIMITED · `https://www.acsiatech.com/` | official · manual_only | validated · off | 0 / 0 / 0 / 0 / 0 | `https://www.acsiatech.com/terms-of-use/` | partial | reachable · 2026-12-20 16:15:52 |
| 60 | AGNEXT TECHNOLOGIES PRIVATE LIMITED · `https://agnext.com/` | official · manual_only | validated · off | 0 / 0 / 0 / 0 / 0 | `https://agnext.com/general-terms-and-conditions` | partial | reachable · 2026-12-20 16:16:06 |
| 61 | AISSEL TECHNOLOGIES PRIVATE LIMITED · `https://www.aissel.com/` | official · manual_only | validated · off | 0 / 0 / 0 / 0 / 0 | `https://www.aissel.com/privacy/` | partial | reachable · 2026-12-20 16:16:23 |
| 62 | ACTIS TECHNOLOGIES PRIVATE LIMITED · `https://www.actis.co.in/` | official · manual_only | validated · off | 0 / 0 / 0 / 0 / 0 | `https://www.actis.co.in/robots.txt` | partial | reachable · 2026-12-20 16:16:41 |
| 63 | ALISTE TECHNOLOGIES PRIVATE LIMITED · `https://www.alistetechnologies.com/` | official · manual_only | validated · off | 0 / 0 / 0 / 0 / 0 | `https://www.alistetechnologies.com/robots.txt` | partial | reachable · 2026-12-20 16:16:41 |
| 64 | Wipro · `https://careers.wipro.com/` | ats · manual_only | validated · off | No grant | None | — | reachable · 2026-12-20 16:16:52 |
| 65 | Wipro · `https://www.wipro.com/` | official · manual_only | validated · off | 0 / 0 / 0 / 0 / 0 | `https://www.wipro.com/about-us/privacy-at-wipro/` | partial | reachable · 2026-12-20 16:16:52 |
| 66 | Tech Mahindra · `https://www.techmahindra.com/` | official · manual_only | validated · off | 0 / 0 / 0 / 0 / 0 | `https://www.techmahindra.com/terms-of-use/` | partial | reachable · 2026-12-20 16:17:04 |
| 67 | Tech Mahindra · `https://careers.techmahindra.com/` | official · manual_only | validated · off | No grant | None | — | reachable · 2026-12-20 16:17:04 |
| 68 | Zoho · `https://www.zoho.com/` | official · manual_only | validated · off | 0 / 0 / 0 / 0 / 0 | `https://www.zoho.com/robots.txt` | partial | reachable · 2026-12-20 16:17:05 |
| 69 | Persistent Systems · `https://www.persistent.com/` | official · manual_only | validated · off | 0 / 0 / 0 / 0 / 0 | `https://www.persistent.com/robots.txt` | partial | reachable · 2026-12-20 16:17:17 |
| 70 | Mphasis · `https://careers.mphasis.com/` | official · manual_only | validated · off | No grant | None | — | reachable · 2026-12-20 16:17:24 |
| 71 | Mphasis · `https://www.mphasis.com/` | official · manual_only | validated · off | 0 / 0 / 0 / 0 / 0 | `https://www.mphasis.com/home/terms-of-Use.html` | partial | reachable · 2026-12-20 16:17:24 |
| 72 | Tata Elxsi · `https://www.tataelxsi.com/` | official · manual_only | validated · off | 0 / 0 / 0 / 0 / 0 | `https://www.tataelxsi.com/terms-of-use` | partial | reachable · 2026-12-20 16:17:29 |
| 73 | KPIT Technologies · `https://www.kpit.com/` | official · manual_only | validated · off | 0 / 0 / 0 / 0 / 0 | `https://www.kpit.com/terms-of-uses/` | partial | reachable · 2026-12-20 16:17:34 |
| 74 | Coforge · `https://www.coforge.com/` | official · manual_only | validated · off | 0 / 0 / 0 / 0 / 0 | `https://www.coforge.com/terms-use` | partial | reachable · 2026-12-20 16:17:51 |
| 75 | Razorpay · `https://razorpay.com/` | official · manual_only | validated · off | 0 / 0 / 0 / 0 / 0 | `https://razorpay.com/robots.txt` | partial | reachable · 2026-12-20 16:18:16 |
| 76 | Zerodha · `https://careers.zerodha.com/` | official · manual_only | validated · off | No grant | None | — | reachable · 2026-12-20 16:18:23 |
| 77 | Zerodha · `https://zerodha.com/` | official · manual_only | validated · off | 0 / 0 / 0 / 0 / 0 | `https://zerodha.com/terms-and-conditions/` | partial | reachable · 2026-12-20 16:18:23 |
| 78 | Groww · `https://groww.in/` | official · manual_only | validated · off | 0 / 0 / 0 / 0 / 0 | `https://groww.in/pages/terms-and-conditions-groww` | partial | reachable · 2026-12-20 16:18:30 |
| 79 | PhonePe · `https://www.phonepe.com/` | official · manual_only | validated · off | 0 / 0 / 0 / 0 / 0 | `https://www.phonepe.com/robots.txt` | partial | reachable · 2026-12-20 16:18:55 |
| 80 | CRED · `https://careers.cred.club/` | ats · ats_api | validated · off | No grant | None | — | reachable · 2026-12-20 16:19:01 |
| 81 | CRED · `https://cred.club/` | official · manual_only | validated · off | 0 / 0 / 0 / 0 / 0 | `https://cred.club/robots.txt` | allowed | reachable · 2026-12-20 16:19:01 |
| 82 | TVS Motor Company · `https://www.tvsmotor.com/` | official · manual_only | validated · off | 0 / 0 / 0 / 0 / 0 | `https://www.tvsmotor.com/robots.txt` | partial | reachable · 2026-12-20 16:19:15 |
| 83 | Maruti Suzuki · `https://www.marutisuzuki.com/` | official · manual_only | validated · off | 0 / 0 / 0 / 0 / 0 | `https://www.marutisuzuki.com/robots.txt` | partial | reachable · 2026-12-20 16:19:22 |
| 84 | Hero MotoCorp · `https://jobs.heromotocorp.com/` | ats · manual_only | validated · off | No grant | None | — | reachable · 2026-12-20 16:19:29 |
| 85 | Hero MotoCorp · `https://www.heromotocorp.com/` | official · manual_only | validated · off | 0 / 0 / 0 / 0 / 0 | `https://www.heromotocorp.com/robots.txt` | partial | reachable · 2026-12-20 16:19:29 |
| 86 | Mahindra · `https://www.mahindra.com/` | official · manual_only | validated · off | 0 / 0 / 0 / 0 / 0 | `https://www.mahindra.com/terms-of-use` | partial | reachable · 2026-12-20 16:19:35 |
| 87 | Ather Energy · `https://www.atherenergy.com/` | official · manual_only | validated · off | 0 / 0 / 0 / 0 / 0 | `https://www.atherenergy.com/robots.txt` | partial | reachable · 2026-12-20 16:19:42 |
| 88 | Apollo Hospitals · `https://www.apollohospitals.com/` | official · manual_only | validated · off | 0 / 0 / 0 / 0 / 0 | `https://www.apollohospitals.com/robots.txt` | partial | reachable · 2026-12-20 16:19:48 |
| 89 | Lupin · `https://careers.lupin.com/` | ats · manual_only | validated · off | No grant | None | — | reachable · 2026-12-20 16:19:58 |
| 90 | Lupin · `https://www.lupin.com/` | official · manual_only | validated · off | 0 / 0 / 0 / 0 / 0 | `https://www.lupin.com/privacy-policy` | partial | reachable · 2026-12-20 16:19:58 |
| 91 | Firstsource · `https://www.firstsource.com/` | official · manual_only | validated · off | 0 / 0 / 0 / 0 / 0 | `https://www.firstsource.com/legal/cookie-policy` | allowed | reachable · 2026-12-20 16:20:05 |
| 92 | WNS · `https://www.wns.com/` | official · manual_only | validated · off | 0 / 0 / 0 / 0 / 0 | `https://www.wns.com/robots.txt` | partial | reachable · 2026-12-20 16:20:20 |
| 93 | Nykaa · `https://www.nykaa.com/` | official · manual_only | validated · off | 0 / 0 / 0 / 0 / 0 | `https://www.nykaa.com/robots.txt` | partial | reachable · 2026-12-20 16:20:21 |
| 94 | Airtel · `https://www.airtel.in/` | official · manual_only | validated · off | 0 / 0 / 0 / 0 / 0 | `https://www.airtel.in/robots.txt` | partial | reachable · 2026-12-20 16:20:22 |
| 95 | Delhivery · `https://www.delhivery.com/` | official · manual_only | validated · off | 0 / 0 / 0 / 0 / 0 | `https://www.delhivery.com/robots.txt` | partial | reachable · 2026-12-20 16:20:22 |
| 96 | AGNEXT TECHNOLOGIES PRIVATE LIMITED · `https://agnext.keka.com/careers` | ats · manual_only | candidate · off | No grant | None | — | unchecked · never |
| 97 | Razorpay · `https://job-boards.greenhouse.io/razorpaysoftwareprivatelimited` | ats · manual_only | candidate · off | No grant | None | — | unchecked · never |
| 98 | Groww · `https://job-boards.eu.greenhouse.io/groww` | ats · manual_only | candidate · off | No grant | None | — | unchecked · never |
| 99 | TVS Motor Company · `https://tvsmsampark.darwinbox.in/ms/candidatev2/5ffc190a05f27/careers/allJobs` | ats · manual_only | candidate · off | No grant | None | — | unchecked · never |

## Phase 3.1F documented public API endpoints (`private_local` only)

Rights below extend the display tuple to **collect / store / local_display / reuse / republish / commercial**. `#100`–`#103` carry explicit GET developer API terms permitting attributed local developer search while forbidding third-party commercial syndication (`republish=0 / commercial=0`). `#104` uses US OPM Public Domain terms (`17 U.S.C. 105`) and stays disabled pending free `USAJOBS_API_KEY` + `USAJOBS_USER_AGENT` env credentials.

| ID | Source and registered URL | Kind and method | Registry | Rights (`c/s/l/r/p/m`) | Evidence | Robots and hints | Last check (UTC) |
|---:|---|---|---|---|---|---|---|
| 100 | Remotive Public API · `https://remotive.com/api/remote-jobs` | api · api | approved · on | 1 / 1 / 1 / 1 / 0 / 0 | `https://remotive.com/api/remote-jobs#legal-notice` (`terms_documented`) | allowed · API | reachable · 2026-12-20 17:08:27 |
| 101 | Remote OK Public API · `https://remoteok.com/api` | api · api | approved · on | 1 / 1 / 1 / 1 / 0 / 0 | `https://remoteok.com/api#legal` (`terms_documented`) | allowed · API | reachable · 2026-12-20 17:08:32 |
| 102 | Himalayas Public API · `https://himalayas.app/jobs/api` | api · api | approved · on | 1 / 1 / 1 / 1 / 0 / 0 | `https://himalayas.app/terms` (`terms_documented`) | allowed · API | reachable · 2026-12-20 17:08:33 |
| 103 | Arbeitnow Public API · `https://www.arbeitnow.com/api/job-board-api` | api · api | approved · on | 1 / 1 / 1 / 1 / 0 / 0 | `https://www.arbeitnow.com/api/job-board-api` (`terms_documented`) | allowed · API | reachable · 2026-12-20 17:08:38 |
| 104 | USAJOBS Search API · `https://data.usajobs.gov/api/search` | api · api | validated · off | 0 / 1 / 1 / 1 / 0 / 0 | `https://developer.usajobs.gov/API-Reference/GET-api-Search` (`terms_documented`) | partial · API | unchecked · never |

For updates, read current public URLs and structured flags in local read-only mode. Verify catalog membership by normalized URL. Review any new host, path, evidence or restriction for privacy before documenting it. Do not export raw permission notes, internal records, personal contacts or query strings. Keep historical probe evidence separate from later health checks. See [the Phase 3.1 read-only audit](PHASE_3_1_AUDIT.md) for the per-source rights and verification gap assessment of `#32`, `#37`, `#56`, `#57`, and `#58`, and [the Phase 3.1F report](PHASE_3_1F.md) for `#100`–`#104`.

## Phase 3.1G · 21 December 2026

| ID | Search endpoint | Scope | Local poll minimum |
|---|---|---|---|
| 105 | Himalayas India · `https://himalayas.app/jobs/api/search?country=IN&exclude_worldwide=true&sort=recent` | Local only | 360 min |
| 106 | Himalayas UAE · `https://himalayas.app/jobs/api/search?country=AE&exclude_worldwide=true&sort=recent` | Local only | 360 min |
| 107 | Himalayas Saudi Arabia · `https://himalayas.app/jobs/api/search?country=SA&exclude_worldwide=true&sort=recent` | Local only | 360 min |

The private scheduler has seven endpoint grants across four providers. Every scan rechecks the live source, permission fingerprint, expiry, revocation, host, block list, robots rules and private reuse. Only official API endpoints are in scope. A published numerical quota and a local polling interval have different meanings.

| Feed | Conditions checked | Local minimum |
|---|---|---|
| 100 [Remotive](https://github.com/remotive-com/remote-jobs-api) | Up to four daily reads recommended. More than two requests per minute can be blocked. Maintain the direct job link and credit. Respect the 24-hour delay. No third-party submission or signup wall. | 360 min |
| 101 [Remote OK](https://remoteok.com/faq) and [JSON notice](https://remoteok.com/api) | Official unauthenticated aggregation feed. Credit Remote OK visibly and link directly to the original posting without nofollow. No numerical poll quota found in the FAQ. | 60 min |
| 102 and 105–107 [Himalayas](https://himalayas.app/api) and [clause 30A](https://himalayas.app/terms) | Public API for automation and private dashboards. Preserve applicationLink, link and credit Himalayas, remove expired jobs and exclude onward feeds and structured-data export. Unkeyed limits are lower than keyed quotas and unspecified. Respect 429 and cached results. Up to 20 rows per window. | 120 min browse, 360 min per regional query |
| 103 [Arbeitnow](https://www.arbeitnow.com/blog/job-board-api) and [API metadata](https://www.arbeitnow.com/api/job-board-api) | Developer aggregation, hourly updates, up to 300 jobs per page, including UK and European listings. Direct attributed links. No numerical request quota found in the guide. Commercial use requires a separate arrangement. | 60 min |
| 104 [USAJOBS access](https://developer.usajobs.gov/guides/authentication), [limits](https://developer.usajobs.gov/guides/rate-limiting) and [terms](https://developer.usajobs.gov/guides/terms-of-service) | Disabled pending registration. Public Search results have an open data license subject to exceptions. Limit here to one page of 100 public announcements, below 500 per page and 10,000 per query. Show source and link. JobFinder is independent of OPM. | 360 min if enrolled |

No Indian employer or government job portal acquired a new collection grant. NCS and Employment News remain reference or manual paths. [Adzuna](https://developer.adzuna.com/docs/terms_of_service) has separate registration, attribution and commercial trial conditions. Do not assume ongoing rights. The country searches use provider eligibility, including multi-country roles. A country filter does not establish company nationality or an in-country workplace.

## Phase 3.1H · 21 December 2026

| ID | Reviewed endpoint | Scope | Minimum |
|---|---|---|---|
| 108 | Dev Global Jobs · India · `https://devglobaljobs.com/api/v1/jobs?limit=100&country=in` | Local only | 180 min |
| 109 | Jobicy · `https://jobicy.com/api/jobs?count=100` | Local only | 120 min |
| 110 | Dev Global Jobs · `https://devglobaljobs.com/api/v1/jobs?limit=100` | Local only | 180 min |
| 111 | Arbetsförmedlingen · JobSearch · `https://jobsearch.api.jobtechdev.se/search?limit=100&offset=0` | Local only | 180 min |
| 112 | Himalayas remote · JP · `https://himalayas.app/jobs/api/search?country=JP&exclude_worldwide=true&sort=recent` | Local only | 360 min |
| 113 | Himalayas remote · SG · `https://himalayas.app/jobs/api/search?country=SG&exclude_worldwide=true&sort=recent` | Local only | 360 min |
| 114 | Himalayas remote · QA · `https://himalayas.app/jobs/api/search?country=QA&exclude_worldwide=true&sort=recent` | Local only | 360 min |
| 115 | Himalayas remote · ZA · `https://himalayas.app/jobs/api/search?country=ZA&exclude_worldwide=true&sort=recent` | Local only | 360 min |
| 116 | Himalayas remote · NG · `https://himalayas.app/jobs/api/search?country=NG&exclude_worldwide=true&sort=recent` | Local only | 360 min |
| 117 | Himalayas remote · KE · `https://himalayas.app/jobs/api/search?country=KE&exclude_worldwide=true&sort=recent` | Local only | 360 min |
| 118 | Himalayas remote · BR · `https://himalayas.app/jobs/api/search?country=BR&exclude_worldwide=true&sort=recent` | Local only | 360 min |
| 119 | Himalayas remote · US · `https://himalayas.app/jobs/api/search?country=US&exclude_worldwide=true&sort=recent` | Local only | 360 min |
| 120 | Himalayas remote · GB · `https://himalayas.app/jobs/api/search?country=GB&exclude_worldwide=true&sort=recent` | Local only | 360 min |
| 121 | Himalayas remote · CA · `https://himalayas.app/jobs/api/search?country=CA&exclude_worldwide=true&sort=recent` | Local only | 360 min |
| 122 | Himalayas remote · AU · `https://himalayas.app/jobs/api/search?country=AU&exclude_worldwide=true&sort=recent` | Local only | 360 min |
| 123 | Himalayas remote · DE · `https://himalayas.app/jobs/api/search?country=DE&exclude_worldwide=true&sort=recent` | Local only | 360 min |
| 124 | Himalayas remote · FR · `https://himalayas.app/jobs/api/search?country=FR&exclude_worldwide=true&sort=recent` | Local only | 360 min |
| 125 | Himalayas remote · AR · `https://himalayas.app/jobs/api/search?country=AR&exclude_worldwide=true&sort=recent` | Local only | 360 min |
| 126 | Himalayas remote · CO · `https://himalayas.app/jobs/api/search?country=CO&exclude_worldwide=true&sort=recent` | Local only | 360 min |
| 127 | Himalayas remote · PH · `https://himalayas.app/jobs/api/search?country=PH&exclude_worldwide=true&sort=recent` | Local only | 360 min |
| 128 | Himalayas remote · ID · `https://himalayas.app/jobs/api/search?country=ID&exclude_worldwide=true&sort=recent` | Local only | 360 min |
| 129 | Himalayas remote · MX · `https://himalayas.app/jobs/api/search?country=MX&exclude_worldwide=true&sort=recent` | Local only | 360 min |
| 130 | Himalayas remote · NL · `https://himalayas.app/jobs/api/search?country=NL&exclude_worldwide=true&sort=recent` | Local only | 360 min |
| 131 | Himalayas remote · ES · `https://himalayas.app/jobs/api/search?country=ES&exclude_worldwide=true&sort=recent` | Local only | 360 min |

- [Dev Global Jobs developer terms](https://devglobaljobs.com/developers) permit free internal and research use. Show [Powered by Dev Global Jobs](https://devglobaljobs.com) alongside direct posting links. Limit to six requests per minute across both queries, below the published 120. First three India pages and first two global pages at most, 100 rows each. No commercial redistribution.
- [Jobicy API and fair use](https://jobicy.com/jobs-rss-feed) allow internal caching and display with credit and the returned posting link. Public delayed seven-day window, up to two pages via opaque cursor. Six requests per minute here. Synchronize up to four batches of 100 active IDs per cycle with the free `/api/jobs/status` path. Confirmed closures expire, unknown IDs are rechecked. Never request paid ATS URLs.
- [Swedish Public Employment Service JobSearch](https://data.jobtechdev.se/dataservice/jobsearch/) is CC0. Allow up to two pages per interval, four requests per minute locally, official Platsbanken links only. No higher entitlement assumed. Skip removed advertisements and convert Stockholm timestamps to UTC. Employer contact objects are discarded.
- [Himalayas search](https://himalayas.app/docs/remote-jobs-api) follows [the existing API agreement](https://himalayas.app/terms). Two requests per minute shared across the host, one recent window per country every six hours. Filter parameters never supply missing location evidence.

### Reviews held

[National Career Service](https://www.ncs.gov.in/pages/govt-job-vacancies.aspx) and [Employment News](https://employmentnews.gov.in/NewEmp/AllJobs.aspx?k=All) remain external references. No verified active Indian government vacancy feed with both scheduled collection and local reuse rights was located. Do not turn aggregate open data into jobs. [Youth4work](https://blogs.youth4work.com/knowledgebase/free-jobs-api-india/) documents search but ongoing storage rights require clarification.

[Greenhouse](https://developers.greenhouse.io/job-board.html), [Lever](https://github.com/lever/postings-api), [Ashby](https://developers.ashbyhq.com/docs/public-job-posting-api) and [SmartRecruiters](https://developers.smartrecruiters.com/docs/posting-api) expose employer publishing interfaces. No new independent employer grant was established. Workday, SAP, [Keka](https://developers.keka.com/reference/get_v1-hire-jobs), Darwinbox and other ATS tenants still require identity and use evidence. [Oracle](https://docs.oracle.com/en/cloud/saas/human-resources/farws/api-recruiting-ce-job-requisitions.html) marks its Recruiting CE REST resource internal. JobFinder excludes that resource and accepts only expressly authorized structured boards. Existing [Arbeitnow](https://www.arbeitnow.com/blog/job-board-api) coverage includes ATS-origin listings without any direct tenant entitlement.


## Private recruitment source review · 22 December 2026

The [operator guide](GOVERNMENT_RECRUITMENT.md) records the selected grants and holds. The following are public source references only. Seventy new registry rows and ten existing endpoints make up the eighty Indian candidates and reviewed sources. A regional portal or a directory entry is a lead, and does not establish active vacancies or permission. The administration view also includes the existing Swedish schedule.

| ID | Public reference | Candidate type | Local handling |
|---|---|---|---|
| 132 | Andhra Pradesh PSC `https://psc.ap.gov.in/` | official | Review only |
| 133 | Arunachal Pradesh PSC `https://appsc.gov.in/` | official | Review only |
| 134 | Assam PSC `https://apsc.nic.in/` | official | Review only |
| 135 | Bihar PSC `https://bpsc.bihar.gov.in/` | official | Review only |
| 136 | Chhattisgarh PSC `https://psc.cg.gov.in/` | official | Review only |
| 137 | Goa PSC `https://gpsc.goa.gov.in/` | official | Review only |
| 138 | Gujarat PSC `https://gpsc.gujarat.gov.in/` | official | Review only |
| 139 | Haryana PSC `https://hpsc.gov.in/` | official | Review only |
| 140 | Himachal Pradesh PSC `https://hppsc.hp.gov.in/` | official | Review only |
| 141 | Jharkhand PSC `https://www.jpsc.gov.in/` | official | Review only |
| 142 | Karnataka PSC `https://kpsc.kar.nic.in/` | official | Review only |
| 143 | Kerala PSC `https://www.keralapsc.gov.in/` | official | Review only |
| 144 | Madhya Pradesh PSC `https://mppsc.mp.gov.in/` | official | Review only |
| 145 | Maharashtra PSC `https://mpsc.gov.in/` | official | Review only |
| 146 | Manipur PSC `https://mpscmanipur.gov.in/` | official | Review only |
| 147 | Meghalaya PSC `https://mpsc.meghalaya.gov.in/` | official | Review only |
| 148 | Mizoram PSC `https://mpsc.mizoram.gov.in/` | official | Review only |
| 149 | Nagaland PSC `https://npsc.nagaland.gov.in/` | official | Review only |
| 150 | Odisha PSC `https://www.opsc.gov.in/` | official | Review only |
| 151 | Punjab PSC `https://www.ppsc.gov.in/` | official | Review only |
| 152 | Rajasthan PSC `https://rpsc.rajasthan.gov.in/` | official | Review only |
| 153 | Sikkim PSC `https://spsc.sikkim.gov.in/` | official | Review only |
| 154 | Tamil Nadu PSC `https://www.tnpsc.gov.in/` | official | Review only |
| 155 | Telangana PSC `https://www.tgpsc.gov.in/` | official | Review only |
| 156 | Tripura PSC `https://tpsc.tripura.gov.in/` | official | Review only |
| 157 | Uttar Pradesh PSC `https://uppsc.up.nic.in/` | official | Review only |
| 158 | Uttarakhand PSC `https://psc.uk.gov.in/` | official | Review only |
| 159 | West Bengal PSC `https://psc.wb.gov.in/` | official | Review only |
| 160 | Andaman and Nicobar Islands recruitment `https://andaman.gov.in/` | official | Review only |
| 161 | Chandigarh recruitment `https://chandigarh.gov.in/` | official | Review only |
| 162 | Dadra and Nagar Haveli and Daman and Diu recruitment `https://ddd.gov.in/` | official | Review only |
| 163 | Delhi recruitment `https://dsssb.delhi.gov.in/` | official | Review only |
| 164 | Jammu and Kashmir PSC `https://jkpsc.nic.in/` | official | Review only |
| 165 | Ladakh recruitment `https://lssssb.ladakh.gov.in/` | official | Review only |
| 166 | Lakshadweep recruitment `https://lakshadweep.gov.in/` | official | Review only |
| 167 | Puducherry recruitment `https://recruitment.py.gov.in/` | official | Review only |
| 168 | UPSC `https://www.upsc.gov.in/advertisements/` | official | Review only |
| 169 | SSC `https://ssc.gov.in/home/notice-board` | official | Review only |
| 170 | IBPS `https://www.ibps.in/index.php/recruitment/` | official | Review only |
| 171 | SBI Careers `https://sbi.co.in/web/careers/current-openings` | official | Review only |
| 172 | RBI Careers `https://opportunities.rbi.org.in/` | official | Review only |
| 173 | Indian Railways `https://indianrailways.gov.in/` | official | Review only |
| 174 | Railway Recruitment Boards `https://www.rrbapply.gov.in/` | official | Review only |
| 175 | RRB Mumbai `https://www.rrbmumbai.gov.in/` | official | Review only |
| 176 | ISRO `https://www.isro.gov.in/Careers.html` | official | Review only |
| 177 | DRDO `https://drdo.gov.in/drdo/offerings/vacancies` | official | Review only |
| 178 | India Post `https://www.indiapost.gov.in/vacancies/recruitments` | official | Review only |
| 179 | Indian Army `https://joinindianarmy.nic.in/` | official | Review only |
| 180 | Indian Navy `https://www.joinindiannavy.gov.in/` | official | Review only |
| 181 | Indian Air Force `https://indianairforce.nic.in/` | official | Review only |
| 182 | Bombay High Court `https://bombayhighcourt.nic.in/recruitment.php` | official | Review only |
| 183 | Maharashtra Government `https://www.maharashtra.gov.in/` | official | Review only |
| 184 | Maharashtra Police `https://www.mahapolice.gov.in/` | official | Review only |
| 185 | Mumbai municipal corporation `https://portal.mcgm.gov.in/` | official | Review only |
| 186 | Maharashtra district recruitment `https://chhatrapatisambhajinagar.maharashtra.gov.in/en/notice_category/recruitment/` | official | Review only |
| 187 | Ahilyanagar recruitment `https://ahilyanagar.maharashtra.gov.in/en/notice_category/recruitment/` | official | Review only |
| 188 | Dharashiv recruitment `https://dharashiv.maharashtra.gov.in/notice_category/recruitment/` | official | Review only |
| 189 | AIIMS `https://www.aiimsexams.ac.in/` | official | Review only |
| 190 | ESIC `https://www.esic.gov.in/recruitments` | official | Review only |
| 191 | EPFO `https://www.epfindia.gov.in/site_en/Recruitments.php` | official | Review only |
| 192 | LIC `https://licindia.in/careers` | official | Review only |
| 193 | IIT Bombay `https://iitb.ac.in/career/apply` | official | Review only |
| 194 | IIT Mandi `https://iitmandi.ac.in/recruitments/teaching` | official | Review only |
| 195 | ONGC `https://ongcindia.com/web/eng/career/recruitment-policy` | official | Review only |
| 196 | BHEL `https://careers.bhel.in/` | official | Review only |
| 197 | Kendriya Vidyalaya Sangathan `https://kvsangathan.nic.in/` | official | Review only |
| 198 | NIA `https://www.nia.mha.gov.in/en/recruitment-notices` | official | Review only |
| 199 | SarkariMap `https://sarkarimap.org/` | third_party | Review only |
| 200 | Income Tax Department recruitment RSS `https://wm.incometaxindia.gov.in/recruitment-notices-rss-feed/-/asset_publisher/bxhj/rss` | rss | Hold for robots redirect |
| 201 | Goa Staff Selection Commission `https://gssc.goa.gov.in/recruitment/candidates/advertisements/` | official | Reviewed manual only |


## India expansion · 22 December 2026

The [recruitment guide](GOVERNMENT_RECRUITMENT.md) lists the reviewed source policies. These additional public references bring the registry to 557 distinct candidate URLs. Verification is limited to matching a public recruitment reference or an official directory. In particular, website availability, live openings and permission to automate require independent checks. The [railway directory](https://rpf.indianrailways.gov.in/RPF/PDF/Upcoming.pdf) lists 21 boards including Mumbai. See also the [Maharashtra district council directory](https://rdd.maharashtra.gov.in/en/zilla-parishad-office/). The local directory contains links only.

| ID | Public reference | Candidate type | Local handling |
|---|---|---|---|
| 202 | PIB Delhi · UPSC releases `https://www.pib.gov.in/` | official | First-party manual only |
| 203 | PIB Delhi · English RSS `https://pib.gov.in/RssMain.aspx?ModId=6&Lang=1&Regid=3` | rss | Robots hold |
| 204 | AIIMS Bhubaneswar `https://aiimsbhubaneswar.nic.in/recruitment-notice/` | official | Review only |
| 205 | AIIMS Bilaspur `https://www.aiimsbilaspur.edu.in/recruitment` | official | Review only |
| 206 | AIIMS Delhi `https://aiims.edu/index.php/en/notices/recruitment/aiims-recruitment` | official | Review only |
| 207 | AIIMS Kalyani `https://www.aiimskalyani.edu.in/recruitment/` | official | Review only |
| 208 | AIIMS Nagpur `https://aiimsnagpur.edu.in/recruitment` | official | Review only |
| 209 | AIIMS Patna `https://aiimspatna.edu.in/advertisement` | official | Review only |
| 210 | AIIMS Raipur `https://www.aiimsraipur.edu.in/user/vacancies-faculty.php?pst=intraextra` | official | Review only |
| 211 | AIIMS Rishikesh `https://aiimsrishikesh.edu.in/job-new.php` | official | Review only |
| 212 | Bharat Electronics · recruitment `https://bel-india.in/job-notifications/` | official | Review only |
| 213 | District Court · Ahmedabad-ccc `https://ahmedabad-ccc.dcourts.gov.in/notice-category/recruitments/` | official | Review only |
| 214 | District Court · Ahmedabad-rural `https://ahmedabad-rural.dcourts.gov.in/notice-category/recruitments/` | official | Review only |
| 215 | District Court · Amroha `https://amroha.dcourts.gov.in/notice-category/recruitments/` | official | Review only |
| 216 | District Court · Balangir `https://balangir.dcourts.gov.in/notice-category/recruitments/` | official | Review only |
| 217 | District Court · Bengaluru `https://bengaluru.dcourts.gov.in/notice-category/recruitments/` | official | Review only |
| 218 | District Court · Bhandara `https://bhandara.dcourts.gov.in/notice-category/recruitments/` | official | Review only |
| 219 | District Court · Bhavnagar `https://bhavnagar.dcourts.gov.in/notice-category/recruitments/` | official | Review only |
| 220 | District Court · Bhopal `https://bhopal.dcourts.gov.in/notice-category/recruitments/` | official | Review only |
| 221 | District Court · Bhupalapally `https://bhupalapally.dcourts.gov.in/notice-category/recruitments/` | official | Review only |
| 222 | District Court · Bongaigaon `https://bongaigaon.dcourts.gov.in/notice-category/recruitments/` | official | Review only |
| 223 | District Court · Cccmumbai `https://cccmumbai.dcourts.gov.in/notice-category/recruitments/` | official | Review only |
| 224 | District Court · Chamarajanagara `https://chamarajanagara.dcourts.gov.in/online-recruitment/` | official | Review only |
| 225 | District Court · Chamoli `https://chamoli.dcourts.gov.in/notice-category/recruitments/` | official | Review only |
| 226 | District Court · Chandigarh `https://chandigarh.dcourts.gov.in/notice-category/recruitments/` | official | Review only |
| 227 | District Court · Chennai `https://chennai.dcourts.gov.in/notice-category/recruitments/` | official | Review only |
| 228 | District Court · Citycivilcourtcalcutta `https://citycivilcourtcalcutta.dcourts.gov.in/notice-category/recruitments/` | official | Review only |
| 229 | District Court · Cmmmumbai `https://cmmmumbai.dcourts.gov.in/notice-category/recruitment/` | official | Review only |
| 230 | District Court · Coimbatore `https://coimbatore.dcourts.gov.in/notice-category/recruitments/` | official | Review only |
| 231 | District Court · Darbhanga `https://darbhanga.dcourts.gov.in/notice-category/recruitments/` | official | Review only |
| 232 | District Court · Dcngoa `https://dcngoa.dcourts.gov.in/notice-category/recruitments/` | official | Review only |
| 233 | District Court · Dibrugarh `https://dibrugarh.dcourts.gov.in/notice-category/recruitments/` | official | Review only |
| 234 | District Court · Dindigul `https://dindigul.dcourts.gov.in/notice-category/recruitments/` | official | Review only |
| 235 | District Court · Eastdelhi `https://eastdelhi.dcourts.gov.in/notice-category/recruitments/` | official | Review only |
| 236 | District Court · Gandhinagar `https://gandhinagar.dcourts.gov.in/notice-category/recruitments/` | official | Review only |
| 237 | District Court · Gaya `https://gaya.dcourts.gov.in/notice-category/recruitments/` | official | Review only |
| 238 | District Court · Gyalshing `https://gyalshing.dcourts.gov.in/document-category/recruitments/` | official | Review only |
| 239 | District Court · Indcourtguj `https://indcourtguj.dcourts.gov.in/notice-category/recruitments/` | official | Review only |
| 240 | District Court · Indore `https://indore.dcourts.gov.in/notice-category/recruitments/` | official | Review only |
| 241 | District Court · Indus `https://indus.dcourts.gov.in/notice-category/recruitments/` | official | Review only |
| 242 | District Court · Jabalpur `https://jabalpur.dcourts.gov.in/notice-category/recruitments/` | official | Review only |
| 243 | District Court · Jaipurdistrict `https://jaipurdistrict.dcourts.gov.in/notice-category/recruitments/` | official | Review only |
| 244 | District Court · Jaipurmetro1 `https://jaipurmetro1.dcourts.gov.in/notice-category/recruitments/` | official | Review only |
| 245 | District Court · Jaipurmetro2 `https://jaipurmetro2.dcourts.gov.in/notice-category/recruitments/` | official | Review only |
| 246 | District Court · Jalandhar `https://jalandhar.dcourts.gov.in/notice-category/recruitments/` | official | Review only |
| 247 | District Court · Jammu `https://jammu.dcourts.gov.in/notice-category/recruitments/` | official | Review only |
| 248 | District Court · Jamnagar `https://jamnagar.dcourts.gov.in/notice-category/recruitments/` | official | Review only |
| 249 | District Court · Junagadh `https://junagadh.dcourts.gov.in/notice-category/recruitments/` | official | Review only |
| 250 | District Court · Kalaburagi `https://kalaburagi.dcourts.gov.in/Judges/online-recruitment/` | official | Review only |
| 251 | District Court · Kanpurdehat `https://kanpurdehat.dcourts.gov.in/notice-category/recruitments/` | official | Review only |
| 252 | District Court · Kanpurnagar `https://kanpurnagar.dcourts.gov.in/notice-category/recruitments/` | official | Review only |
| 253 | District Court · Koraput `https://koraput.dcourts.gov.in/notice-category/recruitments/` | official | Review only |
| 254 | District Court · Kurnool `https://kurnool.dcourts.gov.in/notice-category/recruitments/` | official | Review only |
| 255 | District Court · Kurukshetra `https://kurukshetra.dcourts.gov.in/notice-category/recruitments/` | official | Review only |
| 256 | District Court · Latehar `https://latehar.dcourts.gov.in/notice-category/recruitments/` | official | Review only |
| 257 | District Court · Lawngtlai `https://lawngtlai.dcourts.gov.in/notice-category/recruitments/` | official | Review only |
| 258 | District Court · Leh `https://leh.dcourts.gov.in/notice-category/recruitments/` | official | Review only |
| 259 | District Court · Mahafc `https://mahafc.dcourts.gov.in/notice-category/recruitments/` | official | Review only |
| 260 | District Court · Mahcoop `https://mahcoop.dcourts.gov.in/notice-category/recruitments/` | official | Review only |
| 261 | District Court · Mandya `https://mandya.dcourts.gov.in/online-recruitment/` | official | Review only |
| 262 | District Court · Moradabad `https://moradabad.dcourts.gov.in/notice-category/recruitments/` | official | Review only |
| 263 | District Court · Morbi `https://morbi.dcourts.gov.in/notice-category/recruitments/` | official | Review only |
| 264 | District Court · Muktsarsahib `https://muktsarsahib.dcourts.gov.in/document-category/recruitment/` | official | Review only |
| 265 | District Court · Muzaffarnagar `https://muzaffarnagar.dcourts.gov.in/notice-category/recruitments/` | official | Review only |
| 266 | District Court · Mysuru `https://mysuru.dcourts.gov.in/Judges/online-recruitment/` | official | Review only |
| 267 | District Court · Nagarkurnool `https://nagarkurnool.dcourts.gov.in/notice-category/recruitments/` | official | Review only |
| 268 | District Court · Nagpur `https://nagpur.dcourts.gov.in/notice-category/recruitments/` | official | Review only |
| 269 | District Court · Newdelhi `https://newdelhi.dcourts.gov.in/notice-category/recruitments/` | official | Review only |
| 270 | District Court · Nilgiris `https://nilgiris.dcourts.gov.in/notice-category/recruitments/` | official | Review only |
| 271 | District Court · Northdelhi `https://northdelhi.dcourts.gov.in/notice-category/recruitments/` | official | Review only |
| 272 | District Court · Panchkula `https://panchkula.dcourts.gov.in/notice-category/recruitments/` | official | Review only |
| 273 | District Court · Panipat `https://panipat.dcourts.gov.in/notice-category/recruitments/` | official | Review only |
| 274 | District Court · Pasighat `https://pasighat.dcourts.gov.in/notice-category/recruitments/` | official | Review only |
| 275 | District Court · Pathanamthitta `https://pathanamthitta.dcourts.gov.in/notice-category/recruitments/` | official | Review only |
| 276 | District Court · Patna `https://patna.dcourts.gov.in/notice-category/recruitments/` | official | Review only |
| 277 | District Court · Prayagraj `https://prayagraj.dcourts.gov.in/notice-category/recruitments/` | official | Review only |
| 278 | District Court · Pudukkottai `https://pudukkottai.dcourts.gov.in/notice-category/recruitments/` | official | Review only |
| 279 | District Court · Pune `https://pune.dcourts.gov.in/notice-category/recruitments/` | official | Review only |
| 280 | District Court · Purbabardhaman `https://purbabardhaman.dcourts.gov.in/notice-category/recruitments/` | official | Review only |
| 281 | District Court · Raichur `https://raichur.dcourts.gov.in/Judges/online-recruitment/` | official | Review only |
| 282 | District Court · Raipur `https://raipur.dcourts.gov.in/document-category/recruitment/` | official | Review only |
| 283 | District Court · Rajkot `https://rajkot.dcourts.gov.in/notice-category/recruitments/` | official | Review only |
| 284 | District Court · Ranchi `https://ranchi.dcourts.gov.in/notice-category/recruitments/` | official | Review only |
| 285 | District Court · Sambalpur `https://sambalpur.dcourts.gov.in/notice-category/recruitments/` | official | Review only |
| 286 | District Court · Sccmumbai `https://sccmumbai.dcourts.gov.in/notice-category/recruitments/` | official | Review only |
| 287 | District Court · South24parganas `https://south24parganas.dcourts.gov.in/notice-category/recruitments/` | official | Review only |
| 288 | District Court · Southdelhi `https://southdelhi.dcourts.gov.in/notice-category/recruitments/` | official | Review only |
| 289 | District Court · Southeastdelhi `https://southeastdelhi.dcourts.gov.in/notice-category/recruitments/` | official | Review only |
| 290 | District Court · Southwestdelhi `https://southwestdelhi.dcourts.gov.in/notice-category/recruitments/` | official | Review only |
| 291 | District Court · Srinagar `https://srinagar.dcourts.gov.in/notice-category/recruitments/` | official | Review only |
| 292 | District Court · Surat `https://surat.dcourts.gov.in/notice-category/recruitments/` | official | Review only |
| 293 | District Court · Tirunelveli `https://tirunelveli.dcourts.gov.in/notice-category/recruitments/` | official | Review only |
| 294 | District Court · Tumakuru `https://tumakuru.dcourts.gov.in/online-recruitment/` | official | Review only |
| 295 | District Court · Uttarakannada `https://uttarakannada.dcourts.gov.in/online-recruitment/` | official | Review only |
| 296 | District Court · Vadodara `https://vadodara.dcourts.gov.in/notice-category/recruitments/` | official | Review only |
| 297 | District Court · Valsad `https://valsad.dcourts.gov.in/notice-category/recruitments/` | official | Review only |
| 298 | District Court · Vijayapura `https://vijayapura.dcourts.gov.in/online-recruitment/` | official | Review only |
| 299 | District Court · Warangal `https://warangal.dcourts.gov.in/notice-category/recruitments/` | official | Review only |
| 300 | District Court · Westdelhi `https://westdelhi.dcourts.gov.in/notice-category/recruitments/` | official | Review only |
| 301 | Higher education · AIIMSGUWAHATI `https://aiimsguwahati.ac.in/page/recruitapp` | official | Review only |
| 302 | Higher education · AMU `https://www.amu.ac.in/university-jobs` | official | Review only |
| 303 | Higher education · APPLY.IISERKOL `https://apply.iiserkol.ac.in/career.html` | official | Review only |
| 304 | Higher education · BHU `https://bhu.ac.in/Site/TempVacancy/1_2_16` | official | Review only |
| 305 | Higher education · CUG `https://www.cug.ac.in/career.php` | official | Review only |
| 306 | Higher education · CUH `https://www.cuh.ac.in/cuh-jobs.aspx` | official | Review only |
| 307 | Higher education · CUJAMMU `https://cujammu.ac.in/en/viewAllJobs/` | official | Review only |
| 308 | Higher education · CUK `https://www.cuk.ac.in/kn/careers` | official | Review only |
| 309 | Higher education · CUKERALA `https://cukerala.ac.in/Notifications/CUK_AdHocVacancies` | official | Review only |
| 310 | Higher education · CURAJ `https://curaj.ac.in/acts/recruitments` | official | Review only |
| 311 | Higher education · ERP.IITKGP `https://erp.iitkgp.ac.in/CAREER/auth/opening.htm` | official | Review only |
| 312 | Higher education · FAC-RECRUITMENT.NITC `https://www.fac-recruitment.nitc.ac.in/` | official | Review only |
| 313 | Higher education · HOME.IITD `https://home.iitd.ac.in/jobs-iitd/index.php` | official | Review only |
| 314 | Higher education · ICANDSR.IITM `https://icandsr.iitm.ac.in/careers/current-openings` | official | Review only |
| 315 | Higher education · IIMCAL `https://www.iimcal.ac.in/jobsiimc` | official | Review only |
| 316 | Higher education · IIMIDR `https://iimidr.ac.in/careers/` | official | Review only |
| 317 | Higher education · IIMK `https://www.iimk.ac.in/careers` | official | Review only |
| 318 | Higher education · IIMMUMBAI `https://iimmumbai.ac.in/careers` | official | Review only |
| 319 | Higher education · IIMNAGPUR `https://www.iimnagpur.ac.in/careers/` | official | Review only |
| 320 | Higher education · IIMRANCHI `https://iimranchi.ac.in/careers/` | official | Review only |
| 321 | Higher education · IISC `https://www.iisc.ac.in/careers/` | official | Review only |
| 322 | Higher education · IISERB `https://www.iiserb.ac.in/careers/rnd` | official | Review only |
| 323 | Higher education · IISERPUNE `https://www.iiserpune.ac.in/opportunities/openings` | official | Review only |
| 324 | Higher education · IITG `https://iitg.ac.in/iitg_recruitment` | official | Review only |
| 325 | Higher education · IITGN `https://iitgn.ac.in/careers` | official | Review only |
| 326 | Higher education · IITH `https://iith.ac.in/careers/` | official | Review only |
| 327 | Higher education · IITJ `https://www.iitj.ac.in/enauto/en/recruitment` | official | Review only |
| 328 | Higher education · JNU `https://jnu.ac.in/career` | official | Review only |
| 329 | Higher education · JOBS.JMI `https://jobs.jmi.ac.in/` | official | Review only |
| 330 | Higher education · NITK `https://www.nitk.ac.in/non-teaching-vacancies` | official | Review only |
| 331 | Higher education · RECRUITMENT.MNIT `https://recruitment.mnit.ac.in/` | official | Review only |
| 332 | Higher education · UOD `https://uod.ac.in/careers` | official | Review only |
| 333 | Higher education · VNIT `https://vnit.ac.in/recruitment-/` | official | Review only |
| 334 | Higher education · WEB.IITM `https://web.iitm.ac.in/admin/opportunities.html` | official | Review only |
| 335 | Indian Oil · recruitment `https://iocl.com/latest-job-opening` | official | Review only |
| 336 | Maharashtra · MSEDCL · recruitment `https://www.mahadiscom.in/en/recruitment-career-options/` | official | Review only |
| 337 | Mazagon Dock Shipbuilders · recruitment `https://www.mazagondock.in/English/Careers` | official | Review only |
| 338 | NHPC · recruitment `https://www.nhpcindia.com/welcome/job.html` | official | Review only |
| 339 | NTPC · recruitment `https://ntpc.co.in/jobs-ntpc` | official | Review only |
| 340 | Recruitment · Akola `https://akola.gov.in/en/notice_category/recruitment/` | official | Review only |
| 341 | Recruitment · Alappuzha `https://alappuzha.nic.in/en/recruitment/` | official | Review only |
| 342 | Recruitment · Aligarh `https://aligarh.nic.in/notice_category/recruitment/` | official | Review only |
| 343 | Recruitment · Almora `https://almora.nic.in/notice_category/recruitment/` | official | Review only |
| 344 | Recruitment · Ambala `https://ambala.gov.in/recruitment/` | official | Review only |
| 345 | Recruitment · Amethi `https://amethi.nic.in/notice_category/recruitment/` | official | Review only |
| 346 | Recruitment · Amravati `https://amravati.gov.in/en/notice_category/recruitment/` | official | Review only |
| 347 | Recruitment · Amroha `https://amroha.nic.in/notice_category/recruitment/` | official | Review only |
| 348 | Recruitment · Anantnag `https://anantnag.nic.in/notice_category/recruitment/` | official | Review only |
| 349 | Recruitment · Andamannicobar `https://andamannicobar.gov.in/vacancy_all` | official | Review only |
| 350 | Recruitment · Applyrdd.jharkhand `https://applyrdd.jharkhand.gov.in/CurrentOpenings.aspx` | official | Review only |
| 351 | Recruitment · Apps.commerce `https://www.apps.commerce.gov.in/recruitement/` | official | Review only |
| 352 | Recruitment · Araria `https://araria.nic.in/notice_category/recruitment/` | official | Review only |
| 353 | Recruitment · Asdma.assam `https://asdma.assam.gov.in/resource/recruitment` | official | Review only |
| 354 | Recruitment · Ballari `https://ballari.nic.in/en/notice_category/recruitment/` | official | Review only |
| 355 | Recruitment · Balrampur `https://balrampur.gov.in/en/notice_category/recruitment/` | official | Review only |
| 356 | Recruitment · Barabanki `https://barabanki.nic.in/notice_category/recruitments/` | official | Review only |
| 357 | Recruitment · Barc `https://barc.gov.in/careers/officers.html` | official | Review only |
| 358 | Recruitment · Bathinda `https://bathinda.nic.in/notice_category/recruitment/` | official | Review only |
| 359 | Recruitment · Beed `https://beed.gov.in/en/notice_category/recruitment/` | official | Review only |
| 360 | Recruitment · Bemetara `https://bemetara.gov.in/en/notice_category/recruitment/` | official | Review only |
| 361 | Recruitment · Bengalurusouth `https://bengalurusouth.nic.in/en/recruitments-2/` | official | Review only |
| 362 | Recruitment · Bengaluruurban `https://bengaluruurban.nic.in/en/notice_category/recruitment/` | official | Review only |
| 363 | Recruitment · Betul `https://betul.nic.in/en/notice_category/recruitment/` | official | Review only |
| 364 | Recruitment · Bhagalpur `https://bhagalpur.nic.in/notice_category/recruitment/` | official | Review only |
| 365 | Recruitment · Bhandara `https://bhandara.gov.in/notice_category/recruitment/` | official | Review only |
| 366 | Recruitment · Bidar `https://bidar.nic.in/en/notice_category/recruitment/` | official | Review only |
| 367 | Recruitment · Birbhum `https://birbhum.gov.in/notice_category/recruitment/` | official | Review only |
| 368 | Recruitment · Bseidc.bihar `https://bseidc.bihar.gov.in/career-notices` | official | Review only |
| 369 | Recruitment · Careers.nam.kerala `https://careers.nam.kerala.gov.in/` | official | Review only |
| 370 | Recruitment · Cgwb `https://cgwb.gov.in/en/vacancies` | official | Review only |
| 371 | Recruitment · Champhai `https://champhai.nic.in/category/recruitment/` | official | Review only |
| 372 | Recruitment · Chandigarh.nalsa `https://chandigarh.nalsa.gov.in/recruitment/` | official | Review only |
| 373 | Recruitment · Chdctu `https://www.chdctu.gov.in/recruitment` | official | Review only |
| 374 | Recruitment · Chhatarpur `https://chhatarpur.nic.in/en/notice_category/recruitment/` | official | Review only |
| 375 | Recruitment · Chhindwara `https://chhindwara.nic.in/en/notice_category/recruitment-en/` | official | Review only |
| 376 | Recruitment · Chittoor `https://chittoor.nic.in/notice_category/recruitment/` | official | Review only |
| 377 | Recruitment · Chittoor.ap `https://chittoor.ap.gov.in/notice_category/recruitment/` | official | Review only |
| 378 | Recruitment · Cic `https://cic.gov.in/recruitment-and-internship/recruitment` | official | Review only |
| 379 | Recruitment · Cmd.kerala `https://cmd.kerala.gov.in/recruitment/` | official | Review only |
| 380 | Recruitment · Coimbatore `https://coimbatore.nic.in/notice_category/recruitment/` | official | Review only |
| 381 | Recruitment · Core.indianrailways `https://core.indianrailways.gov.in/offerings/vacancies` | official | Review only |
| 382 | Recruitment · Cpcri `https://cpcri.gov.in/page/vacancies` | official | Review only |
| 383 | Recruitment · Crckozhikode `https://crckozhikode.nic.in/recruitments/` | official | Review only |
| 384 | Recruitment · Culture `https://culture.gov.in/careers` | official | Review only |
| 385 | Recruitment · Dae `https://dae.gov.in/Vacancy/` | official | Review only |
| 386 | Recruitment · Dahd `https://www.dahd.gov.in/offerings/vacancies` | official | Review only |
| 387 | Recruitment · Dantewada `https://dantewada.nic.in/en/notice_category/recruitment/` | official | Review only |
| 388 | Recruitment · Darjeeling `https://darjeeling.gov.in/notice_category/recruitment/` | official | Review only |
| 389 | Recruitment · Dda `https://www.dda.gov.in/latest-jobs` | official | Review only |
| 390 | Recruitment · Ddinajpur `https://ddinajpur.nic.in/notice_category/recruitment/` | official | Review only |
| 391 | Recruitment · Dehradun `https://dehradun.gov.in/recruitment/` | official | Review only |
| 392 | Recruitment · Delhi `https://delhi.gov.in/recruitment` | official | Review only |
| 393 | Recruitment · Delhijalboard.delhi `https://delhijalboard.delhi.gov.in/recruitment` | official | Review only |
| 394 | Recruitment · Delhipolice `https://delhipolice.gov.in/recruitments` | official | Review only |
| 395 | Recruitment · Deoghar `https://deoghar.nic.in/notice_category/recruitment/` | official | Review only |
| 396 | Recruitment · Dfsl.maharashtra `https://dfsl.maharashtra.gov.in/recruitment` | official | Review only |
| 397 | Recruitment · Dgaeroqa `https://dgaeroqa.gov.in/careers` | official | Review only |
| 398 | Recruitment · Dgtr `https://dgtr.gov.in/en/career` | official | Review only |
| 399 | Recruitment · Dhanbad `https://dhanbad.nic.in/notice_category/recruitment/` | official | Review only |
| 400 | Recruitment · Dhar `https://dhar.nic.in/en/notice_category/recruitment/` | official | Review only |
| 401 | Recruitment · Dharwad `https://dharwad.nic.in/en/notice_category/recruitment/` | official | Review only |
| 402 | Recruitment · Dhs.andamannicobar `https://dhs.andamannicobar.gov.in/Recruitment.aspx` | official | Review only |
| 403 | Recruitment · Dindigul `https://dindigul.nic.in/notice_category/recruitment/` | official | Review only |
| 404 | Recruitment · Dk `https://dk.nic.in/en/notice_category/recruitment/` | official | Review only |
| 405 | Recruitment · Dmnewdelhi.delhi `https://dmnewdelhi.delhi.gov.in/notice_category/recruitment/` | official | Review only |
| 406 | Recruitment · Dmnorthwest.delhi `https://dmnorthwest.delhi.gov.in/notice_category/recruitment/` | official | Review only |
| 407 | Recruitment · Dodmod `https://www.dodmod.gov.in/offerings/vacancies` | official | Review only |
| 408 | Recruitment · Dor `https://dor.gov.in/vacancies` | official | Review only |
| 409 | Recruitment · Dtl `https://dtl.gov.in/Content/35_1_CurrentOpenings.aspx` | official | Review only |
| 410 | Recruitment · Dumka `https://dumka.nic.in/notice_category/recruitment/` | official | Review only |
| 411 | Recruitment · Environment.mn `https://environment.mn.gov.in/recruitment-notification/` | official | Review only |
| 412 | Recruitment · Erecruitment.andamannicobar `https://erecruitment.andamannicobar.gov.in/` | official | Review only |
| 413 | Recruitment · Faridabad `https://faridabad.nic.in/notice_category/recruitment/` | official | Review only |
| 414 | Recruitment · Fci `https://fci.gov.in/recruitment` | official | Review only |
| 415 | Recruitment · Ferozepur `https://ferozepur.nic.in/notice_category/recruitment/` | official | Review only |
| 416 | Recruitment · Financialservices `https://financialservices.gov.in/vacancies` | official | Review only |
| 417 | Recruitment · Gadchiroli `https://gadchiroli.gov.in/notice_category/recruitment/` | official | Review only |
| 418 | Recruitment · Gadwal.telangana `https://gadwal.telangana.gov.in/recruitments/` | official | Review only |
| 419 | Recruitment · Gbpihed `https://gbpihed.gov.in/vacancy.html` | official | Review only |
| 420 | Recruitment · Gil.gujarat `https://gil.gujarat.gov.in/Careers` | official | Review only |
| 421 | Recruitment · Gmc.assam `https://gmc.assam.gov.in/resource/recruitment` | official | Review only |
| 422 | Recruitment · Gmch `https://www.gmch.gov.in/vacancies` | official | Review only |
| 423 | Recruitment · Goa `https://www.goa.gov.in/citizen/recruitment/` | official | Review only |
| 424 | Recruitment · Goatransport `https://www.goatransport.gov.in/Recruitment` | official | Review only |
| 425 | Recruitment · Gorakhpur `https://gorakhpur.nic.in/notice_category/recruitment/` | official | Review only |
| 426 | Recruitment · Gumla `https://gumla.nic.in/notice_category/recruitment/` | official | Review only |
| 427 | Recruitment · Guna `https://guna.nic.in/en/notice_category/recruitment/` | official | Review only |
| 428 | Recruitment · Guntur `https://guntur.nic.in/notice_category/recruitment/` | official | Review only |
| 429 | Recruitment · Gwalior `https://gwalior.nic.in/en/notice_category/recruitment/` | official | Review only |
| 430 | Recruitment · Haridwar `https://haridwar.nic.in/notice_category/recruitment/` | official | Review only |
| 431 | Recruitment · Haryanahealth `https://haryanahealth.gov.in/notice-category/recruitments/` | official | Review only |
| 432 | Recruitment · Haveri `https://haveri.nic.in/en/notice_category/recruitment/` | official | Review only |
| 433 | Recruitment · Health.delhi `https://health.delhi.gov.in/vacancy` | official | Review only |
| 434 | Recruitment · Highcourt.hp `https://highcourt.hp.gov.in/recruitment_public.html` | official | Review only |
| 435 | Recruitment · Hisar `https://hisar.gov.in/notice_category/recruitment/` | official | Review only |
| 436 | Recruitment · Hoshiarpur `https://hoshiarpur.nic.in/recruitment/` | official | Review only |
| 437 | Recruitment · Hpchamba `https://hpchamba.nic.in/notice_category/tab-recruitment/` | official | Review only |
| 438 | Recruitment · Hpforest `https://hpforest.gov.in/recruitments` | official | Review only |
| 439 | Recruitment · Hpkangra `https://hpkangra.nic.in/notice_category/recruitment/` | official | Review only |
| 440 | Recruitment · Hpkullu `https://hpkullu.nic.in/notice_category/recruitment/` | official | Review only |
| 441 | Recruitment · Hppwd.hp `https://hppwd.hp.gov.in/recruitment-hppwd` | official | Review only |
| 442 | Recruitment · Hpshimla `https://hpshimla.nic.in/notice_category/recruitment/` | official | Review only |
| 443 | Recruitment · Hyderabad `https://hyderabad.nic.in/notice_category/recruitment/` | official | Review only |
| 444 | Recruitment · Hyderabad.telangana `https://hyderabad.telangana.gov.in/notice_category/recruitment/` | official | Review only |
| 445 | Recruitment · Imphalwest `https://imphalwest.nic.in/recruitment/` | official | Review only |
| 446 | Recruitment · Indore `https://indore.nic.in/en/notice_category/recruitment/` | official | Review only |
| 447 | Recruitment · Info.py `https://info.py.gov.in/recruitments` | official | Review only |
| 448 | Recruitment · Information.up `https://www.information.up.gov.in/en/hi-vacancy.aspx` | official | Review only |
| 449 | Recruitment · Invest.up `https://invest.up.gov.in/career/` | official | Review only |
| 450 | Recruitment · Itpo `https://www.itpo.gov.in/career-at-itpo` | official | Review only |
| 451 | Recruitment · Jabalpur `https://jabalpur.nic.in/en/notice_category/recruitment/` | official | Review only |
| 452 | Recruitment · Jalna `https://jalna.gov.in/en/notice_category/recruitment/` | official | Review only |
| 453 | Recruitment · Jalpaiguri `https://jalpaiguri.gov.in/notice_category/recruitment/` | official | Review only |
| 454 | Recruitment · Jercuts `https://jercuts.gov.in/public_notice_category/vacancy_public/` | official | Review only |
| 455 | Recruitment · Jhajjar `https://jhajjar.nic.in/recruitment-2/` | official | Review only |
| 456 | Recruitment · Jhargram `https://jhargram.gov.in/notice_category/recruitment/` | official | Review only |
| 457 | Recruitment · Jharkhand `https://jharkhand.gov.in/Home/Career` | official | Review only |
| 458 | Recruitment · Kadapa `https://kadapa.nic.in/notice_category/recruitment/` | official | Review only |
| 459 | Recruitment · Kadapa.ap `https://kadapa.ap.gov.in/recruitment/` | official | Review only |
| 460 | Recruitment · Kaithal `https://kaithal.nic.in/notice_category/recruitment/` | official | Review only |
| 461 | Recruitment · Kannur `https://kannur.nic.in/en/notice_category/recruitment/` | official | Review only |
| 462 | Recruitment · Kapurthala `https://kapurthala.gov.in/employment-news/` | official | Review only |
| 463 | Recruitment · Karaikal `https://karaikal.gov.in/notice_category/recruitment/` | official | Review only |
| 464 | Recruitment · Kargil `https://kargil.gov.in/notice_category/recruitment/` | official | Review only |
| 465 | Recruitment · Keralatourism `https://keralatourism.gov.in/career` | official | Review only |
| 466 | Recruitment · Kodagu `https://kodagu.nic.in/en/notice_category/recruitment/` | official | Review only |
| 467 | Recruitment · Kollam `https://kollam.nic.in/en/notice_category/recruitment/` | official | Review only |
| 468 | Recruitment · Korba `https://korba.gov.in/en/notice_category/recruitment/` | official | Review only |
| 469 | Recruitment · Kottayam `https://kottayam.nic.in/en/notice_category/recruitment/` | official | Review only |
| 470 | Recruitment · Kozhikode `https://kozhikode.nic.in/en/notice_category/recruitment/` | official | Review only |
| 471 | Recruitment · Krishna `https://krishna.nic.in/notice_category/recruitment/` | official | Review only |
| 472 | Recruitment · Krishna.ap `https://krishna.ap.gov.in/recruitment/` | official | Review only |
| 473 | Recruitment · Kurnool `https://kurnool.nic.in/notice_category/recruitment/` | official | Review only |
| 474 | Recruitment · Lad.py `https://lad.py.gov.in/recruitments` | official | Review only |
| 475 | Recruitment · Law.delhi `https://law.delhi.gov.in/law/vacancy` | official | Review only |
| 476 | Recruitment · Lucknow `https://lucknow.nic.in/notice_category/recruitments/` | official | Review only |
| 477 | Recruitment · Ludhiana `https://ludhiana.nic.in/notice_category/recruitment/` | official | Review only |
| 478 | Recruitment · Madhubani `https://madhubani.nic.in/notice_category/recruitment/` | official | Review only |
| 479 | Recruitment · Mahabubnagar `https://mahabubnagar.nic.in/recruitments/` | official | Review only |
| 480 | Recruitment · Mahabubnagar.telangana `https://mahabubnagar.telangana.gov.in/notice_category/recruitment/` | official | Review only |
| 481 | Recruitment · Mahafood `https://mahafood.gov.in/en/notice-category/recruitments/` | official | Review only |
| 482 | Recruitment · Mahendragarh `https://mahendragarh.gov.in/notice_category/recruitment/` | official | Review only |
| 483 | Recruitment · Malappuram `https://malappuram.nic.in/en/notice_category/recruitment/` | official | Review only |
| 484 | Recruitment · Mamit `https://mamit.nic.in/notice_category/recruitment/` | official | Review only |
| 485 | Recruitment · Manage `https://www.manage.gov.in/vacancies/vacancies.asp` | official | Review only |
| 486 | Recruitment · Manendragarh-chirmiri-bharatpur.cg `https://manendragarh-chirmiri-bharatpur.cg.gov.in/en/notice_category/recruitment/` | official | Review only |
| 487 | Recruitment · Manipur `https://manipur.gov.in/category/recruitment/` | official | Review only |
| 488 | Recruitment · Manipurpolice `https://manipurpolice.gov.in/category/recruitment/` | official | Review only |
| 489 | Recruitment · Manipurtourism `https://manipurtourism.gov.in/recruitment/` | official | Review only |
| 490 | Recruitment · Mansa `https://mansa.nic.in/notice_category/recruitment/` | official | Review only |
| 491 | Recruitment · Mathura `https://mathura.nic.in/notice_category/recruitment/` | official | Review only |
| 492 | Recruitment · Mcf `https://www.mcf.gov.in/website/career` | official | Review only |
| 493 | Recruitment · Meghalaya `https://www.meghalaya.gov.in/recruitment` | official | Review only |
| 494 | Recruitment · Meity `https://www.meity.gov.in/offerings/vacancies` | official | Review only |
| 495 | Recruitment · Mha `https://www.mha.gov.in/vacancies` | official | Review only |
| 496 | Recruitment · Mmrda.maharashtra `https://www.mmrda.maharashtra.gov.in/mr/recruitment-data` | official | Review only |
| 497 | Recruitment · Moef `https://moef.gov.in/index.php/vacancy-circulars` | official | Review only |
| 498 | Recruitment · Mofpi `https://www.mofpi.gov.in/vacancies` | official | Review only |
| 499 | Recruitment · Moga `https://moga.nic.in/notice_category/recruitment/` | official | Review only |
| 500 | Recruitment · Morth `https://morth.gov.in/vacancy` | official | Review only |
| 501 | Recruitment · Mspsdc.meghalaya `https://mspsdc.meghalaya.gov.in/public/recruitment` | official | Review only |
| 502 | Recruitment · Murshidabad `https://murshidabad.gov.in/notice_category/recruitment/` | official | Review only |
| 503 | Recruitment · Muzaffarpur.bih `https://muzaffarpur.bih.nic.in/notice_category/recruitment/` | official | Review only |
| 504 | Recruitment · Mwrra.maharashtra `https://mwrra.maharashtra.gov.in/en/vacancies/` | official | Review only |
| 505 | Recruitment · Mysore `https://mysore.nic.in/en/notice_category/recruitment/` | official | Review only |
| 506 | Recruitment · Mysuru `https://mysuru.nic.in/en/notice_category/recruitment/` | official | Review only |
| 507 | Recruitment · Nadia `https://nadia.nic.in/notice_category/recruitment/` | official | Review only |
| 508 | Recruitment · Nagpur `https://nagpur.gov.in/notice_category/recruitment/` | official | Review only |
| 509 | Recruitment · Nainital `https://nainital.nic.in/notice_category/recruitment/` | official | Review only |
| 510 | Recruitment · Nalanda `https://nalanda.nic.in/en/notice_category/recruitment/` | official | Review only |
| 511 | Recruitment · Namakkal `https://namakkal.nic.in/notice_category/recruitment/` | official | Review only |
| 512 | Recruitment · Nanded `https://nanded.gov.in/en/notice_category/recruitment/` | official | Review only |
| 513 | Recruitment · Nandurbar `https://nandurbar.gov.in/en/notice_category/recruitment/` | official | Review only |
| 514 | Recruitment · Narayanpet.telangana `https://narayanpet.telangana.gov.in/recruitment-2/` | official | Review only |
| 515 | Recruitment · Narayanpur `https://narayanpur.gov.in/en/notice_category/recruitment/` | official | Review only |
| 516 | Recruitment · Nashik `https://nashik.gov.in/en/notice_category/recruitment-en/` | official | Review only |
| 517 | Recruitment · Nationalmuseumindia `https://nationalmuseumindia.gov.in/en/vacancys/index/current` | official | Review only |
| 518 | Recruitment · Ncst `https://ncst.gov.in/recruitments` | official | Review only |
| 519 | Recruitment · Ndmc `https://ndmc.gov.in/vacancy_new.aspx` | official | Review only |
| 520 | Recruitment · Newmangaloreport `https://newmangaloreport.gov.in/index.php/vacancy` | official | Review only |
| 521 | Recruitment · Nhmmeghalaya `https://nhmmeghalaya.nic.in/recruitment.html` | official | Review only |
| 522 | Recruitment · Nicobars.andaman `https://nicobars.andaman.nic.in/notice_category/recruitment/` | official | Review only |
| 523 | Recruitment · Nilgiris `https://nilgiris.nic.in/notice_category/recruitment/` | official | Review only |
| 524 | Recruitment · Nizamabad `https://nizamabad.nic.in/notice_category/recruitment/` | official | Review only |
| 525 | Recruitment · Northgoa `https://northgoa.gov.in/recruitment-advertisement/` | official | Review only |
| 526 | Recruitment · Northmiddle.andaman `https://northmiddle.andaman.nic.in/notice_category/recruitment/` | official | Review only |
| 527 | Recruitment · Nssb.nagaland `https://nssb.nagaland.gov.in/category/recruitment/` | official | Review only |
| 528 | Recruitment · Ntr.ap `https://ntr.ap.gov.in/notice_category/recruitment/` | official | Review only |
| 529 | Recruitment · Odepc.kerala `https://odepc.kerala.gov.in/recruitment` | official | Review only |
| 530 | Recruitment · Odisha `https://odisha.gov.in/recruitment` | official | Review only |
| 531 | Recruitment · Orissahighcourt `https://orissahighcourt.nic.in/recruitment-corner/` | official | Review only |
| 532 | Recruitment · Pakur `https://pakur.nic.in/notice_category/recruitment/` | official | Review only |
| 533 | Recruitment · Palnadu.ap `https://palnadu.ap.gov.in/notice_category/recruitment/` | official | Review only |
| 534 | Recruitment · Panchkula `https://panchkula.nic.in/notice_category/recruitment/` | official | Review only |
| 535 | Recruitment · Paradipport `https://paradipport.gov.in/career/` | official | Review only |
| 536 | Recruitment · Paschimbardhaman `https://paschimbardhaman.gov.in/notice_category/recruitment/` | official | Review only |
| 537 | Recruitment · Pathankot `https://pathankot.nic.in/notice_category/recruitments/` | official | Review only |
| 538 | Recruitment · Patiala `https://patiala.nic.in/notice_category/recruitment/` | official | Review only |
| 539 | Recruitment · Patnahighcourt `https://patnahighcourt.gov.in/Recruitments.aspx` | official | Review only |
| 540 | Recruitment · Pcmcindia `https://www.pcmcindia.gov.in/jobspcmc` | official | Review only |
| 541 | Recruitment · Pherzawl `https://pherzawl.nic.in/notice_category/recruitment/` | official | Review only |
| 542 | Recruitment · Pithoragarh `https://pithoragarh.gov.in/notice_category/recruitment/` | official | Review only |
| 543 | Recruitment · Plantauthority `https://plantauthority.gov.in/recruitments` | official | Review only |
| 544 | Recruitment · Police.ladakh `https://police.ladakh.gov.in/pages/recruitment.html` | official | Review only |
| 545 | Recruitment · Portals.moef `https://portals.moef.gov.in/missionrecruitment/` | official | Review only |
| 546 | Recruitment · Prakasam `https://prakasam.nic.in/notice_category/recruitment/` | official | Review only |
| 547 | Recruitment · Prayagraj `https://prayagraj.nic.in/document-category/recruitment/` | official | Review only |
| 548 | Recruitment · Prb.wb `https://prb.wb.gov.in/recruitments` | official | Review only |
| 549 | Recruitment · Puducherry-dt `https://puducherry-dt.gov.in/notice_category/recruitment/` | official | Review only |
| 550 | Recruitment · Pulwama `https://pulwama.gov.in/notice_category/recruitment/` | official | Review only |
| 551 | Recruitment · Pune `https://pune.gov.in/en/notice_category/recruitment/` | official | Review only |
| 552 | Recruitment · Punjab `https://punjab.gov.in/recruitments/` | official | Review only |
| 553 | Recruitment · Punjab.nalsa `https://punjab.nalsa.gov.in/notice-category/recruitments/` | official | Review only |
| 554 | Recruitment · Purbabardhaman `https://purbabardhaman.nic.in/notice_category/recruitment/` | official | Review only |
| 555 | Recruitment · Purulia `https://purulia.nic.in/notice_category/recruitment/` | official | Review only |
| 556 | Recruitment · Py `https://py.gov.in/recruitment` | official | Review only |
| 557 | Recruitment · Raigad `https://raigad.gov.in/en/notice_category/recruitment/` | official | Review only |
| 558 | Recruitment · Raipur `https://raipur.gov.in/en/notice_category/recruitment/` | official | Review only |
| 559 | Recruitment · Rajannasircilla.telangana `https://rajannasircilla.telangana.gov.in/notice_category/recruitment/` | official | Review only |
| 560 | Recruitment · Recruitment.hrmsodisha `https://recruitment.hrmsodisha.gov.in/` | official | Review only |
| 561 | Recruitment · Recruitment.rajasthan `https://recruitment.rajasthan.gov.in/` | official | Review only |
| 562 | Recruitment · Reeut.chd `https://reeut.chd.gov.in/public/recruitment` | official | Review only |
| 563 | Recruitment · Rewa `https://rewa.nic.in/en/notice_category/recruitment/` | official | Review only |
| 564 | Recruitment · Rgssh.delhi `https://rgssh.delhi.gov.in/recruitment` | official | Review only |
| 565 | Recruitment · S3c86a7ee3d8ef0b551ed58e354a836f2b.s3waas `https://s3c86a7ee3d8ef0b551ed58e354a836f2b.s3waas.gov.in/notice_category/recruitment/` | official | Review only |
| 566 | Recruitment · Sac `https://www.sac.gov.in/careers` | official | Review only |
| 567 | Recruitment · Salem `https://salem.nic.in/notice_category/recruitment/` | official | Review only |
| 568 | Recruitment · Sangareddy.telangana `https://sangareddy.telangana.gov.in/notice_category/recruitment/` | official | Review only |
| 569 | Recruitment · Sangeetnatak `https://sangeetnatak.gov.in/vacancy` | official | Review only |
| 570 | Recruitment · Satara `https://www.satara.gov.in/en/notice_category/recruitment/` | official | Review only |
| 571 | Recruitment · Scpsrecruitment.bihar `https://scpsrecruitment.bihar.gov.in/` | official | Review only |
| 572 | Recruitment · Secretariat.goa `https://secretariat.goa.gov.in/recruit.html` | official | Review only |
| 573 | Recruitment · Sehore `https://sehore.nic.in/en/notice_category/recruitment/` | official | Review only |
| 574 | Recruitment · Sheikhpura `https://sheikhpura.nic.in/notice_category/recruitment/` | official | Review only |
| 575 | Recruitment · Shipmin `https://www.shipmin.gov.in/en/orders/vacancies` | official | Review only |
| 576 | Recruitment · Shivpuri `https://shivpuri.nic.in/en/notice_category/recruitment/` | official | Review only |
| 577 | Recruitment · Sikkim.nalsa `https://sikkim.nalsa.gov.in/recruitments-sikkim-slsa/` | official | Review only |
| 578 | Recruitment · Singrauli `https://singrauli.nic.in/en/notice_category/recruitment/` | official | Review only |
| 579 | Recruitment · Sitapur `https://sitapur.nic.in/notice_category/recruitment/` | official | Review only |
| 580 | Recruitment · Sjsa.maharashtra `https://sjsa.maharashtra.gov.in/en/notice-category/recruitment/` | official | Review only |
| 581 | Recruitment · Smportkolkata.shipping `https://smportkolkata.shipping.gov.in/smpk/en/job-openings/` | official | Review only |
| 582 | Recruitment · Socwelfare.py `https://socwelfare.py.gov.in/recruitments` | official | Review only |
| 583 | Recruitment · Solapur `https://solapur.gov.in/en/notice_category/recruitment/` | official | Review only |
| 584 | Recruitment · Southandaman `https://southandaman.nic.in/notice_category/recruitment/` | official | Review only |
| 585 | Recruitment · Srhch.delhi `https://srhch.delhi.gov.in/recruitment` | official | Review only |
| 586 | Recruitment · Srikakulam `https://srikakulam.nic.in/notice_category/recruitment/` | official | Review only |
| 587 | Recruitment · Sssc.uk `https://sssc.uk.gov.in/recruitment-notification/` | official | Review only |
| 588 | Recruitment · Steel `https://steel.gov.in/vacancy` | official | Review only |
| 589 | Recruitment · Sultanpur `https://sultanpur.nic.in/notice_category/recruitment/page/2/` | official | Review only |
| 590 | Recruitment · Surajpur `https://surajpur.nic.in/en/notice_category/recruitment/` | official | Review only |
| 591 | Recruitment · Surveyofindia `https://surveyofindia.gov.in/pages/vacancies` | official | Review only |
| 592 | Recruitment · Svnirtar `https://www.svnirtar.nic.in/document-category/recruitment/` | official | Review only |
| 593 | Recruitment · Tenkasi `https://tenkasi.nic.in/notice_category/recruitment/` | official | Review only |
| 594 | Recruitment · Thanjavur `https://thanjavur.nic.in/notice_category/recruitment/` | official | Review only |
| 595 | Recruitment · Theni `https://theni.nic.in/notice_category/recruitment/` | official | Review only |
| 596 | Recruitment · Thoothukudi `https://thoothukudi.nic.in/notice_category/recruitment/` | official | Review only |
| 597 | Recruitment · Thrissur `https://thrissur.nic.in/en/document-category/career-notifications/` | official | Review only |
| 598 | Recruitment · Tiruppur `https://tiruppur.nic.in/notice_category/recruitment/` | official | Review only |
| 599 | Recruitment · Tiruppur.tn `https://tiruppur.tn.nic.in/notice_category/recruitment/` | official | Review only |
| 600 | Recruitment · Transport.py `https://transport.py.gov.in/Recruitment` | official | Review only |
| 601 | Recruitment · Txcindia `https://txcindia.gov.in/html/recruitment.html` | official | Review only |
| 602 | Recruitment · Udma.wb `https://udma.wb.gov.in/public/recruitment` | official | Review only |
| 603 | Recruitment · Ujjain `https://ujjain.nic.in/en/notice_category/recruitment/` | official | Review only |
| 604 | Recruitment · Ujvnl.uk `https://ujvnl.uk.gov.in/document-category/recruitments/` | official | Review only |
| 605 | Recruitment · Ulb.arunachal `https://ulb.arunachal.gov.in/advertisement.html` | official | Review only |
| 606 | Recruitment · Ulbharyana `https://www.ulbharyana.gov.in/Home/RecruitmentPosts` | official | Review only |
| 607 | Recruitment · Umc `https://umc.gov.in/recruitment` | official | Review only |
| 608 | Recruitment · Ursc `https://www.ursc.gov.in/jobs/jobs.jsp` | official | Review only |
| 609 | Recruitment · Uttarakhandaudit.uk `https://uttarakhandaudit.uk.gov.in/recruitment/` | official | Review only |
| 610 | Recruitment · Uttardinajpur `https://uttardinajpur.gov.in/notice_category/recruitment/` | official | Review only |
| 611 | Recruitment · Vellore `https://vellore.nic.in/notice_category/recruitment/` | official | Review only |
| 612 | Recruitment · Vmmc-sjh.mohfw `https://vmmc-sjh.mohfw.gov.in/contractual-and-project-etc-posts-recruitment` | official | Review only |
| 613 | Recruitment · Vocport `https://www.vocport.gov.in/careers/information` | official | Review only |
| 614 | Recruitment · Wanaparthy.telangana `https://wanaparthy.telangana.gov.in/notice_category/recruitment/` | official | Review only |
| 615 | Recruitment · Wardha `https://wardha.gov.in/en/notice_category/recruitment/` | official | Review only |
| 616 | Recruitment · Washim `https://washim.gov.in/en/notice_category/recruitment/` | official | Review only |
| 617 | Recruitment · Wayanad `https://wayanad.nic.in/recruitments/` | official | Review only |
| 618 | Recruitment · Wbadmip.wb `https://wbadmip.wb.gov.in/recruitment` | official | Review only |
| 619 | Recruitment · Wbpolice `https://wbpolice.gov.in/WBP/Common/WBP_RecruitmentNew.aspx` | official | Review only |
| 620 | Recruitment · Wcd.py `https://wcd.py.gov.in/recruitments` | official | Review only |
| 621 | Recruitment · Web.kolhapurcorporation `https://web.kolhapurcorporation.gov.in/recruitmentPage` | official | Review only |
| 622 | Recruitment · Westkhasihills `https://westkhasihills.gov.in/notice_category/recruitment/` | official | Review only |
| 623 | Recruitment · Wmduk `https://wmduk.gov.in/recruitment` | official | Review only |
| 624 | Recruitment · Yadadri.telangana `https://yadadri.telangana.gov.in/notice_category/recruitment/` | official | Review only |
| 625 | Recruitment · Yavatmal `https://yavatmal.gov.in/en/notice_category/recruitment/` | official | Review only |
| 626 | RRB Ahmedabad `https://www.rrbahmedabad.gov.in/` | official | Review only |
| 627 | RRB Ajmer `https://www.rrbajmer.gov.in/` | official | Review only |
| 628 | RRB Bengaluru `https://www.rrbbnc.gov.in/` | official | Review only |
| 629 | RRB Bhopal `https://rrbbhopal.gov.in/` | official | Review only |
| 630 | RRB Bhubaneswar `https://www.rrbbbs.gov.in/` | official | Review only |
| 631 | RRB Bilaspur `https://www.rrbbilaspur.gov.in/` | official | Review only |
| 632 | RRB Chandigarh `https://www.rrbcdg.gov.in/` | official | Review only |
| 633 | RRB Chennai `https://www.rrbchennai.gov.in/` | official | Review only |
| 634 | RRB Gorakhpur `https://www.rrbgkp.gov.in/` | official | Review only |
| 635 | RRB Guwahati `https://www.rrbguwahati.gov.in/` | official | Review only |
| 636 | RRB Jammu-Srinagar `https://www.rrbjammu.nic.in/` | official | Review only |
| 637 | RRB Kolkata `https://www.rrbkolkata.gov.in/` | official | Review only |
| 638 | RRB Malda `https://www.rrbmalda.gov.in/` | official | Review only |
| 639 | RRB Muzaffarpur `https://www.rrbmuzaffarpur.gov.in/` | official | Review only |
| 640 | RRB Patna `https://www.rrbpatna.gov.in/` | official | Review only |
| 641 | RRB Prayagraj `https://www.rrbald.gov.in/` | official | Review only |
| 642 | RRB Ranchi `https://www.rrbranchi.gov.in/` | official | Review only |
| 643 | RRB Secunderabad `https://www.rrbsecunderabad.gov.in/` | official | Review only |
| 644 | RRB Siliguri `https://www.rrbsiliguri.gov.in/` | official | Review only |
| 645 | RRB Thiruvananthapuram `https://www.rrbthiruvananthapuram.gov.in/` | official | Review only |
| 646 | Zilla Parishad · Akola `https://akolazp.gov.in/en/notice-category/recruitments/` | official | Review only |
| 647 | Zilla Parishad · Amravati `https://zpamravati.gov.in/en/notice-category/recruitments/` | official | Review only |
| 648 | Zilla Parishad · Beed `https://www.zpbeed.gov.in/en/notice-category/recruitments/` | official | Review only |
| 649 | Zilla Parishad · Bhandara `https://zpbhandara.maharashtra.gov.in/en/notice-category/recruitments/` | official | Review only |
| 650 | Zilla Parishad · Buldhana `https://zpbuldhana.maharashtra.gov.in/en/notice-category/recruitments-en/` | official | Review only |
| 651 | Zilla Parishad · Chandrapur `https://zpchandrapur.maharashtra.gov.in/en/notice-category/recruitments/` | official | Review only |
| 652 | Zilla Parishad · Chhatrapatisambhajinagar `https://chhatrapatisambhajinagarzp.maharashtra.gov.in/en/notice-category/recruitments/` | official | Review only |
| 653 | Zilla Parishad · Dharashiv `https://zpdharashiv.maharashtra.gov.in/en/notice-category/recruitments-en/` | official | Review only |
| 654 | Zilla Parishad · Dhule `https://zpdhule.maharashtra.gov.in/en/notice-category/recruitments/` | official | Review only |
| 655 | Zilla Parishad · Gadchiroli `https://zpgadchiroli.maharashtra.gov.in/en/notice-category/recruitments/` | official | Review only |
| 656 | Zilla Parishad · Gondia `https://zpgondia.gov.in/en/notice-category/recruitments/` | official | Review only |
| 657 | Zilla Parishad · Hingoli `https://www.zphingoli.gov.in/en/notice-category/recruitments/` | official | Review only |
| 658 | Zilla Parishad · Jalgaon `https://zpjalgaon.gov.in/en/notices-en/recruitment-en/` | official | Review only |
| 659 | Zilla Parishad · Jalna `https://zpjalna.maharashtra.gov.in/en/notice-category/recruitments/` | official | Review only |
| 660 | Zilla Parishad · Kolhapur `https://www.zpkolhapur.gov.in/en/notice-category/recruitments/` | official | Review only |
| 661 | Zilla Parishad · Latur `https://zplatur.gov.in/en/notice-category/recruitments/` | official | Review only |
| 662 | Zilla Parishad · Nagar `https://nagarzp.gov.in/en/notice-category/recruitments/` | official | Review only |
| 663 | Zilla Parishad · Nagpur `https://zpnagpur.maharashtra.gov.in/en/notice-category/recruitments/` | official | Review only |
| 664 | Zilla Parishad · Nandurbar `https://zpnandurbar.maharashtra.gov.in/en/notice-category/recruitments/` | official | Review only |
| 665 | Zilla Parishad · Nashik `https://zpnashik.maharashtra.gov.in/en/notice-category/recruitments/` | official | Review only |
| 666 | Zilla Parishad · Palghar `https://www.zppalghar.gov.in/en/notice-category/recruitments/` | official | Review only |
| 667 | Zilla Parishad · Parbhani `https://zpparbhani.gov.in/en/recruitment/` | official | Review only |
| 668 | Zilla Parishad · Pune `https://www.punezp.gov.in/en/notice-category/recruitment/` | official | Review only |
| 669 | Zilla Parishad · Raigad `https://zpraigad.gov.in/en/notice-category/recruitments/` | official | Review only |
| 670 | Zilla Parishad · Ratnagiri `https://zpratnagiri.gov.in/en/notice-category/recruitments/` | official | Review only |
| 671 | Zilla Parishad · Sangli `https://zpsangli.maharashtra.gov.in/en/notice-category/recruitments/` | official | Review only |
| 672 | Zilla Parishad · Satara `https://www.zpsatara.gov.in/en/notice-category/recruitments/` | official | Review only |
| 673 | Zilla Parishad · Solapur `https://www.zpsolapur.gov.in/en/notice-category/zp-recruitments/` | official | Review only |
| 674 | Zilla Parishad · Thane `https://zpthane.maharashtra.gov.in/en/notice-category/recruitments/` | official | Review only |
| 675 | Zilla Parishad · Wardha `https://zpwardha.maharashtra.gov.in/en/notice-category/recruitments/` | official | Review only |
| 676 | Zilla Parishad · Washim `https://zpwashim.gov.in/en/notice-category/recruitments/` | official | Review only |
| 677 | Zilla Parishad · Yavatmal `https://zpyavatmal.gov.in/en/notice-category/recruitments/` | official | Review only |
| 678 | Sashastra Seema Bal `https://recruitment.ssb.gov.in/advertisementsUrl` | official | First-party manual only |
