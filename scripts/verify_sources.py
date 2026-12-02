"""Phase 1 source verification for FinanceRadar.

Makes real, unauthenticated requests to each candidate job board, checks that
pagination returns distinct postings, and measures which fields are present.
This is a discovery tool, not the data pipeline: it stores summaries only.

    python scripts/verify_sources.py                # page 1, page 2, last page
    python scripts/verify_sources.py --full         # also walk selected boards end to end
    python scripts/verify_sources.py --only jpmorgan citi

A source that answers 429 (including a Cloudflare security check) is abandoned
immediately. It is never retried or worked around.
"""

import argparse
import json
import time
import urllib.robotparser
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import quote, urlencode, urlsplit

import requests

USER_AGENT = "FinanceRadar-discovery/0.1 (university project)"
TIMEOUT = 40
DELAY = {"workday": 8.0}
DEFAULT_DELAY = 1.5
OUTPUT = Path(__file__).resolve().parents[1] / "docs/discovery/verification_results.json"


def S(key, name, ats, tier, **cfg):
    return {"key": key, "name": name, "ats": ats, "tier": tier, **cfg}


SOURCES = [
    # Recommended core set
    S("jpmorgan", "JPMorgan Chase", "oracle", "core", host="jpmc.fa.oraclecloud.com", site="CX_1001", search="finance"),
    S("goldman", "Goldman Sachs", "oracle", "core", host="hdpc.fa.us2.oraclecloud.com", site="LateralHiring"),
    S("bny", "BNY", "oracle", "core", host="eofe.fa.us2.oraclecloud.com", site="CX_1001"),
    S("amex", "American Express", "oracle", "core", host="egug.fa.us2.oraclecloud.com", site="CX_1", full=True),
    S("morganstanley", "Morgan Stanley", "eightfold", "core", host="morganstanley.eightfold.ai", domain="morganstanley.com"),
    S("citi", "Citi", "eightfold", "core", host="citi.eightfold.ai", domain="citi.com"),
    S("bofa", "Bank of America", "bofa", "core", full=True),
    S("amazon", "Amazon", "amazon", "core", search="finance", full=True),
    S("capitalone", "Capital One", "workday", "core", tenant="capitalone", wd=12, site="Capital_One"),
    S("wellsfargo", "Wells Fargo", "workday", "core", tenant="wf", wd=1, site="WellsFargoJobs"),
    S("pnc", "PNC", "workday", "core", tenant="pnc", wd=5, site="External"),
    S("mastercard", "Mastercard", "workday", "core", tenant="mastercard", wd=1, site="CorporateCareers"),
    S("blackrock", "BlackRock", "workday", "core", tenant="blackrock", wd=1, site="BlackRock_Professional", full=True),
    S("statestreet", "State Street", "workday", "core", tenant="statestreet", wd=1, site="Global"),
    S("stripe", "Stripe", "greenhouse", "core", token="stripe"),
    S("robinhood", "Robinhood", "greenhouse", "core", token="robinhood"),
    S("coinbase", "Coinbase", "greenhouse", "core", token="coinbase"),
    S("block", "Block", "greenhouse", "core", token="block"),
    S("point72", "Point72", "greenhouse", "core", token="point72"),
    S("williamblair", "William Blair", "greenhouse", "core", token="williamblair"),
    S("plaid", "Plaid", "ashby", "core", token="plaid"),
    S("wise", "Wise", "smartrecruiters", "core", company="Wise", full=True),
    # Backups
    S("microsoft", "Microsoft", "eightfold", "backup", host="apply.careers.microsoft.com", domain="microsoft.com"),
    S("paypal", "PayPal", "eightfold", "backup", host="paypal.eightfold.ai", domain="paypal.com", full=True),
    S("truist", "Truist", "workday", "backup", tenant="truist", wd=1, site="Careers"),
    S("usbank", "U.S. Bank", "workday", "backup", tenant="usbank", wd=1, site="US_Bank_Careers"),
    S("sofi", "SoFi", "greenhouse", "backup", token="sofi"),
    S("affirm", "Affirm", "greenhouse", "backup", token="affirm"),
    S("janestreet", "Jane Street", "greenhouse", "backup", token="janestreet"),
    S("aqr", "AQR", "greenhouse", "backup", token="aqr"),
    S("ramp", "Ramp", "ashby", "backup", token="ramp"),
    S("wealthfront", "Wealthfront", "lever", "backup", token="wealthfront"),
]


