# Submission audit

2026-12-02, updated after the rename. Nothing had been published when this was written.

## Scope

The full assignment document is not in this repository. This audit covers the requirement list given at the start of the project, the definitions given later, the exact Market page excerpt, and two quoted sentences about successful runs. **Any requirement that appears only elsewhere in the assignment has not been checked.**

The assignment PDF was requested on 2026-12-02; the message arrived with an unfilled path placeholder, so the comparison is still outstanding.

After this audit the project was renamed CareerAlpha; the statuses below were re-checked by the full test suite after the rename.

## Status words

| Word | Meaning |
|---|---|
| **Verified** | Checked by running it, on a local machine |
| **Unverified on GitHub** | Written and checked locally; has never run where the assignment requires it |
| **Partial** | Meets part of the wording |
| **Not met** | Not done |

## Collection record

| Measure | Count | Dates |
|---|---|---|
| Local collection dates (raw files in `data/raw/`) | 1 | 2026-12-02 |
| Verified successful GitHub Actions run dates | **0** | none |

## Requirements

| # | Requirement | Status | Evidence or gap |
|---|---|---|---|
| 1 | At least 15 employers with unauthenticated JSON job boards | Verified | 16 enabled, all collected on 2026-12-02. Only one to spare |
| 2 | No HTML scraping | Verified | The pipeline requests JSON APIs only |
| 3 | Search term for boards over 5,000, documented in README | Verified | No enabled source exceeds it; two disabled sources are documented |
| 4 | Keep every posting | Verified | Open postings in `history.csv` equal the identifiers in each latest raw snapshot, read independently of the pipeline |
| 5 | Pipeline runs automatically every day | **Unverified on GitHub** | `daily.yml`, 11:17 UTC |
| 6 | Raw responses at `data/raw/YYYY-MM-DD/source.json.gz` | Verified | 16 files |
| 7 | History rebuilt from raw files alone, deterministically | Verified | Clean clone rebuild is byte-identical |
| 8 | `data/history.csv` columns and order | Verified | Tests |
| 9 | `data/status.json` keys and counts | Verified | `verify` rejects extra keys or wrong counts |
| 10 | `first_run`, removal, reappearance, failed source, same-day rerun | Verified on synthetic data | One real date cannot exercise them |
| 11 | UTC dates | Verified | Pipeline tests; website shows the same dates in two distant time zones |
| 12 | Daily issue listing new and removed postings with links | **Unverified on GitHub** | Tests use a stand-in API; `issue --dry-run` renders |
| 13 | Issue when nothing changed; close previous; update on rerun | **Unverified on GitHub** | Same |
| 14 | `index.html`, `browse.html`, `market.html` | Verified | Browser tests |
| 15 | Market: six sections, each with a finding heading, explanation and chart | **Partial on live data** | Sections 3 and 6 have charts. Sections 1, 2, 4 and 5 state that they cannot be calculated yet and show no chart. All six have charts in the synthetic demonstration and in tests |
| 16 | Market: every number computed in the browser from the history file | Verified, with a note | All six measures come from `history.csv`. Only for a date that left no trace there does the page use `days_with_success` to tell a quiet run from a missed one |
| 17 | The six definitions | Verified | Independent standard-library calculations; see below |
| 18 | Installable PWA with offline access to last loaded data | Verified in Chromium on localhost | Not checked on the live HTTPS site, Safari, Firefox or a physical device |
| 19 | pytest on every push | **Unverified on GitHub** | `tests.yml`; its commands pass from a clean clone on macOS, not on Ubuntu |
| 20 | Generated data commits are tested | **Unverified on GitHub** | Dispatched by `daily.yml` |
| 21 | Daily workflow commits data | **Unverified on GitHub** | |
| 22 | Meaningful incremental commit history | Verified locally | Not squashed; noreply identity throughout |
| 23 | Public GitHub repository | **Not met** | Awaiting permission decision and approval |
| 24 | Working GitHub Pages site | **Not met** | Same |
| 25 | Successful runs on at least seven different days | **Not met** | 0 verified GitHub runs, 1 local date. By 2026-12-03 at most two dates are possible |
| 26 | README documentation | Verified for the items known | Badge configured but cannot render before publication |

## Market definitions checked

| Point | Check |
|---|---|
| First-run postings left out of sections 1, 4 and 5 | Adding first-run removals changes none of them, and does change section 2 |
| Section 5 denominator | Includes eligible postings still open. Boundaries tested: first seen exactly 7 days before the last run is eligible, 6 is not; removed after 7 days counts, after 8 does not |
| Section 5 with nothing eligible | "Insufficient historical data", never 0% |
| True zero | Shown as 0 / 0.0% |
| Missed day | Drawn as "No run", not zero |
| Failed source | Its postings are not removed |
| Median | Even-sized sets are averaged |
| End to end | Synthetic raw responses on five dates, through the real pipeline, read back from the page, against hand-worked values |

Consequences of the definitions, not defects: a removal after a failed or missed day is dated late; a posting of a failed source stays in the section 5 denominator as open; a reappearing posting loses its earlier removal.

## Today and Browse against the committed data

Checked by browser tests that read `data/` independently: every headline figure and detail line, employer coverage, all 16 source rows, the recent finance list, every field on all 2,276 posting cards, and the result counts for every employer in both scopes. On 2026-12-02: 2,276 open, 110 finance-related (4.8%), 16 of 16 sources, new and removed not yet measurable.

## Deployment readiness

| Point | Finding |
|---|---|
| Artifact contents | 24 files, about 760 KB: website files, `history.csv`, `status.json`. No raw files, code or documents. `history.csv` has no description column |
| First publication | Pages must be set to the GitHub Actions source. A run triggered by the first push before that will fail to deploy and must be dispatched again |
| Data commits | A push made with `GITHUB_TOKEN` starts no `push` workflow. [`workflow_dispatch` is a documented exception](https://docs.github.com/en/actions/how-tos/write-workflows/choose-when-workflows-run/trigger-a-workflow), and `daily.yml` dispatches `pages.yml` and `tests.yml` with `actions: write` |
| Deploy permissions | `pages: write`, `id-token: write`, `github-pages` environment, as [GitHub requires](https://docs.github.com/en/pages/getting-started-with-github-pages/using-custom-workflows-with-github-pages) |
| Scheduled runs | Run on the default branch. The writing jobs now check `github.ref == 'refs/heads/main'` |
| Not verifiable before publication | Any actual run or deployment; Ubuntu behaviour; whether every source answers requests from GitHub's servers |

## Open blockers

1. **Permission to republish is not established** for any employer ([access review](access_review.md)).
2. **A public repository exposes raw files**, with full descriptions for Plaid, Ramp, Column, Modern Treasury and Wealthfront. Neither platform documents a way to omit them.
3. **Terms are unread for seven enabled employers:** Coinbase, SoFi, Block, Wealthfront, Affirm, Ramp, Upstart.
4. **Explicit publication approval** has not been given.
5. **Seven run days** cannot be reached by the due date; reliance is on the instructor's reported verbal leniency.
6. **The full assignment text** has not been compared line by line.
