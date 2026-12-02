import pytest

from financeradar.classify import in_role

IN_ROLE = [
    "Financial Analyst", "FINANCIAL ANALYST II", "Senior Analyst, Finance", "Finance Manager",
    "Strategic Finance Associate", "Strategy & Finance Lead", "FP&A Manager", "Manager, FP & A",
    "Financial Planning and Analysis Analyst", "Credit Analyst", "Commercial Credit Underwriter",
    "Underwriting Specialist", "Credit Risk Manager", "Data Scientist, Credit Risk",
    "Investment Analyst", "Equity Research Associate", "Research Analyst - Healthcare",
    "Equity Research Analyst, Software", "Investment Banking Summer Analyst",
    "M&A Associate", "Corporate Development Manager", "Portfolio Manager", "Asset Management Associate",
    "Asset & Wealth Management Analyst", "Private Banker", "Wealth Management Advisor",
    "Commercial Banker", "Corporate Banking Analyst", "Treasury Analyst", "Assistant Treasurer",
    "Corporate Finance Intern", "Fund Finance Associate", "Valuation Specialist",
    "Structured Finance Vice President", "Capital Markets Analyst", "Market Risk Officer",
    "Liquidity Risk Manager", "Assistant Vice President, Credit Risk", "Finance Manager, Sales",
    "Research Associate - Global Financials", "Fundamental Researcher", "Sector Analyst",
    "Associate, GTM Finance", "Analyst, PWM Private Capital", "Analyst, Private Credit Strategies",
    "Staff Credit Policy Analyst", "Senior Model Risk Analyst",
    "Quantitative Researcher", "Quantitative Analyst, Strategies Group", "Options Quantitative Strategist",
    "Quantitative Analytics Manager, Model Governance", "Investor Relations Associate",
    "Commercial Credit Operations Manager", "Commercial Lending Officer", "Senior Manager, Asset Quality",
    "Relationship Manager, Middle Market", "Commercial Relationship Manager", "ALM Analyst",
    "Asset & Liability Management Associate", "Liquidity Management Analyst",
    "Financial Resource Management Specialist", "Financing Specialist", "Prime Financing Trading Analyst",
    "Whole Loan Trading Manager", "Chief Risk Officer, APAC", "Clearing Risk Analyst",
    "FX Trading & Risk Management",
]

NOT_IN_ROLE = [
    "", "Software Engineer", "Software Engineer, Treasury", "Backend Developer, Capital Markets",
    "Machine Learning Engineer, Credit Risk", "Engineering Manager, Underwriting",
    "Product Manager, Treasury", "Product Marketing Lead, Wealth Management",
    "Administrative Assistant, Investment Banking", "Executive Assistant - Private Bank",
    "Teller", "Personal Banker", "Relationship Banker - Branch", "Account Executive, Capital Markets",
    "Treasury Sales Representative", "Treasury Management Sales Officer", "Investment Banking Recruiter",
    "Capital Markets Counsel", "Compliance Officer, Wealth Management", "Credit Risk Auditor",
    "IT Asset Management Analyst", "Project Portfolio Manager", "UX Research Analyst",
    "Systems Analyst, Finance", "Customer Support Specialist, Credit", "Accountant",
    "Business Analyst", "Data Analyst", "Financial Crimes Investigator", "Financial Services Sales Associate",
    "Credit Card Operations Specialist", "Quantitative Trader", "Refinance Loan Officer",
    "Portfolio Management Engineering Associate", "Product Design Manager, Treasury",
    "People Strategy, M&A Lead", "Sales Strategy and Operations, Mergers and Acquisitions",
    "Deep Learning Researcher", "Fund Reporting Analyst", "M&A Integration Accounting Lead",
    "Treasury Accountant", "Strategic Partnerships - Credit | Capital Markets",
    "Strategic Partnerships Lead, Credit", "Partner Development Representative | Private Equity",
    "Relationship Manager, Cards", "Retail Loan Originator", "Loan Closer", "Options Trader",
    "Campus Recruiter, Quantitative Research", "Quantitative UX Researcher",
    "Quantitative Research Engineer", "Account Executive - Banking and Wealth",
]


@pytest.mark.parametrize("title", IN_ROLE)
def test_in_role(title):
    assert in_role(title)


@pytest.mark.parametrize("title", NOT_IN_ROLE)
def test_not_in_role(title):
    assert not in_role(title)


def test_missing_title():
    assert not in_role(None)