class Blocked(Exception):
    pass


class Client:
    def __init__(self):
        self.session = requests.Session()
        self.session.headers.update({"User-Agent": USER_AGENT, "Accept": "application/json"})
        self.robots = {}

    def json(self, method, url, delay, log, **kw):
        time.sleep(delay)
        response = self.session.request(method, url, timeout=TIMEOUT, **kw)
        log.append({"method": method, "url": response.url, "status": response.status_code,
                    "bytes": len(response.content), "body": kw.get("json")})
        if response.status_code == 429:
            raise Blocked("HTTP 429 (rate limit or security check); not retried")
        response.raise_for_status()
        return response.json()

    def robots_status(self, url):
        parts = urlsplit(url)
        if parts.netloc not in self.robots:
            time.sleep(1)
            try:
                r = self.session.get(f"{parts.scheme}://{parts.netloc}/robots.txt", timeout=TIMEOUT)
                if r.ok and "user-agent" in r.text.lower():
                    parser = urllib.robotparser.RobotFileParser()
                    parser.parse(r.text.splitlines())
                    self.robots[parts.netloc] = parser
                else:
                    self.robots[parts.netloc] = f"no readable robots.txt (HTTP {r.status_code})"
            except requests.RequestException as exc:
                self.robots[parts.netloc] = f"robots.txt request failed: {type(exc).__name__}"
        rules = self.robots[parts.netloc]
        if isinstance(rules, str):
            return rules
        # Python's parser applies the first matching rule, so treat its answer as advisory.
        return "allowed" if rules.can_fetch(USER_AGENT, url) else "disallowed by parser (review)"


# Each adapter returns (page_size, fetch), where fetch(offset) -> (reported_total, [postings]).
# A page_size of None means the whole board arrives in one response.

def oracle(c, s, log):
    base = f"https://{s['host']}/hcmRestApi/resources/latest/recruitingCEJobRequisitions"
    keyword = f",keyword={quote(s['search'])}" if s.get("search") else ""

    def fetch(offset):
        url = (f"{base}?onlyData=true&expand=requisitionList.secondaryLocations"
               f"&finder=findReqs;siteNumber={s['site']},limit=200,offset={offset},"
               f"sortBy=POSTING_DATES_DESC{keyword}")
        item = c.json("GET", url, DEFAULT_DELAY, log)["items"][0]
        rows = [{"id": r.get("Id"), "title": r.get("Title"), "location": r.get("PrimaryLocation"),
                 "department": r.get("Department") or r.get("JobFamily") or r.get("JobFunction"),
                 "posted": r.get("PostedDate"),
                 "url": f"https://{s['host']}/hcmUI/CandidateExperience/en/sites/{s['site']}/job/{r.get('Id')}"}
                for r in item["requisitionList"]]
        return item["TotalJobsCount"], rows
    return 200, fetch


def eightfold(c, s, log):
    def fetch(offset):
        url = f"https://{s['host']}/api/pcsx/search?" + urlencode(
            {"domain": s["domain"], "query": "", "location": "", "start": offset})
        data = c.json("GET", url, DEFAULT_DELAY, log)["data"]
        rows = [{"id": r.get("id"), "title": r.get("name"), "location": r.get("locations"),
                 "department": r.get("department"), "posted": r.get("postedTs"),
                 "url": r.get("positionUrl") and f"https://{s['host']}{r['positionUrl']}"}
                for r in data["positions"]]
        return data["count"], rows
    return 10, fetch


