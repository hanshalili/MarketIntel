"""Settings, read from environment variables or from a .env file in the project folder."""

import csv
import os
from pathlib import Path

from dotenv import load_dotenv

PROJECT = Path(__file__).resolve().parent.parent
DATA = PROJECT / "data"
DBT = PROJECT / "dbt"
load_dotenv(PROJECT / ".env")

# Without a key, the pipeline reads the answers in sample/ and uses no network.
ALPHA_VANTAGE_API_KEY = os.getenv("ALPHA_VANTAGE_API_KEY", "")

# Without a project, everything stays in data/ on this computer.
GCP_PROJECT_ID = os.getenv("GCP_PROJECT_ID", "")

# dbt loads the same file as a table, so the list of stocks is kept in one place.
with (DBT / "seeds" / "stocks.csv").open() as file:
    STOCKS = list(csv.DictReader(file))
SYMBOLS = [stock["symbol"] for stock in STOCKS]
