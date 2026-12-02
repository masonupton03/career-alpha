# First real collection

One run on 2026-12-02 (UTC), started 2026-12-02T18:18:26Z, from a local machine. This is a single day of data: nothing is new or removed yet, and every posting has `first_run=true`.

## Totals

| Measure | Value |
|---|---|
| Sources succeeded | 19 of 19 |
| HTTP requests | 19 (collection only; the link check made more) |
| Runtime | 30.1 s |
| Response JSON | 31.9 MB |
| Compressed snapshots | 3.62 MB |
| Postings | 3,018 |
| In role | 135 (4.5%) |

## By employer

| Employer | ATS | Postings | In role | Compressed | Links confirmed |
|---|---|---|---|---|---|
| Stripe | greenhouse | 763 | 10 | 896 KB | 2 of 2 |
| Coinbase | greenhouse | 259 | 9 | 258 KB | 2 of 2 |
| Jane Street | greenhouse | 220 | 1 | 134 KB | 2 of 2 |
| Affirm | greenhouse | 216 | 5 | 231 KB | 2 of 2 |
| Point72 | greenhouse | 203 | 24 | 218 KB | 2 of 2 |
| Ramp | ashby | 181 | 1 | 291 KB | 2 of 2 |
| Block | greenhouse | 180 | 4 | 283 KB | 2 of 2 |
| Robinhood | greenhouse | 179 | 10 | 247 KB | 2 of 2 |
| DRW | greenhouse | 147 | 3 | 163 KB | 2 of 2 |
| IMC Trading | greenhouse | 146 | 8 | 151 KB | 2 of 2 |
| Plaid | ashby | 142 | 7 | 194 KB | 2 of 2 |
| Chime | greenhouse | 78 | 4 | 115 KB | 2 of 2 |
| Upstart | greenhouse | 73 | 2 | 113 KB | 2 of 2 |
| SoFi | greenhouse | 59 | 3 | 112 KB | 0 of 2 |
| William Blair | greenhouse | 56 | 37 | 67 KB | 0 of 2 |
| AQR | greenhouse | 44 | 5 | 47 KB | 2 of 2 |
| Virtu Financial | greenhouse | 42 | 0 | 38 KB | 2 of 2 |
| Wealthfront | lever | 18 | 0 | 36 KB | 2 of 2 |
| General Atlantic | greenhouse | 12 | 2 | 19 KB | 2 of 2 |

## Storage

| Period | Compressed raw snapshots |
|---|---|
| One run | 3.62 MB |
| 30 days | about 108 MB |
| 365 days | about 1.32 GB |

These multiply one measured day by the number of days; real growth depends on how board sizes change. Git stores each new `.gz` file in full. `history.csv` was 726 KB; it is text, so Git can delta-compress its daily versions.

The estimate covers only the enabled sources. Enabling the disabled ones would add much more; their snapshot sizes have not been measured.

Nothing is deleted or truncated to save space. GitHub Pages limits a published site to 1 GB, so the website phase must deploy only the pages and derived data, not `data/raw`.

## Application links

Two links per source were requested on the same day (38 in total): **34 confirmed** (HTTP 200 and the job title in the page) and **4 reachable but unconfirmed**. Details are in [`link_check.json`](link_check.json).

- SoFi: links redirect to `www.sofi.com/careers/job/?gh_jid=…`, which returned 200 without the title in its HTML.
- William Blair: returned 200 without the title in its HTML.
- Both need a manual check in a browser.
- All other postings' links are unchecked. URLs for the disabled Oracle, Eightfold, Workday, Bank of America and Amazon sources are tested only against synthetic fixtures and have never been opened.

## History verification

- `python -m financeradar verify` reports that `history.csv` and `status.json` match the raw files.
- Two consecutive rebuilds produced the same SHA-256.
- A rebuild in an empty directory holding only a copy of `data/raw` was byte-identical to `data/history.csv`.

Machine-readable run report: [`first_run_report.json`](first_run_report.json).
