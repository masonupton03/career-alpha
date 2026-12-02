# Source discovery report

*Historical record. The project was then named FinanceRadar (renamed CareerAlpha on 2026-12-02), and the pipeline package was `financeradar`.*

> Phase 1 snapshot. Later [access reviews](access_review.md) disabled many sources recommended here, sample job data for every source that is not enabled has been removed from the results file, and `scripts/verify_sources.py` has been replaced by the pipeline.

Checked on 2026-12-02 from a local machine using `scripts/verify_sources.py`. Every request was unauthenticated, sent with the User-Agent `FinanceRadar-discovery/0.1 (university project)`, with a 1.5 s delay (8 s for Workday). Full request logs, samples and field counts are in [`discovery/verification_results.json`](discovery/verification_results.json).

**"Verified"** means the source returned real postings in the scripted run and, where it paginates, page 2 had no IDs in common with page 1 and the last page returned data.

## Result

- 32 sources tested in the scripted run: **26 verified, 6 failed** (all six with HTTP 429).
- **Recommended set: 22 employers**, which meets the minimum of 15 and the target of 20.
- 19 of the 22 do not depend on Workday, the platform that challenged us.
- About **20,400 postings** and roughly **660 requests** per full collection.

## Recommended sources

| # | Employer | ATS | Method | Reported postings | Page size / requests | Pagination check |
|---|---|---|---|---|---|---|
| 1 | JPMorgan Chase | Oracle Recruiting Cloud | GET | 3,786 (`finance` search) | 200 / 19 | pages 1, 2, last |
| 2 | Goldman Sachs | Oracle Recruiting Cloud | GET | 952 | 200 / 5 | pages 1, 2, last |
| 3 | BNY | Oracle Recruiting Cloud | GET | 1,198 | 200 / 6 | pages 1, 2, last |
| 4 | American Express | Oracle Recruiting Cloud | GET | 369 | 200 / 2 | **full walk: 369 unique** |
| 5 | Morgan Stanley | Eightfold | GET | 1,081 | 10 / 109 | pages 1, 2, last |
| 6 | Citi | Eightfold | GET | 2,968 | 10 / 297 | pages 1, 2, last |
| 7 | PayPal | Eightfold | GET | 392 | 10 / 40 | **full walk: 392 unique** |
| 8 | Bank of America | Own JSON servlet | GET | 2,082 | any / 1 | **full walk: 2,082 unique** |
| 9 | Amazon | Own JSON search | GET | 2,968 (`finance` search) | 100 / 30 | **full walk: 2,968 unique** |
| 10 | Mastercard | Workday | POST | 525 | 20 / 27 | pages 1, 2, last |
| 11 | State Street | Workday | POST | 944 | 20 / 48 | pages 1, 2, last |
| 12 | Truist | Workday | POST | 1,235 | 20 / 62 | pages 1, 2, last |
| 13 | Stripe | Greenhouse | GET | 764 | single response | not paginated |
| 14 | Robinhood | Greenhouse | GET | 178 | single response | not paginated |
| 15 | Coinbase | Greenhouse | GET | 260 | single response | not paginated |
| 16 | Block | Greenhouse | GET | 180 | single response | not paginated |
| 17 | Point72 | Greenhouse | GET | 203 | single response | not paginated |
| 18 | William Blair | Greenhouse | GET | 55 | single response | not paginated |
| 19 | AQR | Greenhouse | GET | 44 | single response | not paginated |
| 20 | SoFi | Greenhouse | GET | 59 | single response | not paginated |
| 21 | Plaid | Ashby | GET | 142 | single response | not paginated |
| 22 | Wealthfront | Lever | GET | 18 | single response | not paginated |

Counts are a snapshot and move during the day.

### Endpoints

**Oracle Recruiting Cloud** (JPMorgan, Goldman, BNY, American Express)

```
GET https://{host}/hcmRestApi/resources/latest/recruitingCEJobRequisitions
    ?onlyData=true&expand=requisitionList.secondaryLocations
    &finder=findReqs;siteNumber={site},limit=200,offset={n},sortBy=POSTING_DATES_DESC[,keyword=finance]
```

| Employer | host | siteNumber |
|---|---|---|
| JPMorgan Chase | `jpmc.fa.oraclecloud.com` | `CX_1001` |
| Goldman Sachs | `hdpc.fa.us2.oraclecloud.com` | `LateralHiring` |
| BNY | `eofe.fa.us2.oraclecloud.com` | `CX_1001` |
| American Express | `egug.fa.us2.oraclecloud.com` | `CX_1` |

Total is `items[0].TotalJobsCount`; postings are `items[0].requisitionList`.

**Eightfold**

