"""Where the raw answers and the tables are kept: in data/ on this computer, or in Google Cloud."""

from pathlib import Path

import duckdb

from marketintel import config

METRICS = "select * from daily_metrics order by day, symbol"


class ThisComputer:
    """Files in a folder and a DuckDB database, so that everything also runs without an account."""

    dbt_target = "duckdb"

    def __init__(self, folder: Path):
        self.folder = folder
        self.database = folder / "marketintel.duckdb"
        self.dbt_settings = {"DUCKDB_PATH": str(self.database)}

    def keep(self, name: str, text: str) -> None:
        file = self.folder / name
        file.parent.mkdir(parents=True, exist_ok=True)
        file.write_text(text)

    def read(self, name: str) -> str:
        return (self.folder / name).read_text()

    def save_prices(self, rows: list[dict]) -> None:
        """Add the rows. A day that is already there is replaced."""
        with duckdb.connect(str(self.database)) as database:
            database.execute(
                "create table if not exists prices"
                " (symbol text, day date, close double, primary key (symbol, day))"
            )
            database.executemany(
                "insert or replace into prices values ($symbol, $day, $close)", rows
            )

    def metrics(self) -> list[dict]:
        with duckdb.connect(str(self.database), read_only=True) as database:
            answer = database.execute(METRICS)
            columns = [column[0] for column in answer.description]
            return [dict(zip(columns, row, strict=True)) for row in answer.fetchall()]


class GoogleCloud:
    """A Cloud Storage bucket and a BigQuery dataset. infra/main.tf makes both."""

    dbt_target = "bigquery"

    def __init__(self, project: str):
        from google.cloud import bigquery, storage

        self.dbt_settings = {"GCP_PROJECT_ID": project}
        self.bucket = storage.Client(project).bucket(f"{project}-marketintel")
        self.dataset = f"{project}.marketintel"
        in_dataset = bigquery.QueryJobConfig(default_dataset=self.dataset)
        self.tables = bigquery.Client(project, default_query_job_config=in_dataset)
        self.replace = bigquery.LoadJobConfig(
            write_disposition="WRITE_TRUNCATE",
            schema=[
                bigquery.SchemaField("symbol", "STRING"),
                bigquery.SchemaField("day", "DATE"),
                bigquery.SchemaField("close", "FLOAT64"),
            ],
        )

    def keep(self, name: str, text: str) -> None:
        self.bucket.blob(name).upload_from_string(text, content_type="application/json")

    def read(self, name: str) -> str:
        return self.bucket.blob(name).download_as_text()

    def save_prices(self, rows: list[dict]) -> None:
        """Add the rows. A day that is already there is replaced."""
        new = f"{self.dataset}.new_prices"
        self.tables.load_table_from_json(rows, new, job_config=self.replace).result()
        self.tables.query(
            "merge into prices using new_prices"
            " on prices.symbol = new_prices.symbol and prices.day = new_prices.day"
            " when matched then update set close = new_prices.close"
            " when not matched then insert (symbol, day, close)"
            " values (new_prices.symbol, new_prices.day, new_prices.close)"
        ).result()

    def metrics(self) -> list[dict]:
        return [dict(row) for row in self.tables.query(METRICS).result()]


def connect() -> ThisComputer | GoogleCloud:
    if not config.ALPHA_VANTAGE_API_KEY:
        return ThisComputer(config.DATA / "sample")  # sample prices never mix with real ones
    if config.GCP_PROJECT_ID:
        return GoogleCloud(config.GCP_PROJECT_ID)
    return ThisComputer(config.DATA / "real")
