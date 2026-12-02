import pytest

from financeradar.adapters import ADAPTERS, SchemaError
from financeradar.adapters.base import iso_date, relative_date
from financeradar.config import ConfigError, load_config

from helpers import BASE, fixture, greenhouse

CONFIG = load_config()
CAPTURED = "2026-01-10T12:00:00Z"


def normalized(source, data=None):
    adapter = ADAPTERS[source.ats]
    page = adapter.parse(data if data is not None else fixture(source.ats))
    return [adapter.normalize(i, source.params, source.url_template, CAPTURED) for i in page.items]


@pytest.mark.parametrize("source", CONFIG.sources, ids=lambda s: s.id)
def test_every_configured_employer_normalizes_and_builds_urls(source):
    first, second = normalized(source)
    assert first.source_id and second.source_id and first.source_id != second.source_id
    assert first.title
    assert first.url.startswith("https://")
    assert "{" not in first.url
    request_url, body = ADAPTERS[source.ats].request(source, 0)
    assert request_url.startswith("https://") and "{" not in request_url
    assert (body is not None) == (source.method == "POST")


def test_every_adapter_has_a_configured_source():
    assert {s.ats for s in CONFIG.sources} == set(ADAPTERS)


@pytest.mark.parametrize("source_id, expected", [
    ("stripe", ("101", "Financial Analyst", "Tulsa, OK", "Finance; FP&A", "2026-01-06",
                "https://example.com/jobs/101")),
    ("plaid", ("a-1", "Credit Risk Analyst", "New York; Remote", "Risk", "2026-01-05",
               "https://example.com/a-1")),
    ("wealthfront", ("l-1", "Treasury Analyst", "Austin, TX", "Finance", "2026-01-06",
                     "https://example.com/l-1")),
    ("goldman", ("9001", "Credit Analyst", "Dallas, TX; Plano, TX", "Credit", "2026-01-05",
                 "https://hdpc.fa.us2.oraclecloud.com/hcmUI/CandidateExperience/en/sites/LateralHiring/job/9001")),
    ("citi", ("555", "Investment Banking Analyst", "Chicago, IL", "Banking", "2026-01-06",
              "https://citi.eightfold.ai/careers/job/555")),
    ("statestreet", ("R100-1", "Portfolio Analyst", "Dallas, TX", "", "2026-01-07",
                     "https://statestreet.wd1.myworkdayjobs.com/Global/job/Dallas-TX/Portfolio-Analyst_R100-1")),
    ("bofa", ("260001", "Treasury Analyst", "Charlotte, NC", "Finance", "2026-01-05",
              "https://careers.bankofamerica.com/en-us/job-detail/260001/x")),
    ("amazon", ("700", "Finance Manager", "Seattle, WA, USA", "Finance & Accounting", "2026-01-05",
                "https://www.amazon.jobs/en/jobs/700/finance-manager")),
])
def test_field_normalization(source_id, expected):
    p = normalized(CONFIG.get(source_id))[0]
    assert (p.source_id, p.title, p.location, p.department, p.posted_date, p.url) == expected


@pytest.mark.parametrize("source_id", ["stripe", "plaid", "wealthfront", "goldman", "citi",
                                       "statestreet", "bofa", "amazon"])
def test_missing_fields_stay_empty(source_id):
    p = normalized(CONFIG.get(source_id))[1]
    assert p.department == "" and p.posted_date == "" and p.location == ""


@pytest.mark.parametrize("source_id", ["stripe", "plaid", "wealthfront", "citi", "bofa", "amazon"])
def test_missing_url_parts_give_no_url(source_id):
    assert normalized(CONFIG.get(source_id))[1].url == ""


def test_non_http_urls_are_dropped():
    data = {"jobs": [{"id": 1, "title": "x", "absolute_url": "javascript:alert(1)"}]}
    assert normalized(greenhouse(), data)[0].url == ""


