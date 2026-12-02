# CareerAlpha

**Finance Career Intelligence**: Discover opportunities. Analyze the market. Find your edge.

[![tests](https://github.com/masonupton03/career-alpha/actions/workflows/tests.yml/badge.svg?branch=main)](https://github.com/masonupton03/career-alpha/actions/workflows/tests.yml)

*The badge and the site address (`https://masonupton03.github.io/career-alpha/`) start working only after the repository is published and the workflow has run.*

Daily finance job market intelligence: a Python pipeline that records what a watch list of employers publishes, and an installable web app that reports what changed. A university Financial Data Analytics project, focused on finance analyst and closely related roles (financial analysis, credit and credit risk, investment analysis, treasury, FP&A, asset management, commercial and investment banking).

## Status

| Part | State on 2026-12-02 |
|---|---|
| Pipeline | Built; run only on a local machine |
| Website and PWA | Built and tested locally in Chromium |
| **Local collection dates** | **1** (2026-12-02). This is `days_with_success` in `status.json` |
| **Verified successful GitHub Actions run dates** | **0**. No workflow has ever run |
| Public repository and GitHub Pages | **Not published**; waiting on a [source-permission decision](docs/access_review.md) |
| Assignment target of seven successful run days | **Not met** |

`days_with_success` counts distinct dates that hold raw files, wherever they were collected. It is not evidence of a GitHub Actions run. Remote runs are to be recorded here only after they are checked on GitHub.

The requirement-by-requirement position is in the [submission audit](docs/final_audit.md).

## The website

| Page | Contents |
|---|---|
| `index.html` (Today) | Last successful collection and freshness; open, finance-related, new and removed counts; collection dates; new and removed postings with application links; employer coverage; per-source health |
| `browse.html` | Open postings, finance-related by default; employer, location, days-open and title filters; seven sort orders; shortlist stars kept in the browser; shortlist-only view; filters saved in the address; 50 per page; CSV export |
| `market.html` | The six report sections below, each with a heading that states the finding, an explanation, a chart and a data table |

Every figure is computed in the browser from `data/history.csv`, so the pages change as history grows. `status.json` supplies the run time, the source results and the count of collection dates; the Today page warns if its totals disagree with the history.

### Market definitions

Postings with `first_run` true were already open when their source was first watched, so their start date is unknown.

| Section | Definition |
|---|---|
| 1. New postings per day | Postings first seen on each day, excluding first-run postings; all and finance-related |
| 2. Removed postings per day | Postings with a removed date on each day |
| 3. Open postings per employer | As of the last run |
| 4. Days open | For removed, non-first-run postings: removed date minus first-seen date. Reports the median |
| 5. Share removed within seven days | Denominator: non-first-run postings first seen at least seven days before the last run, open or removed. Numerator: those removed seven days or less after first being seen |
| 6. Top locations | The 15 most frequent location values among open postings, as published; optionally split where a posting lists several |

When a figure cannot be calculated the page says **Insufficient historical data**; it never shows zero in its place. A day with no collection is drawn as a gap. A removed posting is one no longer listed, **not** a confirmed hire.

`market.html?demo=1` shows the report with invented data generated in the browser. It is opt-in, labelled synthetic on every section, uses fictitious names and dates, and never touches `data/`.

### App behaviour

Installable, with a manifest, icons and a service worker. Everything is network-first: the saved copy is used only when the network fails or takes more than eight seconds, and the page then says it is showing a saved run. After one visit all three pages work offline. Each release gets a new cache version. Light and dark themes follow the system until changed. No third-party scripts, fonts or analytics.

## Using the website

1. **Today** opens on the last collection. Check the freshness chip (it turns to *Out of date* after 36 hours) and any warning about failed sources, then the new and removed lists. *Finance* and *All* switch what is listed; titles open the employer's application page in a new tab.
2. **Browse** starts with finance-related openings. Combine the filters on the left (on a phone, tap *Filters*); remove one with its chip or use *Reset filters*. The star adds a posting to your shortlist; *Shortlist only* shows it. *Export CSV* downloads the filtered list.
3. **Market** reads top to bottom. Hover, tap or focus a bar for its figures; *View data table* gives the same numbers as text. **Explore Historical Demo** shows the report on invented data; *Return to live data* leaves it.
4. **Install** with the browser's install or *Add to Home Screen* command. Once a page has loaded, the app opens without a connection and says which run it is showing.

## Employer sources

16 employers are enabled, all through publicly documented, unauthenticated JSON posting APIs. No HTML scraping is used by the pipeline, and every posting a source returns is kept, whether or not it is a finance role.

| Employer | ATS | Endpoint requested | Employer terms |
|---|---|---|---|
| Stripe | Greenhouse | `https://boards-api.greenhouse.io/v1/boards/stripe/jobs` | no applicable restriction found in what was read |
| Coinbase | Greenhouse | `https://boards-api.greenhouse.io/v1/boards/coinbase/jobs` | **not read** |
| Block | Greenhouse | `https://boards-api.greenhouse.io/v1/boards/block/jobs` | **not read** |
| William Blair | Greenhouse | `https://boards-api.greenhouse.io/v1/boards/williamblair/jobs` | no applicable restriction found in what was read |
| SoFi | Greenhouse | `https://boards-api.greenhouse.io/v1/boards/sofi/jobs` | **not read** |
| Plaid | Ashby | `https://api.ashbyhq.com/posting-api/job-board/plaid` | no applicable restriction found in what was read |
| Wealthfront | Lever | `https://api.lever.co/v0/postings/wealthfront?mode=json` | **not read** |
| Affirm | Greenhouse | `https://boards-api.greenhouse.io/v1/boards/affirm/jobs` | **not read** |
| Jane Street | Greenhouse | `https://boards-api.greenhouse.io/v1/boards/janestreet/jobs` | no applicable restriction found in what was read |
| Ramp | Ashby | `https://api.ashbyhq.com/posting-api/job-board/ramp` | **not read** |
| Upstart | Greenhouse | `https://boards-api.greenhouse.io/v1/boards/upstart/jobs` | **not read** |
| Virtu Financial | Greenhouse | `https://boards-api.greenhouse.io/v1/boards/virtu/jobs` | no applicable restriction found in what was read |
| Cross River | Greenhouse | `https://boards-api.greenhouse.io/v1/boards/crossriverbank/jobs` | no applicable restriction found in what was read |
| Column | Ashby | `https://api.ashbyhq.com/posting-api/job-board/column` | no applicable restriction found in what was read |
| Modern Treasury | Ashby | `https://api.ashbyhq.com/posting-api/job-board/moderntreasury` | no applicable restriction found in what was read |
| Gemini | Greenhouse | `https://boards-api.greenhouse.io/v1/boards/gemini/jobs` | no applicable restriction found in what was read |

Greenhouse boards are requested without job descriptions (a second request, `/departments`, supplies department names). Neither Ashby nor Lever documents a way to omit descriptions. 19 more sources are configured but disabled because of access or terms questions. **Having a public API does not by itself give permission to republish postings, and that question is still open**; see the [access review](docs/access_review.md). (`scripts/check_links.py` opens a few job pages only to test that links work.)

### Search terms

A board with more than 5,000 postings must be queried with a search term. **No enabled source needs one.** Two disabled sources are configured with `finance`:

| Source | Unfiltered size (2026-12-02) | Term |
|---|---|---|
| JPMorgan Chase | about 6,500 | `finance` |
| Amazon | at least 10,000 (apparent cap) | `finance` |

### Adding an employer

Add a block to `config/employers.toml`:

```toml
[[sources]]
id = "example"
employer = "Example Co"
ats = "greenhouse"
enabled = true
access = "documented_api"
params = { token = "example" }
```

At least 15 sources must stay enabled.

## Classification rule

`in_role` marks the target role, finance analyst and closely related work. It is decided from the posting **title** alone: lower-cased, `&` read as `and`, punctuation removed, matched on whole words. A title is in role if it matches **at least one include group and no exclude group**.

### Include groups

| Group | Examples of matched phrases |
|---|---|
| Financial analysis | financial analyst, finance manager, analyst finance, strategic finance, finance and strategy |
| FP&A | FP&A, financial planning |
| Credit | credit analyst, credit risk, credit policy, private credit, commercial credit, commercial lending, asset quality, underwriter, underwriting |
| Investment analysis | investment analyst, equity research, research analyst, research associate, fundamental researcher, sector analyst, private equity analyst, private capital |
| Investment banking and M&A | investment banking, mergers and acquisitions, M&A, corporate development |
| Portfolio and asset management | portfolio manager, portfolio analyst, asset management |
| Private banking and wealth | private banker, private wealth, PWM, wealth management, financial planner |
| Commercial and corporate banking | commercial banker, corporate banking, commercial relationship manager |
| Quantitative research and analytics | quantitative analyst, quantitative researcher, quantitative strategist, quantitative analytics |
| Investor relations | investor relations |
| Treasury and liquidity | treasury, treasurer, liquidity management, asset liability management, financial resource management, financing specialist, prime financing |
| Corporate, fund and structured finance | corporate finance, fund finance, project finance, structured finance, structured credit, whole loan trading |
| Valuation | valuation |
| Capital markets | capital markets |
| Financial risk | financial, market, liquidity, counterparty, investment, treasury, clearing, model, quantitative or FX risk; chief risk officer |

### Exclude groups

Engineering and architecture; accounting; strategic partnerships and partner development; recruiting; legal, compliance and audit; administrative; teller, personal banker and branch roles; sales roles; product, project and program management, marketing and design; human resources; customer support, systems analyst, IT asset and user research.

The code is [`careeralpha/classify.py`](careeralpha/classify.py); judgment calls and known misses are in [docs/classification.md](docs/classification.md).

## How the pipeline works

Each day: collect every enabled source → store the exact responses → rebuild history from the raw files alone → write the run status → commit → open or update a GitHub Issue listing new and removed postings.

- A source is saved only if its collection is complete. A large drop in count is collected again before it is believed.
- A run succeeds when it finishes and commits, even if some sources failed; those have `ok: false`. It fails if no source could be collected, or if collection, reconstruction, verification or the commit fails.
- `days_with_success` counts distinct dates holding raw files. Repeat runs on one day do not add to it. Dates are UTC.

Details: [docs/architecture.md](docs/architecture.md).

## Running it

Requires Python 3.12.

```bash
python3.12 -m venv .venv
source .venv/bin/activate
pip install -r requirements-dev.txt

python -m careeralpha run        # live collection (contacts the employers' job APIs)
python -m careeralpha verify     # check committed outputs against raw files
python -m careeralpha issue --dry-run

python scripts/build_site.py --serve 8000    # preview at http://127.0.0.1:8000/
python scripts/build_site.py --out _site     # build the deployable folder
```

Opening the HTML files directly from disk does not work; browsers block data loading and service workers there.

## Rebuilding the data

`data/history.csv` is derived entirely from `data/raw/`. It reads no earlier CSV, status file, clock or network.

```bash
python -m careeralpha history    # rewrite data/history.csv from data/raw/
python -m careeralpha verify     # confirm the CSV and status.json match a fresh rebuild
git diff --exit-code data/        # unchanged raw files give a byte-identical CSV
```

`status.json` also records when the run happened, so it is written only by `run`.

## Tests

```bash
python -m pytest                      # pipeline tests; offline, synthetic fixtures

pip install -r requirements-browser.txt
python -m playwright install chromium
python -m pytest                      # now includes the browser tests
python -m pytest tests/browser        # browser tests only
```

Browser tests skip if Playwright is missing; set `CAREERALPHA_REQUIRE_BROWSER=1` to make that a failure. They cover the Today figures, every Browse filter and sort, the shortlist, all six Market sections, insufficient-history states, mobile layout, themes, text contrast, offline use, the manifest and service worker, links, and hosting under a project subdirectory. Expected values come from [`tests/browser/oracle.py`](tests/browser/oracle.py), a separate standard-library implementation that shares no code with the pipeline or the website, applied to both the committed data and a synthetic multi-day history.

## Files

| Path | Contents |
|---|---|
| `careeralpha/` | Pipeline: configuration, HTTP, one adapter per ATS, collection, history, status, issues, classification |
| `config/employers.toml` | Watch list, with the access level of each source |
| `config/candidates.toml` | Employers recorded for later; not collected |
| `data/raw/YYYY-MM-DD/<source>.json.gz` | Compressed original responses and request metadata |
| `data/history.csv` | One row per posting, rebuilt from raw files |
| `data/status.json` | Result of the latest run |
| `site/*.html` | The three pages |
| `site/assets/js/metrics.js` | Every statistic, as pure functions |
| `site/assets/js/{today,browse,market}.js` | One script per page |
| `site/assets/js/{data,csv,ui,charts,filters,theme}.js` | Loading and validation, CSV, page furniture, charts, filtering, theme |
| `site/assets/js/demo-fixture.js` | Synthetic data for the demonstration only |
| `site/sw.js`, `site/manifest.webmanifest`, `site/assets/icons/` | The installable app |
| `scripts/build_site.py` | Assembles the Pages artifact and versions the service worker |
| `scripts/check_links.py` | Samples application links |
| `tests/` | pytest suites; `tests/browser/` drives Chromium |
| `.github/workflows/` | `tests.yml`, `daily.yml`, `pages.yml` |
| `tests/fixtures/` | Small synthetic ATS responses |
| `pytest.ini`, `requirements*.txt` | Test settings; runtime, test and browser dependencies |
| `docs/` | Audit, deployment checklist, architecture, classification, access review, reports, discovery evidence, later ideas |

## Deployment

| Workflow | Runs | Does |
|---|---|---|
| `tests.yml` | every push, pull request, and when dispatched | pytest and data verification; browser tests |
| `daily.yml` | 11:17 UTC daily, and manually, on `main` | collect, verify, commit data, open or update the issue, dispatch tests and Pages |
| `pages.yml` | pushes touching the site or data, and when dispatched | verify, build, deploy |

The Pages artifact is built from an allowlist: the files in `site/` plus `data/history.csv` and `data/status.json`. Raw snapshots, code and documents are not deployed. (In a **public repository** the raw files are still visible in Git, which is part of the open permission question.)

Commits pushed by a workflow's own token do not start `push` workflows, so `daily.yml` starts `tests.yml` and `pages.yml` for each data commit with `workflow_dispatch`, which GitHub allows.

To publish, once approved, follow the [deployment checklist](docs/deployment_checklist.md).

## Limitations

- **One local collection date, no remote runs.** New, removed, days-open and seven-day figures cannot be calculated yet. The earliest run that can have a seven-day figure is 2026-12-10.
- **A failed or missed day delays removals.** The removal date is the first complete collection without the posting, which can overstate days open. A posting from a failed source still counts as open in the seven-day share.
- **Reappearing postings** have their removal cleared, as the definitions require, so earlier daily removal counts can change.
- **Two platforms' dates and identifiers lean on observed fields.** Ashby's documentation lists no posting `id`, and its `publishedAt` is the last publication time; Lever's lists no `createdAt`. Both are present in current responses.
- **Removal is not hiring.** A posting can disappear because it was filled, withdrawn, merged or reposted. A repost under a new identifier counts as new.
- **Not the whole market.** The watch list is employers with a documented public feed, mostly fintech and trading firms, with few traditional banks or asset managers. One employer (William Blair) supplies about a third of finance-related openings, and Stripe a third of all openings.
- **Title-only classification** admits some borderline roles and misses finance roles with generic titles.
- **Locations are free text** with several spellings of the same place.
- **No salary, requirement or remote-work fields** are shown; none are inferred.
- **Dates:** `posted_date` is the employer's publication date; `first_seen` is when this tool first saw the posting. Both are UTC.
- **Reproducibility:** history is rebuilt from raw files, but changing an adapter or the classification rule changes how old files are read.
- **Scheduling:** GitHub can delay or drop scheduled runs and pauses schedules in inactive public repositories.
- **Storage:** about 0.8 MB of raw files per run; daily snapshots in Git will not scale to many more employers ([notes](docs/version2.md)).
- **Browser testing** used Chromium only. Safari, Firefox and physical devices were not tested.
- Shortlists stay in one browser and are not synchronised.

## Documentation

- [Submission audit](docs/final_audit.md)
- [Deployment checklist](docs/deployment_checklist.md)
- [Architecture and definitions](docs/architecture.md)
- [Classification rule](docs/classification.md)
- [Access and terms review](docs/access_review.md)
- [Collection report](docs/collection_report.md)
- [Phase 1 source discovery](docs/source_discovery.md)
- [Version 2 notes](docs/version2.md)

## Name

The project was developed under the working name FinanceRadar and renamed CareerAlpha on 2026-12-02. Earlier commits and the discovery records under `docs/` keep the old name. The local folder may still be `finance-radar`; the repository name is `career-alpha`.

## Disclaimer

An academic project, not affiliated with or endorsed by any employer listed. Job posting content belongs to the employers who published it. Feeds may change without notice.
