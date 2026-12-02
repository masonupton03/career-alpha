# The `in_role` rule (version 1)

Source of truth: [`financeradar/classify.py`](../financeradar/classify.py). Examples: [`tests/test_classify.py`](../tests/test_classify.py).

1. Take the posting **title** only. Lower-case it, turn `&` into `and`, and turn punctuation into spaces.
2. It is in role if it matches **at least one include group** and **no exclude group**.
3. Patterns match whole words, so `refinance` does not match `finance`.

## Include groups

| Group | Examples of matched phrases |
|---|---|
| Financial analysis | financial analyst, finance manager, analyst finance, strategic finance, finance and strategy |
| FP&A | FP&A, financial planning |
| Credit | credit analyst, credit risk, credit policy, private credit, underwriter, underwriting |
| Investment analysis | investment analyst, equity research, research analyst, research associate, fundamental researcher, sector analyst, private equity analyst, private capital |
| Investment banking and M&A | investment banking, mergers and acquisitions, M&A, corporate development |
| Portfolio and asset management | portfolio manager, portfolio analyst, asset management |
| Private banking and wealth | private banker, private wealth, PWM, wealth management, financial planner |
| Commercial and corporate banking | commercial banker, corporate banking |
| Treasury | treasury, treasurer |
| Corporate, fund and structured finance | corporate finance, fund finance, project finance, structured finance, structured credit |
| Valuation | valuation |
| Capital markets | capital markets |
| Financial risk | financial, market, liquidity, counterparty, investment, treasury, model or quantitative risk |

## Exclude groups

Engineering and architecture; recruiting; legal, compliance and audit; administrative; teller, personal banker and branch roles; sales roles; product, project and program management, marketing and design; human resources; customer support, systems analyst, IT asset and user research.

## Judgment calls to confirm

| Left out | Reason |
|---|---|
| Quantitative researchers and traders | Research and trading careers distinct from finance analysis |
| Accounting, AR, AP, financial reporting | Accounting track |
| Generic "risk", risk operations, fraud, AML, KYC | Mostly operations or compliance |
| Business, data and strategy analysts without a finance term | Too broad |
| Investor relations, business development | Not in the target list |

Known imperfections: a title-only rule admits a few borderline roles (for example "M&A/Integration Accounting Lead" or "Strategic Partnerships - Credit | Capital Markets") and misses finance roles with generic titles ("Senior Analyst"). "Research analyst" would also match non-financial research on a non-finance employer's board.

Any future personalised score must be a separate field. `in_role` stays rule-based and reproducible.
