"""Turns the daily numbers into one HTML page. page.html lays out its table and its charts."""

from datetime import date
from pathlib import Path

from jinja2 import Environment, StrictUndefined

from marketintel import config


def render(rows: list[dict]) -> str:
    table = {(row["symbol"], row["day"]): row for row in rows}
    # Only days on which every stock has a price, so that no stock is compared on an older day.
    days = [
        day
        for day in sorted({row["day"] for row in rows})
        if all((symbol, day) in table for symbol in config.SYMBOLS)
    ]
    colors = iter(f"--stock-{number}" for number in range(1, 9))
    newest, lines = [], []
    for stock in config.STOCKS:
        history = [table[stock["symbol"], day] for day in days]
        is_benchmark = stock["is_benchmark"] == "true"
        look = {
            "name": stock["name"],
            "is_benchmark": is_benchmark,
            "color": "--text" if is_benchmark else next(colors),
        }
        newest.append(history[-1] | look)
        lines.append(
            look
            | {
                "growth": [row["growth"] for row in history],
                "price": [row["adjusted_close"] for row in history],
                "average_20": [row["average_20"] for row in history],
                "average_50": [row["average_50"] for row in history],
            }
        )
    environment = Environment(autoescape=True, trim_blocks=True, undefined=StrictUndefined)
    environment.filters["written"] = written
    template = environment.from_string(Path(__file__).with_name("page.html").read_text())
    return template.render(
        days=days,
        stocks=newest,
        charts={"days": [f"{day.day} {day:%b %Y}" for day in days], "stocks": lines},
        answer=answer(newest),
        is_sample=not config.ALPHA_VANTAGE_API_KEY,
    )


def answer(stocks: list[dict]) -> str:
    """Which stocks did better than the S&P 500, in words."""
    others = [stock for stock in stocks if not stock["is_benchmark"]]
    ahead = [stock["name"] for stock in others if stock["growth_over_benchmark"] > 0]
    behind = [stock["name"] for stock in others if stock["growth_over_benchmark"] <= 0]
    if not ahead:
        return "None of them did."
    if not behind:
        return "All of them did."
    return f"{listed(ahead)} did. {listed(behind)} did not."


def listed(names: list[str]) -> str:
    *first, last = names
    return f"{', '.join(first)} and {last}" if first else last


def written(day: date) -> str:
    return f"{day.day} {day:%B %Y}"