def workday(c, s, log):
    host = f"https://{s['tenant']}.wd{s['wd']}.myworkdayjobs.com"
    url = f"{host}/wday/cxs/{s['tenant']}/{s['site']}/jobs"

    def fetch(offset):
        body = {"appliedFacets": {}, "limit": 20, "offset": offset, "searchText": ""}
        data = c.json("POST", url, DELAY["workday"], log, json=body)
        rows = [{"id": (r.get("bulletFields") or [None])[0], "path": r.get("externalPath"),
                 "title": r.get("title"), "location": r.get("locationsText"), "department": None,
                 "posted": r.get("postedOn"),
                 "url": r.get("externalPath") and f"{host}/{s['site']}{r['externalPath']}"}
                for r in data["jobPostings"]]
        return data.get("total"), rows
    return 20, fetch


def greenhouse(c, s, log):
    def fetch(offset):
        data = c.json("GET", f"https://boards-api.greenhouse.io/v1/boards/{s['token']}/jobs?content=true",
                      DEFAULT_DELAY, log)
        rows = [{"id": r.get("id"), "title": r.get("title"), "location": (r.get("location") or {}).get("name"),
                 "department": [d.get("name") for d in r.get("departments") or []],
                 "posted": r.get("first_published"), "url": r.get("absolute_url")}
                for r in data["jobs"]]
        return (data.get("meta") or {}).get("total"), rows
    return None, fetch


def ashby(c, s, log):
    def fetch(offset):
        data = c.json("GET", f"https://api.ashbyhq.com/posting-api/job-board/{s['token']}", DEFAULT_DELAY, log)
        rows = [{"id": r.get("id"), "title": r.get("title"), "location": r.get("location"),
                 "department": r.get("department"), "posted": r.get("publishedAt"), "url": r.get("applyUrl")}
                for r in data["jobs"]]
        return len(rows), rows
    return None, fetch


def lever(c, s, log):
    def fetch(offset):
        data = c.json("GET", f"https://api.lever.co/v0/postings/{s['token']}?mode=json", DEFAULT_DELAY, log)
        rows = [{"id": r.get("id"), "title": r.get("text"), "location": (r.get("categories") or {}).get("location"),
                 "department": (r.get("categories") or {}).get("department") or (r.get("categories") or {}).get("team"),
                 "posted": r.get("createdAt"), "url": r.get("applyUrl")}
                for r in data]
        return len(rows), rows
    return None, fetch


def smartrecruiters(c, s, log):
    def fetch(offset):
        url = f"https://api.smartrecruiters.com/v1/companies/{s['company']}/postings?limit=100&offset={offset}"
        data = c.json("GET", url, DEFAULT_DELAY, log)
        rows = [{"id": r.get("id"), "title": r.get("name"), "location": (r.get("location") or {}).get("fullLocation"),
                 "department": (r.get("department") or {}).get("label"), "posted": r.get("releasedDate"),
                 "url": r.get("id") and f"https://jobs.smartrecruiters.com/{s['company']}/{r['id']}"}
                for r in data["content"]]
        return data["totalFound"], rows
    return 100, fetch


def bofa(c, s, log):
    # Quirk: `rows` is the end index (exclusive), not a page length.
    def fetch(offset):
        url = (f"https://careers.bankofamerica.com/services/jobssearchservlet?start={offset}"
               f"&rows={offset + 100}&search=getAllJobs")
        data = c.json("GET", url, DEFAULT_DELAY, log)
        rows = [{"id": r.get("jobRequisitionId"), "title": r.get("postingTitle"), "location": r.get("location"),
                 "department": r.get("family") or r.get("lob"), "posted": r.get("postedDate"),
                 "url": r.get("jcrURL") and f"https://careers.bankofamerica.com{r['jcrURL']}"}
                for r in data["jobsList"]]
        return data["totalMatches"], rows
    return 100, fetch


