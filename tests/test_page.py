from datetime import date

import pytest

from marketintel import config, page, storage


def stock(name: str, growth_over_benchmark: float, is_benchmark: bool = False) -> dict:
    return {
        "name": name,
        "growth_over_benchmark": growth_over_benchmark,
        "is_benchmark": is_benchmark,
    }


@pytest.mark.parametrize(
    ("apple", "tesla", "alphabet", "sentence"),
    [
        (0.1, 0.2, 0.3, "All of them did."),
        (-0.1, -0.2, -0.3, "None of them did."),
        (0.1, -0.2, -0.3, "Apple did. Tesla and Alphabet did not."),
        (0.1, 0.2, 0.0, "Apple and Tesla did. Alphabet did not."),
    ],
)
def test_the_answer_names_the_winners(apple, tesla, alphabet, sentence):
    fund = stock("S&P 500 fund", 0.0, is_benchmark=True)
    others = [stock("Apple", apple), stock("Tesla", tesla), stock("Alphabet", alphabet)]
    assert page.answer([*others, fund]) == sentence


def test_the_page_shows_the_newest_day(sample_run):
    text = (sample_run / "index.html").read_text()
    assert "100 trading days, from 5 November 2025 to 31 March 2026." in text
    assert "Alphabet did. NVIDIA, Apple and Tesla did not." in text
    assert "S&amp;P 500 fund" in text
    for price in ["$174.40", "$253.79", "$287.56", "$371.75", "$597.55"]:
        assert price in text


def test_a_day_without_every_stock_is_left_out(sample_run, monkeypatch):
    monkeypatch.setattr(config, "DATA", sample_run)
    rows = storage.connect().metrics()
    late = [r for r in rows if (r["symbol"], r["day"]) != ("VOO", date(2026, 3, 31))]
    text = page.render(late)
    assert "99 trading days, from 5 November 2025 to 30 March 2026." in text
    assert "$371.75" not in text


def test_only_the_sample_is_called_a_sample(sample_run, monkeypatch):
    monkeypatch.setattr(config, "DATA", sample_run)
    rows = storage.connect().metrics()
    assert "sample prices" in page.render(rows)
    monkeypatch.setattr(config, "ALPHA_VANTAGE_API_KEY", "a-key")
    assert "sample prices" not in page.render(rows)
