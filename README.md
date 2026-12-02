# FinanceRadar

A university Financial Data Analytics project: a daily, automated intelligence site for the finance job market, focused on finance analyst and closely related roles (financial analysis, credit analysis and credit risk, investment analysis, treasury, FP&A, asset management, commercial and investment banking).

## Status

**Phase 1: project setup and source discovery.** The pipeline, website, tests, workflows and historical data do not exist yet.

- [Source discovery report](docs/source_discovery.md)
- [Machine-readable verification results](docs/discovery/verification_results.json)

## Data source rules

- At least 15 distinct employers, all through JSON endpoints that need no authentication.
- No HTML scraping.
- Every posting returned by a configured source is kept, whether or not it is a finance role. Classification happens downstream and never filters collection.
- Rate limits, security checks and access restrictions are respected, never worked around. A source that returns HTTP 429 is skipped and reported.

## Search terms

A board with more than 5,000 postings must be queried with a search term. Within such a source, "every posting" means every posting the search returns.

| Source | Unfiltered size | Search term | Request parameter |
|---|---|---|---|
| JPMorgan Chase | More than 5,000 (about 6,500) | `finance` | Oracle finder `keyword=finance` |
| Amazon | At least 10,000 (the reported count is capped there) | `finance` | `base_query=finance` |

The matching is done by the employer's search engine, so these two sources include some non-finance roles and may miss some finance roles.

## Planned stack

Python, GitHub Actions, GitHub Pages, HTML, CSS, JavaScript, pytest, and a progressive web app.

Planned outputs: `data/raw/YYYY-MM-DD/source.json.gz`, `data/history.csv`, `data/status.json`, daily GitHub Issues listing new and removed postings, and `index.html`, `browse.html`, `market.html`.

## Local setup

Requires Python 3.12.

```bash
python3.12 -m venv .venv
source .venv/bin/activate
pip install -r requirements-dev.txt
```

## Re-checking the sources

```bash
python scripts/verify_sources.py          # samples each source
python scripts/verify_sources.py --full   # also walks selected boards end to end
```

This makes live requests and rewrites `docs/discovery/verification_results.json`. Workday requests are spaced 8 seconds apart.

## Disclaimer

This is an academic project and is not affiliated with or endorsed by any employer listed. The endpoints belong to their respective owners, several are undocumented, and any of them may change without notice.
