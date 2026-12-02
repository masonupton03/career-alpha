# Access and terms review

Reviewed 2026-12-02. This is an engineering review, not legal advice. Pages were read through an automated fetch tool; re-read the originals before relying on any statement.

## Two different questions

1. **Can the postings be requested?** For the 16 enabled employers, yes: the platform vendor documents an unauthenticated posting API.
2. **May they be stored and republished in a public repository?** **Not established for any employer.** No vendor documentation or employer document read here grants that permission. A public API is not a licence.

## Policy applied

| Level | Meaning | Default |
|---|---|---|
| `documented_api` | Vendor documents the unauthenticated posting API, and no applicable employer restriction was identified | enabled |
| `unresolved` | No documented API to rely on, and terms were not read or do not settle it | disabled |
| `restricted` | A document that was read, and that applies to any visitor of the employer's website, restricts robots, copying or redistribution | disabled |

Those website terms name the employer's website, while the feeds are on the platform's host, so whether they reach the feed is uncertain. Until that is resolved, the source stays off. The loader refuses to enable a `restricted` or `unresolved` source without an `approval` note.

## Platform terms (apply to the API)

| Vendor | API documentation | Vendor terms read | robots.txt |
|---|---|---|---|
| [Greenhouse](https://docs.greenhouse.io/job-board.html) | GET endpoints need no authentication; "Requests may be rate limited for security and traffic reasons." No caching or redistribution text found. Page partly truncated | [Master Subscription Agreement](https://www.greenhouse.com/master-subscription-agreement) is a customer contract (partly truncated); no terms for anonymous callers found | disallows only `/embed/` |
| [Ashby](https://developers.ashbyhq.com/docs/public-job-posting-api) | Public endpoint for published postings; no usage or redistribution terms | [Customer Terms](https://www.ashbyhq.com/terms) apply to customers; a further terms page linked from their hub was not read | `/robots.txt` returns 401 |
| [Lever](https://github.com/lever/postings-api) | "all job postings in the `published` state are publicly viewable. These jobs may be scraped by third parties." No licence text | [Terms of Service](https://www.lever.co/legal/terms-of-service) are framed for customers | allows all, `Crawl-delay: 1` (we wait 1.5 s) |

## Position in brief

| Category | Which sources | What it means |
|---|---|---|
| Restriction confirmed to apply to the feed | **None** among the 16 enabled | |
| Restriction in an employer's website terms; reach over the platform feed uncertain | Seven disabled employers: Point72, General Atlantic, DRW, IMC Trading, AQR, Robinhood, Chime | Kept disabled; no job data of theirs is stored |
| No explicit licence to redistribute | **All 16 enabled** | Public access is documented; permission to republish is not given |
| Employer terms not read | Coinbase, SoFi, Block, Wealthfront, Affirm, Ramp, Upstart | A restriction could exist and not be known |
| Closest call | William Blair | Loosely worded social-media disclaimer |

Exposure differs by place: the website and `history.csv` carry titles, locations, departments, dates and links; the raw files in the repository also carry full descriptions for Plaid, Ramp, Column, Modern Treasury and Wealthfront.

## If a public repository is not acceptable

None of these is approved until the instructor says so.

| Option | Keeps | Gives up |
|---|---|---|
| **A. Private repository, instructor invited as collaborator, Pages on a paid plan such as GitHub Pro** | Daily runs, data commits, issues, tests on push, full history, live website and PWA | A public repository. The website itself is [publicly reachable](https://docs.github.com/en/pages/getting-started-with-github-pages/creating-a-github-pages-site), so metadata for all 16 employers is still published; raw files stay private. The badge shows only to people with access |
| **B. Private repository on GitHub Free, instructor invited** | Daily runs, data commits, issues, tests, full history; nothing is published | Public repository and live website. The site would be shown by local preview and screenshots |

On GitHub Free, [Pages needs a public repository](https://docs.github.com/en/pages/getting-started-with-github-pages/creating-a-github-pages-site). Private repositories draw on an [included monthly Actions allowance](https://docs.github.com/en/billing/concepts/product-billing/github-actions), which a few minutes a day should stay within. Whether a student benefit provides Pro was not confirmed.

Moving the raw files out of the repository is not offered: the assignment requires them there.

Suggested message to the instructor:

> My pipeline stores unmodified responses from documented public job-board APIs, five of them with full job descriptions. I found no terms that apply to those feeds and forbid reading them, but none that licenses republication, and I could not read seven employers' own terms. May I submit a public repository and GitHub Pages site as specified? If you would rather I did not, would a private repository with you as collaborator be acceptable, with the website public (metadata only) or shown locally?

## What actually governs the feed

A focused second look, to separate terms that reach the career feed from unrelated corporate website terms.

| Document | Does it bind an anonymous reader of the feed? |
|---|---|
| Greenhouse Job Board API documentation | It is the vendor's description of the feed: no authentication, possible rate limiting. It neither licenses nor forbids republication |
| Ashby public posting API documentation | Same: describes public access, grants and forbids nothing about reuse |
| Ashby Customer Terms (`/resources/terms`) | No. They bind Ashby's business customers; nothing in them addresses the public posting API or job boards |
| Lever postings API documentation | States that published postings are publicly viewable and may be scraped by third parties. No licence text |
| Vendor customer agreements (Greenhouse MSA, Lever terms) | No. Contracts with customers |
| robots.txt on the feed hosts | `boards-api.greenhouse.io` disallows only `/embed/`; `api.ashbyhq.com` answers 401; `jobs.ashbyhq.com` disallows `/api/`, `/b/` and `/meeting/` on that host, which the collector does not use. `jobs.lever.co` (a different host from the API) allows crawling with `Crawl-delay: 1` and signals `search=yes, ai-train=no, use=reference` |
| An employer's own website terms | Uncertain. They name the employer's website, not the platform host |

`job-boards.greenhouse.io/coinbase` redirects to Coinbase's own careers site; it was not followed.

**Conclusion:** nothing read prohibits anonymous reading of the documented feeds, and nothing read grants permission to republish. Publishing is therefore a judgment for the project owner, ideally confirmed with the instructor.

## Metadata-only options for Ashby and Lever (checked again for the final audit)

Both documentation pages were read in full on 2026-12-02. **Neither documents a way to list postings without descriptions.**

| Platform | Documented list parameters | Result |
|---|---|---|
| [Lever](https://github.com/lever/postings-api) | `mode`, `skip`, `limit`, `location`, `commitment`, `team`, `department`, `level`, `group`, and `css`/`resize` for iframe mode | None selects fields. JSON mode always includes the description fields. HTML and iframe modes are pages, and using them would be scraping. The single-posting endpoint adds requests and returns descriptions too |
| [Ashby](https://developers.ashbyhq.com/docs/public-job-posting-api) | `includeCompensation` only | `descriptionHtml` and `descriptionPlain` are always returned; no other unauthenticated endpoint is documented |

So Plaid, Ramp, Column, Modern Treasury and Wealthfront cannot be requested without descriptions. Removing them after collection would alter the raw responses the assignment requires, so it is not done. The remaining choices are to publish with that known, to disable the sources for future runs (one source to spare above 15, and stored snapshots stay), or to ask the instructor.

Also noted: Ashby's documented fields do not include a posting identifier and Lever's do not include a creation date, although current responses carry both. Ashby marks some postings `isListed: false`, to be shown only by direct link; none of the postings in the current snapshots is marked so.

## Requesting less

| Platform | Without descriptions? | What is requested |
|---|---|---|
| Greenhouse | **Yes.** `content` is optional | `/jobs` plus `/departments`. `/jobs` returned `first_published` for all 762 postings in a test on Stripe, and `/departments` covered the same 762. `first_published` is not in the documented example for the list, so if it disappeared `posted_date` would become empty |
| Ashby | No. The only documented parameter is `includeCompensation` | the full board, descriptions included |
| Lever | No. No field selection is documented | the full board, descriptions included |

Raw files keep the exact responses to these requests. Greenhouse responses still include other fields the employer publishes (for example requisition identifiers and custom metadata). Raw files for the Ashby and Lever employers (Plaid, Ramp, Column, Modern Treasury, Wealthfront) contain full descriptions.

## Enabled employers (16)

**No applicable restriction identified in what was read**

| Employer | What was read | Caveat |
|---|---|---|
| Stripe | Legal index, [Services Agreement](https://stripe.com/legal/ssa), privacy page | No visitor terms listed. The agreement restricts copying the "Stripe Website", but governs business account holders. Partly truncated |
| William Blair | [Disclosures](https://www.williamblair.com/Disclosures) | No website terms linked. A social media disclaimer bans bot copying and redistribution; its defined "Site" is social media pages, but later wording is loose. **Closest call on this list** |
| Plaid | Part of the [legal hub](https://plaid.com/legal/) | No website terms found in the portion read; most of the page was not read verbatim |
| Jane Street | [Disclosures and policies](https://www.janestreet.com/disclosures-and-policies/) | No website terms linked |
| Virtu Financial | [Legal page](https://www.virtu.com/legal/) | No website terms; linked business-terms PDFs not read |
| Cross River | Homepage footer, careers page | No terms of use linked; other legal pages not read |
| Column | Homepage footer | Only privacy documents linked |
| Modern Treasury | [Terms of Use](https://www.moderntreasury.com/legal/terms-of-use) | Governs the payments application, including a scraping ban on those services. About 70% read verbatim |
| Gemini | [Legal Notice](https://www.gemini.com/legal/legal-notice) | Trademarks and disclosures only; site policy and account agreements not read |

**Terms could not be read — unresolved**

| Employer | State |
|---|---|
| Coinbase | Homepage returned 403; not retried |
| SoFi | Homepage returned 403; not retried |
| Block | [Legal page](https://block.xyz/legal) failed to parse |
| Wealthfront | Footer not captured, so no terms located |
| Affirm | [Terms page](https://www.affirm.com/terms) loaded without its text |
| Ramp | [Terms page](https://ramp.com/legal/platform-agreement) loaded without its text |
| Upstart | [Terms page](https://upstart.com/terms) loaded without its text |

These seven rest on the platform's documentation alone. Read them before publishing.

## Disabled after the second review

| Employer | Document | Restriction |
|---|---|---|
| Point72 | [Terms of Use](https://point72.com/terms-of-use/) | No robots, crawlers or scraping without written approval; no redistribution |
| General Atlantic | [Terms and Conditions of Use](https://www.generalatlantic.com/legal-disclaimer/) | No robots to harvest for commercial purposes; no retransmission without consent |
| DRW | [Terms of use](https://www.drw.com/terms-of-use) | No copying, distribution or database storage without written consent |
| IMC Trading | [Disclaimer](https://www.imc.com/us/disclaimer-cookie-policy) | Information may not be distributed, published or reproduced to third parties |
| AQR | [Terms of Use](https://www.aqr.com/Terms-of-Use) | No reproduction, distribution or publication without written consent |
| Robinhood | [Terms & Conditions](https://cdn.robinhood.com/assets/robinhood/legal/Robinhood%20Terms%20and%20Conditions.pdf) | No copying, republishing or distribution without written consent |
| Chime | [User Agreement](https://www.chime.com/policies/chime/user-agreement/) | Anyone using the websites may not copy, distribute or retransmit. Mostly a customer agreement; partly truncated |

## Disabled in the first review

| Source | State |
|---|---|
| Amazon | Restricted: [Conditions of Use](https://atoz.amazon/conditions-of-use) forbid collecting job postings and using robots |
| BNY | Restricted: [Terms of Use](https://www.bny.com/corporate/global/en/terms-of-use.html) forbid robots and automated systems |
| JPMorgan Chase | Restricted: [terms](https://www.jpmorganchase.com/legal/terms-and-conditions) forbid copying, storing or distributing without consent |
| Truist | Restricted: [terms](https://www.truist.com/terms-and-conditions) forbid redistribution without consent |
| Goldman Sachs, Mastercard | Unresolved: terms page returned 403 |
| American Express, Morgan Stanley | Unresolved: terms page failed or timed out |
| Citi, PayPal, Bank of America, State Street | Unresolved: terms not found or not retrieved. robots.txt allows the feed for Citi, PayPal and Bank of America |

The [Eightfold acceptable use policy](https://eightfold.ai/acceptable-use-policy/) has no scraping clause in the text read. [Workday's site terms](https://www.workday.com/en-us/legal/site-terms.html) forbid robots on Workday's own sites; their reach to `myworkdayjobs.com` is unclear.

Other employers reviewed as possible replacements, and not enabled, are listed in [`config/candidates.toml`](../config/candidates.toml). Wise is not integrated because `api.smartrecruiters.com/robots.txt` disallows general agents.

## Earlier requests and removed data

Phase 1 and Phase 2 sent requests to some sources before their terms had been read. Sample job data for every source that is not enabled has been removed from the discovery results.

## To enable a disabled source

1. Read its terms yourself, or obtain written permission.
2. In `config/employers.toml` set `enabled = true` and add `approval = "who, when, on what basis"`.
3. Run `python -m careeralpha run --only <id>` and check the result.
