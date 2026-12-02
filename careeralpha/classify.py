"""The `in_role` rule: finance analyst and closely related careers.

A title is in role when it matches at least one INCLUDE pattern and no EXCLUDE
pattern. Matching is case-insensitive, on whole words, against the title only.
Personalised scoring belongs elsewhere and must not change this field.
See docs/classification.md.
"""

import re

RULE_VERSION = "2"

INCLUDE = {
    "financial analysis": (
        r"financial (analyst|analysis|analytics|modell?ing)",
        r"finance (analyst|analytics|associate|manager|intern|internship|lead|director|partner|"
        r"business partner|rotation|rotational|development program|leadership)",
        r"(analyst|associate|intern|manager|director|head|vp|vice president)( of)? (strategic |business )?finance",
        r"(strategic|business) finance",
        r"finance (and )?strategy",
        r"strategy (and )?finance",
        r"(gtm|revenue) finance",
    ),
    "FP&A": (r"fp ?and ?a", r"fpa", r"financial planning"),
    "credit": (
        r"credit (analyst|analysis|analytics|underwrit\w*|risk|research|officer|portfolio|strategy)",
        r"underwrit(er|ers|ing)",
        r"(analyst|associate) credit",
        r"credit policy",
        r"private credit",
        r"commercial (credit|lend(ing|er)|loan (officer|underwriter|analyst))",
        r"asset quality",
    ),
    "investment analysis": (
        r"investments? (analyst|analysis|analytics|research|associate|strategist|strategy|intern)",
        r"(equity|credit|fixed income|macro) (research|analyst)",
        r"research (analyst|associate)",
        r"fundamental research(er)?",
        r"(sector|commodities) analyst",
        r"private equity (analyst|associate)",
        r"private capital",
    ),
    "quantitative research and analytics": (r"quant(itative)? (analyst|analytics|research|researcher|strategist)",),
    "investor relations": (r"investor relations",),
    "investment banking and M&A": (
        r"investment bank(er|ing)", r"mergers (and )?acquisitions", r"m ?and ?a", r"corporate development",
    ),
    "portfolio and asset management": (
        r"portfolio (manager|management|analyst|analytics|associate|strategist|construction)",
        r"asset (and wealth )?management",
    ),
    "private banking and wealth": (
        r"private bank(er|ing)",
        r"wealth (management|manager|advisor|adviser|planner|planning|strategist|analyst)",
        r"financial planner",
        r"private wealth",
        r"pwm",
    ),
    "commercial and corporate banking": (
        r"(commercial|corporate) bank(er|ing)",
        r"(commercial|corporate) relationship manager",
        r"relationship manager (commercial|corporate|middle market)",
    ),
    "treasury and liquidity": (
        r"treasur(y|er)",
        r"liquidity (management|manager|analyst)",
        r"asset (and )?liability management",
        r"alm (analyst|manager|associate)",
        r"financial resources? management",
        r"(prime )?financing (analyst|associate|specialist)",
        r"prime financing",
    ),
    "corporate, fund and structured finance": (
        r"(corporate|fund|structured|project) finance",
        r"structured (credit|products)",
        r"fund financing",
        r"whole loan trading",
    ),
    "valuation": (r"valuations?",),
    "capital markets": (r"capital markets",),
    "financial risk": (
        r"(financial|market|liquidity|counterparty|investment|treasury|clearing) risk",
        r"model risk", r"quantitative risk", r"chief risk officer",
        r"(fx|foreign exchange) (trading and )?risk",
    ),
}

EXCLUDE = {
    "engineering": (r"engineers?", r"developers?", r"(management )?engineering (manager|lead|director|intern|analyst|associate|vice president)",
                    r"management engineering", r"architect"),
    "accounting": (r"account(ing|ant|ants)",),
    "partnerships and business development": (r"strategic partnerships?", r"partner development"),
    "recruiting": (r"recruit(er|ers|ing|ment)", r"talent acquisition"),
    "legal, compliance and audit": (r"counsel", r"attorney", r"paralegal", r"lawyer", r"compliance", r"audit(or)?"),
    "administrative": (r"(administrative|executive) (assistant|business partner)", r"receptionist"),
    "retail banking": (r"teller", r"personal banker", r"relationship banker", r"branch"),
    "sales": (
        r"account (executive|manager)", r"sales (representative|development|manager|associate|lead|executive)",
        r"business development representative", r"sales strategy",
        r"(wealth management|capital markets|treasury|treasury management|investment|asset management) sales",
    ),
    "product, marketing and design": (
        r"(product|program|project) (manager|management|marketing|lead|owner|director)",
        r"marketing (manager|lead|specialist|associate|director)", r"designer", r"product design",
    ),
    "human resources": (r"people strategy", r"human resources"),
    "support and technology": (
        r"customer (support|service|success|experience)", r"systems? analyst",
        r"(it|software|hardware|technology|digital) asset", r"(product|project|program) portfolio",
        r"(user|ux|market) research(er)?( analyst)?",
    ),
}


def _compile(groups):
    return {name: re.compile(r"\b(?:" + "|".join(patterns) + r")\b") for name, patterns in groups.items()}


_INCLUDE = _compile(INCLUDE)
_EXCLUDE = _compile(EXCLUDE)


def normalize_title(title):
    text = (title or "").casefold().replace("&", " and ")
    text = re.sub(r"[^a-z0-9]+", " ", text)
    return " ".join(text.split())


def explain(title):
    """(matched include groups, matched exclude groups)."""
    text = normalize_title(title)
    return ([name for name, rx in _INCLUDE.items() if rx.search(text)],
            [name for name, rx in _EXCLUDE.items() if rx.search(text)])


def in_role(title):
    included, excluded = explain(title)
    return bool(included) and not excluded
