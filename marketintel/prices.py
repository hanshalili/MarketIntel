"""Daily closing prices from Alpha Vantage, or from the answers in sample/ without a key."""

import json
import time

import requests

from marketintel import config

DAYS = "Time Series (Daily)"


class SourceError(Exception):
    """Alpha Vantage did not send usable prices."""


def fetch(symbol: str) -> str:
    """The newest 100 trading days of one stock, exactly as Alpha Vantage sends them."""
    key = config.ALPHA_VANTAGE_API_KEY
    if not key:
        return (config.PROJECT / "sample" / f"{symbol}.json").read_text()
    time.sleep(1.2)  # a free key allows one request a second
    try:
        response = requests.get(
            "https://www.alphavantage.co/query",
            params={"function": "TIME_SERIES_DAILY", "symbol": symbol, "apikey": key},
            timeout=30,
        )
    except requests.RequestException as error:
        # The original error quotes the whole address, and with it the key.
        raise SourceError(f"Alpha Vantage could not be reached ({type(error).__name__})") from None
    if not response.ok:
        raise SourceError(f"Alpha Vantage answered {response.status_code}")
    if DAYS not in response.text:
        # A used-up limit or an unknown symbol comes as a normal answer that holds only a message.
        raise SourceError(f"Alpha Vantage: {response.text[:300].replace(key, '(your key)')}")
    return response.text


def parse(answer: str) -> list[dict]:
    """One row for each trading day. Only the closing price is used further on."""
    content = json.loads(answer)
    symbol = content["Meta Data"]["2. Symbol"]
    return [
        {"symbol": symbol, "day": day, "close": float(prices["4. close"])}
        for day, prices in content[DAYS].items()
    ]
