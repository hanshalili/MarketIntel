"""The pipeline as an Airflow schedule: every weekday at 20:00 in New York, after the market closes.

Every run asks for the newest 100 trading days, so an evening that failed is made up for by the
next one.
"""

from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

from airflow.sdk import dag, task

from marketintel import config, steps


@dag(
    schedule="0 20 * * 1-5",
    start_date=datetime(2026, 1, 1, tzinfo=ZoneInfo("America/New_York")),
    catchup=False,
    max_active_runs=1,  # DuckDB lets only one program at a time write to its file
    default_args={"retries": 2, "retry_delay": timedelta(minutes=10)},
)
def marketintel_daily() -> None:
    # One stock at a time, because a free Alpha Vantage key allows one request a second.
    answers = task(steps.fetch, max_active_tis_per_dagrun=1).expand(symbol=config.SYMBOLS)
    task(steps.load)(answers) >> task(steps.build)() >> task(steps.draw)()


marketintel_daily()
