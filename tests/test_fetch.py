import httpx
import pytest

from cfbmodel import fetch
from cfbmodel.fetch import Fetcher


def _fetcher(con, tmp_path, responses, monkeypatch):
    calls, slept = [], []

    def handler(request):
        calls.append(str(request.url))
        return responses[min(len(calls), len(responses)) - 1]

    monkeypatch.setattr(fetch.time, "sleep", slept.append)
    f = Fetcher(con, raw_dir=tmp_path, client=httpx.Client(transport=httpx.MockTransport(handler)), min_interval=0)
    return f, calls, slept


def test_a_throttled_request_waits_as_asked_then_succeeds(con, tmp_path, monkeypatch):
    f, calls, slept = _fetcher(con, tmp_path, [httpx.Response(429, headers={"retry-after": "8"}),
                                               httpx.Response(503), httpx.Response(200, content=b"ok")], monkeypatch)
    snap = f.fetch("bcftoys", "https://bcftoys.com/2022-gp")
    assert snap.body == b"ok" and len(calls) == 3
    assert slept == [9.0, 4.0]                     # Retry-After plus a second, then 2 * 2**1
    assert con.execute("SELECT count(*) FROM raw_snapshots").fetchone()[0] == 1


def test_it_gives_up_after_the_last_try(con, tmp_path, monkeypatch):
    f, calls, _ = _fetcher(con, tmp_path, [httpx.Response(429)], monkeypatch)
    with pytest.raises(httpx.HTTPStatusError):
        f.fetch("bcftoys", "https://bcftoys.com/2022-gp")
    assert len(calls) == 5


def test_a_client_error_is_not_retried(con, tmp_path, monkeypatch):
    f, calls, _ = _fetcher(con, tmp_path, [httpx.Response(404)], monkeypatch)
    with pytest.raises(httpx.HTTPStatusError):
        f.fetch("bcftoys", "https://bcftoys.com/2022-gp")
    assert len(calls) == 1
