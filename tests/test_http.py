import pytest
import requests

from financeradar.http import AccessRefused, FetchError, MalformedResponse

from helpers import Response, greenhouse, make_client, with_changes

URL = "https://api.test/acme"
SOURCE = greenhouse()


def fetch(*answers, source=SOURCE):
    sleeps = []
    client = make_client({URL: list(answers)}, sleeps=sleeps)
    return client, sleeps, lambda: client.fetch(source, URL)


def test_success_keeps_the_original_text():
    client, _, call = fetch(Response(body={"jobs": []}))
    text, data, meta = call()
    assert text == '{"jobs": []}' and data == {"jobs": []}
    assert meta["fetched_at"] == "2026-01-01T12:00:00Z" and meta["status"] == 200


def test_server_errors_back_off_exponentially_then_give_up():
    client, sleeps, call = fetch(Response(500))
    with pytest.raises(FetchError, match="3 attempts"):
        call()
    assert client.request_count == 3 and sleeps == [2, 4]


def test_connection_errors_are_retried():
    client, _, call = fetch(requests.Timeout(), Response(body={}))
    call()
    assert client.request_count == 2


def test_retry_after_is_respected():
    client, sleeps, call = fetch(Response(429, headers={"Retry-After": "7"}), Response(body={}))
    call()
    assert sleeps == [7] and client.request_count == 2


def test_retries_for_rate_limits_are_bounded():
    client, _, call = fetch(Response(429, headers={"Retry-After": "1"}))
    with pytest.raises(FetchError):
        call()
    assert client.request_count == 3


@pytest.mark.parametrize("response", [
    Response(429),
    Response(429, headers={"Retry-After": "86400"}),
    Response(401), Response(403),
    Response(429, "<html><h1>Security Check</h1></html>", {"Retry-After": "1"}),
    Response(503, "blocked", {"cf-mitigated": "challenge"}),
    Response(200, "<html>Security Check</html>"),
])
def test_refusals_are_never_retried(response):
    client, sleeps, call = fetch(response)
    with pytest.raises(AccessRefused):
        call()
    assert client.request_count == 1 and sleeps == []


def test_other_client_errors_fail_without_retry():
    client, _, call = fetch(Response(404))
    with pytest.raises(FetchError):
        call()
    assert client.request_count == 1


@pytest.mark.parametrize("body", ["not json", '{"jobs": [', "<html>maintenance</html>"])
def test_malformed_bodies_fail(body):
    _, _, call = fetch(Response(200, body))
    with pytest.raises(MalformedResponse):
        call()


def test_requests_are_paced():
    sleeps = []
    client = make_client({URL: Response(body={})}, sleeps=sleeps)
    ticks = iter([0.0, 1.0, 5.0])
    client.monotonic = lambda: next(ticks)
    source = with_changes(SOURCE, pace_seconds=8)
    client.fetch(source, URL)
    client.fetch(source, URL)
    assert sleeps == [7.0]