```
GET https://{host}/api/pcsx/search?domain={domain}&query=&location=&start={n}
```

`morganstanley.eightfold.ai` / `morganstanley.com`, `citi.eightfold.ai` / `citi.com`, `paypal.eightfold.ai` / `paypal.com`. Page size is fixed at 10. The older `/api/apply/v2/jobs` path returns 403 "Not authorized for PCSX" on these tenants.

**Bank of America**

```
GET https://careers.bankofamerica.com/services/jobssearchservlet?start={a}&rows={b}&search=getAllJobs
```

Quirk: `rows` is the **end index**, not a page length. `start=0&rows=3000` returned all 2,082 postings in one response.

**Amazon**

```
GET https://www.amazon.jobs/en/search.json?base_query=finance&offset={n}&result_limit=100&sort=recent
```

**Workday**

```
POST https://{tenant}.wd{N}.myworkdayjobs.com/wday/cxs/{tenant}/{site}/jobs
Content-Type: application/json
{"appliedFacets": {}, "limit": 20, "offset": 0, "searchText": ""}
```

| Employer | tenant | wd | site |
|---|---|---|---|
| Mastercard | `mastercard` | 1 | `CorporateCareers` |
| State Street | `statestreet` | 1 | `Global` |
| Truist | `truist` | 1 | `Careers` |

`total` is only meaningful on the first page; the second page reported `0`.

**Greenhouse:** `GET https://boards-api.greenhouse.io/v1/boards/{token}/jobs?content=true` with tokens `stripe`, `robinhood`, `coinbase`, `block`, `point72`, `williamblair`, `aqr`, `sofi`.

**Ashby:** `GET https://api.ashbyhq.com/posting-api/job-board/plaid`

**Lever:** `GET https://api.lever.co/v0/postings/wealthfront?mode=json`

## Search terms

Only two sources exceed 5,000 postings.

| Source | Query | Reported results |
|---|---|---|
| JPMorgan | none | 6,493 to 6,497 |
| JPMorgan | `finance` (**chosen**) | 3,786 |
| JPMorgan | `financial` | 5,231 (still over the limit) |
| JPMorgan | `credit` | 2,665 |
| JPMorgan | `analyst` | 924 |
| JPMorgan | `"financial analyst"` | 574 |
| Amazon | none | 10,000 (appears to be a cap) |
| Amazon | `finance` (**chosen**) | 2,968 |
| Amazon | `analyst` | 643 |

`finance` is the broadest tested term that stays under 5,000 on both. The term comparisons came from one-off probes and are not in the results file, apart from the chosen term.

## Fields

| ATS | Stable ID | Title | Location | Department | Posted date | Application URL |
|---|---|---|---|---|---|---|
| Oracle | `Id` | `Title` | `PrimaryLocation`, `secondaryLocations` | JPMorgan only (`Department`/`JobFamily`/`JobFunction`); **missing** for Goldman, BNY, Amex | `PostedDate` (ISO date) | constructed from `Id` |
| Eightfold | `id` (also `atsJobId`) | `name` | `locations` | `department` | `postedTs` (epoch seconds) | constructed from `positionUrl` |
| Bank of America | `jobRequisitionId` | `postingTitle` | `location` | `family` / `lob` | `postedDate` (`MM/DD/YYYY`) | constructed from `jcrURL` |
| Amazon | `id_icims` | `title` | `normalized_location` | `job_category` | `posted_date` (text, e.g. `December  2, 2026`) | constructed from `job_path` |
| Workday | `externalPath`; requisition number in `bulletFields[0]` | `title` | `locationsText` (may read "4 Locations"; one of 20 blank on Mastercard) | **missing** | **relative only** (`Posted Today`) | constructed from `externalPath` |
| Greenhouse | `id` | `title` | `location.name` | `departments[].name` (needs `content=true`; blank on 1 of 203 at Point72) | `first_published` | `absolute_url` |
| Ashby | `id` | `title` | `location` | `department` is "All Departments" for all of Plaid; use `team` | `publishedAt` | `applyUrl` |
| Lever | `id` | `text` | `categories.location` | `categories.department` / `team` | `createdAt` (epoch ms) | `applyUrl` |

Constructed URLs were built from the response but **not opened**, so they are unverified.

Field presence was measured over the full board for American Express, PayPal, Bank of America and Amazon, over the whole response for single-response boards, and over the first page only for the rest.

## Backups

| Employer | ATS | Postings | Note |
|---|---|---|---|
| Affirm | Greenhouse | 215 | verified |
| Jane Street | Greenhouse | 220 | verified |
| Ramp | Ashby | 181 | verified |
| Wise | SmartRecruiters | 397 | verified with a full walk, but `api.smartrecruiters.com/robots.txt` disallows all agents except LinkedInBot, so it is left out. `GET https://api.smartrecruiters.com/v1/companies/Wise/postings?limit=100&offset={n}` |

