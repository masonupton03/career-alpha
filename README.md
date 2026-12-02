# FinanceRadar

A university Financial Data Analytics project: daily finance job market intelligence, focused on finance analyst and closely related roles (financial analysis, credit and credit risk, investment analysis, treasury, FP&A, asset management, commercial and investment banking).

## Status

**The pipeline is built and has run locally on one date.** The website and PWA do not exist yet. Nothing has been published, and the GitHub Actions workflows have not run.

## Sources

16 employers are enabled, all through publicly documented, unauthenticated JSON posting APIs.

| ATS | Employers |
|---|---|
| Greenhouse | Stripe, Coinbase, Block, William Blair, SoFi, Affirm, Jane Street, Upstart, Virtu Financial, Cross River, Gemini |
| Ashby | Plaid, Ramp, Column, Modern Treasury |
| Lever | Wealthfront |

19 more are configured but disabled because of access or terms questions; see the [access review](docs/access_review.md). Having a public API does not by itself give permission to republish postings, and that question is still open.

No HTML scraping is used by the pipeline, and every posting a source returns is kept, whether or not it is a finance role. Greenhouse boards are requested without job descriptions; Ashby and Lever offer no way to omit them. (`scripts/check_links.py` opens a few job pages only to test that links work.)

## Search terms

A board with more than 5,000 postings must be queried with a search term. **No enabled source needs one.** Two disabled sources are configured with `finance`:

| Source | Unfiltered size (2026-12-02) | Term |
|---|---|---|
| JPMorgan Chase | about 6,500 | `finance` |
| Amazon | at least 10,000 (apparent cap) | `finance` |

## Usage

Requires Python 3.12.

```bash
python3.12 -m venv .venv
source .venv/bin/activate
pip install -r requirements-dev.txt
python -m pytest                 # offline; uses synthetic fixtures
python -m financeradar run       # live collection
python -m financeradar history   # rebuild history.csv from raw files alone
python -m financeradar verify    # check outputs against raw files
```

A run succeeds when it finishes and its results are committed, even if some sources failed; `status.json` (`ok: false`) and the daily issue show the degraded coverage. It fails if no source at all could be collected, or if collection, history reconstruction, verification or the commit fails.

## Outputs

| Path | Contents |
|---|---|
| `data/raw/YYYY-MM-DD/<source>.json.gz` | Compressed original responses and request metadata |
| `data/history.csv` | One row per posting, rebuilt from raw files |
| `data/status.json` | Result of the latest run; failed sources have `ok: false` |

`days_with_success` counts distinct dates that contain raw files. It is not a count of workflow runs.

Dates are UTC.

## Adding an employer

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

## Documentation

- [Architecture and definitions](docs/architecture.md)
- [Classification rule](docs/classification.md)
- [Access and terms review](docs/access_review.md)
- [Collection report](docs/collection_report.md)
- [Phase 1 source discovery](docs/source_discovery.md)
- [Version 2 notes](docs/version2.md)

## Disclaimer

An academic project, not affiliated with or endorsed by any employer listed. Job posting content belongs to the employers who published it. Feeds may change without notice.
