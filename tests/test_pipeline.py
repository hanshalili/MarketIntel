"""Whole runs, with DuckDB in the place of BigQuery."""

import statistics
from datetime import date, timedelta
from itertools import pairwise

import pytest

from marketintel import config, prices, steps, storage
from marketintel.__main__ import main

LAST = date(2026, 3, 31)


def metrics_of(closes: dict[str, list[float]], last_day: date) -> dict[tuple, dict]:
    """What the models make of these prices. The last one of each stock is from the last day."""
    store = storage.connect()
    store.folder.mkdir(parents=True)
    store.save_prices(
        [
            {"symbol": symbol, "day": str(last_day - timedelta(days=age)), "close": close}
            for symbol, history in closes.items()
            for age, close in enumerate(reversed(history))
        ]
    )
    steps.build()
    return {(row["symbol"], row["day"]): row for row in store.metrics()}


def test_the_numbers_match_a_second_calculation(sample_run, monkeypatch):
    monkeypatch.setattr(config, "DATA", sample_run)
    rows = {(row["symbol"], row["day"]): row for row in storage.connect().metrics()}
    assert len(rows) == 5 * 100
    for symbol in config.SYMBOLS:
        answer = sorted(prices.parse(prices.fetch(symbol)), key=lambda row: row["day"])
        closes = [row["close"] for row in answer]
        returns = [new / old - 1 for old, new in pairwise(closes)]
        first = next(row["close"] for row in answer if row["day"] == "2025-11-05")
        newest = rows[symbol, LAST]
        assert newest["close"] == closes[-1]
        assert newest["daily_return"] == pytest.approx(returns[-1])
        assert newest["growth"] == pytest.approx(closes[-1] / first - 1)
        assert newest["average_20"] == pytest.approx(statistics.mean(closes[-20:]))
        assert newest["average_50"] == pytest.approx(statistics.mean(closes[-50:]))
        assert newest["volatility"] == pytest.approx(statistics.stdev(returns[-20:]) * 252**0.5)
        assert newest["drawdown"] == pytest.approx(closes[-1] / max(closes) - 1)
        assert newest["growth_over_benchmark"] == pytest.approx(
            newest["growth"] - rows["VOO", LAST]["growth"]
        )


def test_a_second_run_changes_nothing(sample_run, monkeypatch):
    monkeypatch.setattr(config, "DATA", sample_run)
    before = storage.connect().metrics()
    page = (sample_run / "index.html").read_text()
    assert main() == 0
    assert storage.connect().metrics() == before
    assert (sample_run / "index.html").read_text() == page


def test_every_stock_is_measured_from_the_same_day():
    # Tesla has one day more than the fund, and it doubled right after that day.
    rows = metrics_of({"TSLA": [50.0, 60.0, 66.0], "VOO": [200.0, 220.0]}, LAST)
    assert {day for _, day in rows} == {LAST - timedelta(days=1), LAST}
    assert rows["TSLA", LAST]["growth"] == pytest.approx(0.1)
    assert rows["TSLA", LAST]["growth_over_benchmark"] == pytest.approx(0)


def test_an_average_waits_until_it_has_enough_days():
    rows = metrics_of({"VOO": [float(price) for price in range(100, 151)]}, LAST)
    filled = {
        name: min(day for (_, day), row in rows.items() if row[name] is not None)
        for name in ["average_20", "average_50", "volatility"]
    }
    first = LAST - timedelta(days=50)
    assert filled == {
        "average_20": first + timedelta(days=19),
        "average_50": first + timedelta(days=49),
        "volatility": first + timedelta(days=20),
    }


def test_a_split_is_not_a_crash():
    split = date(2022, 8, 25)  # 3-for-1, listed in dbt/seeds/splits.csv
    rows = metrics_of({"TSLA": [900.0, 300.0]}, split)
    assert rows["TSLA", split - timedelta(days=1)]["close"] == 900
    assert rows["TSLA", split - timedelta(days=1)]["adjusted_close"] == pytest.approx(300)
    assert rows["TSLA", split]["daily_return"] == pytest.approx(0)


def test_a_price_that_collapses_stops_the_run_and_keeps_the_page(monkeypatch, capsys):
    page = config.DATA / "index.html"
    page.write_text("yesterday's page")
    sample = prices.fetch
    monkeypatch.setattr(prices, "fetch", lambda symbol: sample(symbol).replace("174.40", "17.44"))
    assert main() == 1
    assert "the page was not changed" in capsys.readouterr().err
    assert page.read_text() == "yesterday's page"