def test_search_term_reaches_the_request():
    assert "keyword=finance" in ADAPTERS["oracle"].request(CONFIG.get("jpmorgan"), 200)[0]
    assert "base_query=finance" in ADAPTERS["amazon"].request(CONFIG.get("amazon"), 0)[0]
    assert "offset=200" in ADAPTERS["oracle"].request(CONFIG.get("jpmorgan"), 200)[0]


def test_bofa_rows_parameter_is_an_end_index():
    url, _ = ADAPTERS["bofa"].request(CONFIG.get("bofa"), 5000)
    assert "start=5000&rows=10000" in url


@pytest.mark.parametrize("ats", sorted(ADAPTERS))
@pytest.mark.parametrize("bad", [{}, {"unexpected": True}, "text", None])
def test_malformed_responses_are_rejected(ats, bad):
    with pytest.raises(SchemaError):
        ADAPTERS[ats].parse(bad)


def test_posting_without_identifier_is_rejected():
    with pytest.raises(SchemaError):
        normalized(greenhouse(), {"jobs": [{"title": "No id"}]})


@pytest.mark.parametrize("phrase, expected", [
    ("Posted Today", "2026-03-01"), ("Posted Yesterday", "2026-02-28"),
    ("Posted 2 Days Ago", "2026-02-27"), ("Posted 30+ Days Ago", ""), ("", ""), ("Recently", ""),
])
def test_relative_dates_use_capture_time(phrase, expected):
    assert relative_date(phrase, "2026-03-01T00:10:00Z") == expected


@pytest.mark.parametrize("value, expected", [
    ("2026-01-05T23:30:00-05:00", "2026-01-06"), ("2026-01-06T01:00:00+05:00", "2026-01-05"),
    ("2026-01-05", "2026-01-05"), ("2026-13-45", ""), ("yesterday", ""), (None, ""),
])
def test_dates_are_converted_to_utc(value, expected):
    assert iso_date(value) == expected


def test_enabled_sources_meet_the_minimum_and_are_documented():
    enabled = CONFIG.enabled
    assert len(enabled) >= CONFIG.min_configured_sources >= 15
    assert all(s.access != "restricted" for s in enabled)
    assert len({s.employer for s in enabled}) == len(enabled)
    assert all(s.access == "documented_api" or s.approval for s in enabled)


def test_enabled_sources_use_unauthenticated_json_posting_apis():
    hosts = {"greenhouse": "https://boards-api.greenhouse.io/", "ashby": "https://api.ashbyhq.com/",
             "lever": "https://api.lever.co/"}
    for source in CONFIG.enabled:
        urls = [source.endpoint, *(source.supplements or {}).values()]
        assert all(u.startswith(hosts[source.ats]) for u in urls), source.id
        assert source.method == "GET" and "@" not in "".join(urls)


def test_greenhouse_is_collected_without_descriptions():
    for source in (s for s in CONFIG.enabled if s.ats == "greenhouse"):
        url, _ = ADAPTERS["greenhouse"].request(source, 0)
        assert url.endswith("/jobs") and "content" not in url
        assert set(source.supplements) == {"departments"}


def test_too_few_configured_sources_is_a_configuration_error(tmp_path):
    path = tmp_path / "e.toml"
    path.write_text("[pipeline]\nmin_configured_sources = 15\n")
    with pytest.raises(ConfigError, match="at least 15"):
        load_config(path)


def test_restricted_source_cannot_be_enabled_silently():
    with pytest.raises(ConfigError, match="approval"):
        greenhouse(access="restricted")


def test_adding_an_employer_needs_only_configuration(tmp_path):
    path = tmp_path / "e.toml"
    path.write_text("""
[defaults]
""" + "".join(f"{k} = {v}\n" for k, v in BASE.items()) + """
[ats.greenhouse]
method = "GET"
endpoint = "https://api.test/{token}"
pagination = "none"
url_template = "{url}"
[[sources]]
id = "newco"
employer = "NewCo"
ats = "greenhouse"
enabled = true
access = "documented_api"
params = { token = "newco" }
""")
    assert load_config(path).get("newco").endpoint == "https://api.test/{token}"
