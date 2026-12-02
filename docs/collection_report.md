# Collection report, 2026-12-02

**This was a local run, not a GitHub Actions run. No remote run has taken place.** The current watch list, collected once from a local machine; run started 2026-12-02T21:01:03Z (UTC). It replaced an earlier collection of the same date, as any same-day rerun does. This is **one day** of data: nothing is new or removed, and every posting has `first_run=true`.

## Totals

| Measure | Value |
|---|---|
| Sources succeeded | 16 of 16 |
| HTTP requests | 27 (collection only) |
| Runtime | 35.9 s |
| Response JSON | 9.9 MB |
| Compressed snapshots | 0.83 MB |
| Postings | 2,276 |
| In role (rule version 2) | 110 (4.8%) |

## By employer

| Employer | ATS | Postings | In role | Requests | Compressed | Links confirmed |
|---|---|---|---|---|---|---|
| Stripe | greenhouse | 762 | 11 | 2 | 92 KB | 2 of 2 |
| Coinbase | greenhouse | 258 | 11 | 2 | 36 KB | 2 of 2 |
| Jane Street | greenhouse | 220 | 13 | 2 | 29 KB | 2 of 2 |
| Affirm | greenhouse | 217 | 6 | 2 | 20 KB | 2 of 2 |
| Block | greenhouse | 180 | 5 | 2 | 47 KB | 2 of 2 |
| Ramp | ashby | 177 | 1 | 1 | 286 KB | 2 of 2 |
| Plaid | ashby | 141 | 6 | 1 | 194 KB | 2 of 2 |
| Upstart | greenhouse | 73 | 4 | 2 | 9 KB | 2 of 2 |
| SoFi | greenhouse | 58 | 3 | 2 | 16 KB | 0 of 2 |
| William Blair | greenhouse | 56 | 37 | 2 | 9 KB | 0 of 2 |
| Virtu Financial | greenhouse | 42 | 6 | 2 | 4 KB | 2 of 2 |
| Cross River | greenhouse | 35 | 6 | 2 | 4 KB | 0 of 2 |
| Column | ashby | 23 | 0 | 1 | 34 KB | 2 of 2 |
| Wealthfront | lever | 18 | 0 | 1 | 36 KB | 2 of 2 |
| Gemini | greenhouse | 11 | 0 | 2 | 4 KB | 0 of 2 |
| Modern Treasury | ashby | 5 | 1 | 1 | 9 KB | 2 of 2 |

## Storage

| Period | Compressed raw snapshots |
|---|---|
| One run | 0.83 MB |
| 30 days | about 25 MB |
| 365 days | about 302 MB |

These multiply one measured day. Collecting Greenhouse boards without descriptions is the main reason a run is much smaller than the full-description collection measured earlier. Most of what remains is the five Ashby and Lever boards, which cannot omit descriptions. Nothing is deleted or truncated to save space. The website deploys only its own files, `history.csv` and `status.json`.

## Application links

Two links per source: 24 confirmed (HTTP 200 with the job title in the page), 6 reachable but unconfirmed, 2 not requested.

- Cross River, SoFi and William Blair: the page loaded without the title in its HTML; check in a browser.
- Gemini: the published link is under a path that `robots.txt` closes to automated agents; check in a browser.
- All other postings' links are unchecked.

Details are in [`link_check.json`](link_check.json); the run report is [`first_run_report.json`](first_run_report.json).

## History verification

- `python -m financeradar verify` reports that `history.csv` and `status.json` match the raw files.
- Repeated rebuilds, and a rebuild from a copy holding only `data/raw`, were byte-identical.
