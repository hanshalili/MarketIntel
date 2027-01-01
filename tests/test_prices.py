import traceback

import pytest
import requests
import responses

from marketintel import config, prices

KEY = "a-secret-key"


@pytest.fixture(autouse=True)
def with_a_key(monkeypatch):
    monkeypatch.setattr(config, "ALPHA_VANTAGE_API_KEY", KEY)
    monkeypatch.setattr(prices.time, "sleep", lambda seconds: None)


@responses.activate
def test_prices_come_from_alpha_vantage_when_there_is_a_key():
    sample = (config.PROJECT / "sample" / "TSLA.json").read_text()
    responses.get("https://www.alphavantage.co/query", body=sample)
    rows = prices.parse(prices.fetch("TSLA"))
    assert responses.calls[0].request.params == {
        "function": "TIME_SERIES_DAILY",
        "symbol": "TSLA",
        "apikey": KEY,
    }
    assert len(rows) == 101
    assert rows[0] == {"symbol": "TSLA", "day": "2026-03-31", "close": 371.75}


@pytest.mark.parametrize(
    "answer",
    [
        {"json": {"Information": f"Your API key {KEY} has used its 25 requests"}},
        {"json": {"Error Message": "Invalid API call"}},
        {"status": 503},
        {"body": requests.ConnectionError(f"https://www.alphavantage.co/query?apikey={KEY}")},
    ],
    ids=["used up", "unknown stock", "broken", "no connection"],
)
@responses.activate
def test_a_problem_is_reported_without_the_key(answer):
    responses.get("https://www.alphavantage.co/query", **answer)
    with pytest.raises(prices.SourceError) as problem:
        prices.fetch("TSLA")
    assert KEY not in "".join(traceback.format_exception(problem.value))
