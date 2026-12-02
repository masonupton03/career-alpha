# Access and terms review

Reviewed 2026-12-02. This is an engineering review, not legal advice. Terms pages were read through an automated fetch tool; re-read the originals before relying on a quote.

## Policy applied

| Level | Meaning | Default |
|---|---|---|
| `documented_api` | The ATS vendor publicly documents the unauthenticated posting API | enabled |
| `unresolved` | No prohibition found, but terms were not read or do not settle it | disabled |
| `restricted` | Terms that were read restrict automated access or redistribution | disabled |

The loader refuses to enable an `unresolved` or `restricted` source unless its configuration carries an `approval` note.

## Documented posting APIs (19 sources, enabled)

| Vendor | Documentation says | robots.txt |
|---|---|---|
| [Greenhouse](https://docs.greenhouse.io/job-board.html) | Only application submission needs authentication. "Requests may be rate limited for security and traffic reasons." Page partly truncated when read | `boards-api.greenhouse.io` disallows only `/embed/` |
| [Lever](https://github.com/lever/postings-api) | "all job postings in the `published` state are publicly viewable. These jobs may be scraped by third parties." | `api.lever.co` allows all, `Crawl-delay: 1` (we use 1.5 s) |
| [Ashby](https://developers.ashbyhq.com/docs/public-job-posting-api) | Public endpoint returning all currently published postings | `api.ashbyhq.com/robots.txt` returns 401 |

**Still unresolved for these 19:**

- None of the three pages grants a licence to **republish** posting content, and none states a read rate limit.
- Raw snapshots include full job descriptions, which are the employers' text. Committing them to a public repository is redistribution.
- The individual employers' own website terms were **not** reviewed.
- Ashby marks some postings `isListed: false` ("only available via direct link"). The first collection contained none. If one appears it will be stored, because the assignment requires keeping every returned posting.

## Restricted (disabled)

| Source | What was read |
|---|---|
| Amazon | [Conditions of Use](https://atoz.amazon/conditions-of-use), reached from the amazon.jobs footer: no "collection or use of any job postings, descriptions, or benefits-related information" and no "data mining, robots, or similar data gathering and extraction tools". The text names the atoz.amazon services, so its reach over amazon.jobs is not certain |
| BNY | [Terms of Use](https://www.bny.com/corporate/global/en/terms-of-use.html): forbids using "any robot, spider, intelligent agent, other automatic device … or automated systems". Covers bny.com; the job feed is on an Oracle host |
| JPMorgan Chase | [Terms and conditions](https://www.jpmorganchase.com/legal/terms-and-conditions): content may not be copied, distributed, or "stored for subsequent use" without written consent. Covers jpmorganchase.com |
| Truist | [Terms and conditions](https://www.truist.com/terms-and-conditions): "No part of this information may be redistributed, copied, or reproduced without the prior written consent". Covers that website |

## Unresolved (disabled)

| Source | State |
|---|---|
| Goldman Sachs | Terms page returned 403; not retried |
| American Express | Terms page failed to load |
| Morgan Stanley | Terms page timed out twice. robots.txt on the Eightfold host explicitly allows `/api/pcsx` |
| Citi | Terms not found. robots.txt allows `/api/pcsx` |
| PayPal | Terms text not retrieved. robots.txt allows `/api/pcsx` |
| Bank of America | Website terms not found. robots.txt allows all |
| Mastercard | Terms page returned 403; not retried |
| State Street | Terms not found |

The [Eightfold acceptable use policy](https://eightfold.ai/acceptable-use-policy/) has no scraping clause in the text read. [Workday's site terms](https://www.workday.com/en-us/legal/site-terms.html) forbid "data mining, robots or similar data gathering or extraction methods" on Workday's own sites; whether that reaches employer job boards on `myworkdayjobs.com` is unclear, and those boards also returned security challenges in Phase 1.

## Not integrated

Wise (SmartRecruiters) was verified in Phase 1, but `api.smartrecruiters.com/robots.txt` disallows general agents. No adapter was built for it.

## Phase 1 note

Phase 1 sent a small number of requests to sources now marked restricted, before their terms had been read. `docs/discovery/verification_results.json` still holds one sample title and link from each.

## To enable a disabled source

1. Read its terms yourself, or obtain written permission.
2. In `config/employers.toml` set `enabled = true` and add `approval = "who, when, on what basis"`.
3. Run `python -m financeradar run --only <id>` and check the result.
