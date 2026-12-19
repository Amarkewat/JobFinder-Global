# Source registry · 19 December 2026

Read-only reconciliation of 58 source records against backend/app/data/candidate_sources.py. All 55 candidate URLs matched. The other three rows were entered or discovered separately. No grant or source was changed. See [observed health](SOURCE_HEALTH.md) for the distinct live extraction samples.

| Scope | Reachable | Restricted | Error or unreachable | Unchecked | Total |
|---|---:|---:|---:|---:|---:|
| Original candidate catalog | 36 | 15 | 4 | 0 | 55 |
| Entire local registry | 38 | 15 | 4 | 1 | 58 |

The method is a stored integration preference. Status and on/off are the registry fields. Last check is availability and UTC time, independent of the permission record. A restricted result can reflect a failed robots check even on a manual candidate. External search means link only. Manual-only sources must never be scheduled for scraping. No domain blocks were present at inspection.

The rights columns below use the order **collect / store / reuse / republish / commercial**. Zero means denied, one means the operator set the flag. No grant means no permission row. “Same URL” is the URL in that row’s source column, placed there by candidate seeding. Neither a URL nor a robots file establishes a license. All 55 permission rows have 10 requests per minute configured, no expiry date, and no browser permission. API and RSS hints are metadata, not grants. Robots values are the stored permission metadata and may predate the last health observation.

The two former pilot feed records (`#32` We Work Remotely and `#37` Himalayas) previously held affirmative collection/storage/reuse/republication flags backed solely by `/robots.txt` (`commercial=0`), and `#56` (`www.wellfound.com`) was an enabled manual duplicate. During Phase 3.1B remediation (`f3b19c4d2e10`), `#32` and `#37` were disabled (`validated · off`), reclassified to `evidence_quality='robots_only'`, and had their `/robots.txt`-backed permissions revoked (`0 / 0 / 0 / 0 / 0`) while retaining original evidence URLs; `#56` was disabled and marked `restricted · off` to match `#36`. All 58 sources now have `enabled=0`. The scanner maps We Work Remotely to `https://weworkremotely.com/remote-jobs.rss` and Himalayas to `https://himalayas.app/jobs/api?limit=10`, with zero collection authorized or running.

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

For updates, read current public URLs and structured flags in local read-only mode. Verify catalog membership by normalized URL. Review any new host, path, evidence or restriction for privacy before documenting it. Do not export raw permission notes, internal records, personal contacts or query strings. Keep historical probe evidence separate from later health checks. See [the Phase 3.1 read-only audit](PHASE_3_1_AUDIT.md) for the per-source rights and verification gap assessment of `#32`, `#37`, `#56`, `#57`, and `#58`.