def amazon(c, s, log):
    def fetch(offset):
        params = {"offset": offset, "result_limit": 100, "sort": "recent"}
        if s.get("search"):
            params["base_query"] = s["search"]
        data = c.json("GET", "https://www.amazon.jobs/en/search.json?" + urlencode(params), DEFAULT_DELAY, log)
        rows = [{"id": r.get("id_icims"), "title": r.get("title"), "location": r.get("normalized_location"),
                 "department": r.get("job_category"), "posted": r.get("posted_date"),
                 "url": r.get("job_path") and f"https://www.amazon.jobs{r['job_path']}"}
                for r in data["jobs"]]
        return data["hits"], rows
    return 100, fetch


ADAPTERS = {f.__name__: f for f in (oracle, eightfold, workday, greenhouse, ashby, lever, smartrecruiters, bofa, amazon)}
FIELDS = ("id", "title", "location", "department", "posted", "url")


def coverage(rows):
    return {f: f"{sum(1 for r in rows if r.get(f) not in (None, '', []))}/{len(rows)}" for f in FIELDS}


def identity(row):
    return str(row.get("path") or row.get("id"))


def verify(client, source, full):
    log = []
    result = {k: source[k] for k in ("key", "name", "ats", "tier")}
    result["search_term"] = source.get("search")
    try:
        page_size, fetch = ADAPTERS[source["ats"]](client, source, log)
        total, first = fetch(0)
        result["robots"] = client.robots_status(log[0]["url"])
        result.update(reported_total=total, page_size=page_size, first_page_count=len(first),
                      field_coverage=coverage(first),
                      sample={f: first[0].get(f) for f in FIELDS} if first else None)
        if not first:
            raise ValueError("response contained no postings")
        if page_size and total > page_size:
            total2, second = fetch(page_size)
            last_offset = (total - 1) // page_size * page_size
            _, last = fetch(last_offset) if last_offset > page_size else (None, second)
            result["pagination"] = {
                "second_page_count": len(second), "second_page_total": total2,
                "page1_page2_overlap": len({identity(r) for r in first} & {identity(r) for r in second}),
                "last_offset": last_offset, "last_page_count": len(last),
            }
        if full and source.get("full") and page_size:
            rows = list(first)
            for offset in range(page_size, total, page_size):
                rows += fetch(offset)[1]
            result["full_walk"] = {"rows": len(rows), "unique": len({identity(r) for r in rows}),
                                   "reported_total": total, "field_coverage": coverage(rows)}
        result["status"] = "verified"
    except (Blocked, requests.RequestException, ValueError, KeyError, IndexError, TypeError) as exc:
        result["status"] = "failed"
        result["error"] = f"{type(exc).__name__}: {exc}"[:300]
    result["requests"] = log
    result["checked_at"] = datetime.now(timezone.utc).isoformat(timespec="seconds")
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--full", action="store_true", help="walk selected boards end to end")
    parser.add_argument("--only", nargs="+", help="source keys to check; results are merged into the output file")
    args = parser.parse_args()

    results = {}
    if args.only and OUTPUT.exists():
        results = {r["key"]: r for r in json.loads(OUTPUT.read_text())["sources"]}

    client = Client()
    for source in SOURCES:
        if args.only and source["key"] not in args.only:
            continue
        r = verify(client, source, args.full)
        results[source["key"]] = r
        print(f"{r['status']:9} {r['key']:14} {r['ats']:15} total={r.get('reported_total')} "
              f"pages={r.get('pagination')} full={(r.get('full_walk') or {}).get('unique')} {r.get('error', '')}",
              flush=True)
        OUTPUT.parent.mkdir(parents=True, exist_ok=True)
        ordered = [results[s["key"]] for s in SOURCES if s["key"] in results]
        OUTPUT.write_text(json.dumps({"user_agent": USER_AGENT, "sources": ordered}, indent=2, ensure_ascii=False) + "\n")


if __name__ == "__main__":
    main()
