"""What makes a run fail: pipeline faults do, individual source failures do not."""

import json

import pytest
import requests

from financeradar import __main__ as cli
from financeradar import snapshot

from helpers import BASE, Response, Session, board


def write_config(tmp_path, *ids):
    text = "[defaults]\n" + "".join(f"{k} = {v}\n" for k, v in {**BASE, "max_retries": 0}.items())
    text += '''[ats.greenhouse]
method = "GET"
endpoint = "https://api.test/{token}"
pagination = "none"
url_template = "{url}"
'''
    for source_id in ids:
        text += f'''[[sources]]
id = "{source_id}"
employer = "{source_id}"
ats = "greenhouse"
enabled = true
access = "documented_api"
params = {{ token = "{source_id}" }}
'''
    path = tmp_path / "employers.toml"
    path.write_text(text)
    return path


@pytest.fixture
def cli_run(tmp_path, monkeypatch):
    def invoke(routes, command="run", extra=()):
        session = Session(routes)
        monkeypatch.setattr(requests.Session, "request",
                            lambda self, method, url, **kwargs: session.request(method, url, **kwargs))
        config = write_config(tmp_path, "a", "b", "c")
        return cli.main(["--config", str(config), "--data-dir", str(tmp_path / "data"), command, *extra])

    return invoke


A, B, C = (f"https://api.test/{n}" for n in "abc")


@pytest.mark.parametrize("failures", [1, 2])
def test_a_degraded_run_succeeds_and_reports_the_failures(tmp_path, cli_run, failures):
    routes = {url: Response(500) if n < failures else board(n) for n, url in enumerate((A, B, C))}
    assert cli_run(routes) == 0
    document = json.loads((tmp_path / "data" / "status.json").read_text())
    assert document["coverage"]["degraded"] and len(document["coverage"]["failed"]) == failures
    assert document["days_with_success"] == 1
    assert cli_run(routes, "verify") == 0


def test_a_run_that_collects_nothing_fails(tmp_path, cli_run):
    report = tmp_path / "report.json"
    code = cli_run({u: Response(500) for u in (A, B, C)}, extra=["--report", str(report)])
    assert code != 0 and json.loads(report.read_text())["succeeded"] == 0
    assert not (tmp_path / "data" / "status.json").exists()


def test_a_history_reconstruction_fault_fails_the_run(tmp_path, cli_run):
    broken = tmp_path / "data" / "raw" / "2000-01-01" / "a.json.gz"
    broken.parent.mkdir(parents=True)
    broken.write_bytes(b"junk")
    with pytest.raises(snapshot.SnapshotError):
        cli_run({u: board(1) for u in (A, B, C)}, "history")


def test_a_verification_fault_fails_the_check(tmp_path, cli_run):
    routes = {u: board(1) for u in (A, B, C)}
    assert cli_run(routes) == 0
    (tmp_path / "data" / "history.csv").write_text("edited")
    assert cli_run(routes, "verify") == 1
