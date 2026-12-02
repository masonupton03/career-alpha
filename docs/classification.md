# The `in_role` rule (version 2)

Source of truth: [`financeradar/classify.py`](../financeradar/classify.py). Examples: [`tests/test_classify.py`](../tests/test_classify.py).

1. Take the posting **title** only. Lower-case it, turn `&` into `and`, and turn punctuation into spaces.
2. It is in role if it matches **at least one include group** and **no exclude group**.
3. Patterns match whole words, so `refinance` does not match `finance`.

## Include groups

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

## Exclude groups

Engineering and architecture; accounting; strategic partnerships and partner development; recruiting; legal, compliance and audit; administrative; teller, personal banker and branch roles; sales roles; product, project and program management, marketing and design; human resources; customer support, systems analyst, IT asset and user research.

## Changes in version 2

Reviewed against the titles in the 2026-12-02 collection from the current watch list. 27 postings were added and 2 removed.

| Change | Example |
|---|---|
| Added quantitative research and analytics | "Quantitative Researcher", "Quantitative Analyst, Quantitative Strategies Group" |
| Added treasury-like funding roles | "Financial Resource Management Specialist", "Prime Financing Trading Analyst" |
| Added financial risk variants | "Chief Risk Officer, APAC", "Clearing Risk Analyst", "FX Trading & Risk Management" |
| Added bank credit terms | "Commercial Credit Operations Manager", "Senior Manager, Asset Quality & Model Oversight" |
| Added investor relations, ALM, commercial lending and relationship management | no current examples; covered by tests |
| Removed accounting titles | "M&A/Integration Accounting Lead" |
| Removed partnership titles | "Strategic Partnerships - Credit \| Capital Markets" |

## Judgment calls to confirm

| Choice | Reason |
|---|---|
| Quantitative researchers are **in** | Investment research by another name. This adds many trading-firm roles; remove the group if you disagree |
| Traders are **out** | Trading is not one of the target areas |
| Accounting, AR, AP, financial reporting are **out** | Accounting track |
| Generic "risk", enterprise risk, risk operations, fraud, AML, KYC are **out** | Mostly operations or compliance |
| Business, data and strategy analysts without a finance term are **out** | Too broad |
| Generic "relationship manager" is **out** | On these boards it is usually a partner or product role |
| Investor relations is **in** by title | A title-only rule cannot read responsibilities |

Known imperfections: a title-only rule admits some borderline roles (for example "Credit Risk Operations Associate") and misses finance roles with generic titles ("Senior Analyst"). "Research analyst" or "investor relations" would also match unusual non-finance uses.

Personal scoring (seniority, pay, location, qualifications) belongs in a separate field. `in_role` stays rule-based and reproducible.
