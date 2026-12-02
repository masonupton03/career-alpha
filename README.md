# FinanceRadar

A university Financial Data Analytics project: daily finance job market intelligence, focused on finance analyst and closely related roles (financial analysis, credit and credit risk, investment analysis, treasury, FP&A, asset management, commercial and investment banking).

## Status

**Phase 2: the pipeline is built and has run once locally.** The website and PWA do not exist yet. Nothing has been published, and the GitHub Actions workflows have not run.

## Sources

19 employers are enabled, all through publicly documented posting APIs.

| ATS | Employers |
|---|---|
| Greenhouse | Stripe, Robinhood, Coinbase, Block, Point72, William Blair, AQR, SoFi, Affirm, Jane Street, General Atlantic, Upstart, Chime, Virtu Financial, DRW, IMC Trading |
| Ashby | Plaid, Ramp |
| Lever | Wealthfront |

12 more are configured but disabled until access questions are settled; see the [access review](docs/access_review.md). Adapters for Oracle Recruiting, Eightfold, Workday, Bank of America and Amazon are written and tested on synthetic data.

No HTML scraping is used by the pipeline, and every posting a source returns is kept, whether or not it is a finance role. (`scripts/check_links.py` opens a few job pages only to test that links work.)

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

## Outputs

| Path | Contents |
|---|---|
| `data/raw/YYYY-MM-DD/<source>.json.gz` | Compressed original responses and request metadata |
| `data/history.csv` | One row per posting, rebuilt from raw files |
| `data/status.json` | Result of the latest run |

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
- [First collection report](docs/collection_report.md)
- [Phase 1 source discovery](docs/source_discovery.md)
- [Version 2 notes](docs/version2.md)

## Disclaimer

An academic project, not affiliated with or endorsed by any employer listed. Job posting content belongs to the employers who published it. Feeds may change without notice.
