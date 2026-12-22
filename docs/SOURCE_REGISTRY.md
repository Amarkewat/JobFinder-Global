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