## Rejected or not yet usable

### Failed in the scripted run (HTTP 429)

| Employer | What happened |
|---|---|
| Capital One (Workday `capitalone`/12/`Capital_One`) | Pages 1 and 2 succeeded (total 2,032); the last page (offset 2020) was refused |
| PNC (Workday `pnc`/5/`External`) | Page 1 succeeded (total 1,675); page 2 refused |
| Wells Fargo (Workday `wf`/1/`WellsFargoJobs`) | First request refused. An earlier manual probe returned 1,280 |
| BlackRock (Workday `blackrock`/1/`BlackRock_Professional`) | First request refused. An earlier manual probe returned 246 |
| U.S. Bank (Workday `usbank`/1/`US_Bank_Careers`) | First request refused. An earlier manual probe returned 1,131 |
| Microsoft (Eightfold `apply.careers.microsoft.com`) | First request refused. An earlier manual probe returned a count of 2,086 |

The Workday 429 body inspected during probing was a Cloudflare "Security Check" page. It was not retried within the run or bypassed.

### Other employers on the suggested list

| Employer | Reason | Replacement |
|---|---|---|
| Apple | `GET https://jobs.apple.com/api/v1/search` returned 401 Unauthorized | PayPal |
| Charles Schwab | No JSON endpoint identified. A guessed Workday tenant returned the security check | BNY, Truist |
| Fidelity | The main Workday site `FidelityCareers` returned 429 on both attempts. A smaller site, `targeted`, answered once (162) but is not the full board | State Street |
| Visa | Workday `visa`/5/`Visa` returned 429 on the one attempt. SmartRecruiters `Visa` returns 200 with **zero** postings | Mastercard, American Express |
| Walmart | Guessed Workday endpoint returned 422; no other JSON endpoint identified | Amazon |

Goldman Sachs note: `higher.gs.com/robots.txt` disallows everything except `/roles/`, so its front-end API was not used. The Oracle host above is used instead.

### Seen working in manual probes only (first page, pagination untested)

Huntington 747, MUFG 690, Nasdaq 167, Invesco 199, TransUnion 191, Equifax 164, Salesforce 1,549, NVIDIA 2,000 (round number, possibly a cap), Bank of America's Workday site 1,988. All are Workday.

### Guessed board names that did not work

Greenhouse 404: `squareup`, `marqeta`, `pimco`, `bridgewater`, `lazard`, `evercore`, `guggenheim`, `kkr`. Greenhouse `brex` gave no HTTP response. These show only that the guessed name is wrong, not that the employer lacks a feed.

## Reliability concerns

1. **Workday blocking.** Challenges appeared after a fast first round of probing (0.6 s spacing) and continued intermittently at 8 s spacing. That first round was too fast. GitHub Actions runs from datacenter addresses, which may be challenged more often; **this has not been tested**.
2. **Eightfold volume.** Citi alone needs about 300 requests, and Microsoft's Eightfold tenant returned 429.
3. **Undocumented endpoints.** Oracle, Eightfold, Workday, Bank of America and Amazon feeds are the back ends of career sites and can change without notice. Greenhouse, Ashby, Lever and SmartRecruiters publish their posting APIs.
4. **Terms of use were not reviewed.** robots.txt was only partly informative: several Oracle, Workday and Ashby hosts served none to the script. For the three Eightfold tenants, the results file says "disallowed by parser" because Python's parser stops at the first matching rule; the Eightfold files inspected by hand (Morgan Stanley, Microsoft) disallow `/` but explicitly allow `/api/pcsx`. Citi's and PayPal's files were not read by hand.
5. **Goldman site number.** `LateralHiring`, `CampusHiring` and a made-up value all returned the same 952 postings, so unknown values appear to fall back to a default set. `CX` returned 21 and `CX_1` returned 0.
6. **Shifting pages.** Postings can move between pages during a long walk. The pipeline should deduplicate by ID and compare the row count with the reported total.
7. **False removals.** A failed or partial fetch must never be reported as removed postings. `status.json` should record per-source completeness.
8. **Dates.** Workday dates are relative, so the capture time must be stored inside each raw file for reconstruction to be deterministic. Even then "30+ days" style values cannot give an exact date.
9. **Repository growth.** Extrapolating from first-page sizes, one collection is about 75 MB of JSON, perhaps 10 to 18 MB gzipped, or several GB a year if committed daily. Amazon, JPMorgan, Citi and Stripe are the largest.
10. **Runtime.** About 660 requests at the delays above is roughly half an hour.
