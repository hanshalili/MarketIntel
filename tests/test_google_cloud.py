"""The Google Cloud storage, with a folder and DuckDB behind Google's own two clients."""

import json

import duckdb
import pytest

from marketintel import config, prices, steps, storage

bigquery = pytest.importorskip("google.cloud.bigquery", reason="needs: uv sync --all-extras")
cloud_storage = pytest.importorskip("google.cloud.storage", reason="needs: uv sync --all-extras")
TYPES = {"STRING": "text", "DATE": "date", "FLOAT64": "double"}


class Bucket:
    files: dict[str, str]

    def __init__(self, project):
        self.project, self.files = project, {}

    def bucket(self, name):
        assert name == f"{self.project}-marketintel"
        return self

    def blob(self, name):
        self.name = name
        return self

    def upload_from_string(self, text, content_type):
        self.files[self.name] = text

    def download_as_text(self):
        return self.files[self.name]


class Tables:
    """Runs the real SQL, and accepts only rows that could be sent to BigQuery."""

    def __init__(self, project, default_query_job_config):
        assert str(default_query_job_config.default_dataset) == f"{project}.marketintel"
        self.database = duckdb.connect()
        self.database.execute("create table prices (symbol text, day date, close double)")

    def load_table_from_json(self, rows, table, job_config):
        columns = ", ".join(f"{f.name} {TYPES[f.field_type]}" for f in job_config.schema)
        name = table.split(".")[-1]
        assert job_config.write_disposition == "WRITE_TRUNCATE"
        self.database.execute(f"create or replace table {name} ({columns})")
        for row in json.loads(json.dumps(rows)):
            self.database.execute(f"insert into {name} values ($symbol, $day, $close)", row)
        return self

    def query(self, sql):
        self.database.execute(sql.replace("`", ""))
        return self

    def result(self):
        columns = [column[0] for column in self.database.description]
        return [dict(zip(columns, row, strict=True)) for row in self.database.fetchall()]


@pytest.fixture
def cloud(monkeypatch):
    monkeypatch.setattr(config, "ALPHA_VANTAGE_API_KEY", "a-key")
    monkeypatch.setattr(config, "GCP_PROJECT_ID", "a-project")
    monkeypatch.setattr(bigquery, "Client", Tables)
    monkeypatch.setattr(cloud_storage, "Client", Bucket)
    store = storage.connect()
    monkeypatch.setattr(storage, "connect", lambda: store)
    return store


def answer(symbol: str, closes: dict[str, str]) -> str:
    days = {day: {"4. close": close} for day, close in closes.items()}
    return json.dumps({"Meta Data": {"2. Symbol": symbol}, prices.DAYS: days})


def test_a_day_that_comes_again_is_replaced(cloud, monkeypatch):
    first = answer("TSLA", {"2026-03-31": "370.00", "2026-03-30": "355.28"})
    second = answer("TSLA", {"2026-04-01": "381.26", "2026-03-31": "371.75"})
    for text in [first, second]:
        monkeypatch.setattr(prices, "fetch", lambda symbol, text=text: text)
        steps.load([steps.fetch("TSLA")])
    assert cloud.bucket.files == {
        "raw/TSLA/2026-03-31.json": first,
        "raw/TSLA/2026-04-01.json": second,
    }
    rows = cloud.tables.query("select * from prices order by day").result()
    assert [(str(row["day"]), row["close"]) for row in rows] == [
        ("2026-03-30", 355.28),
        ("2026-03-31", 371.75),
        ("2026-04-01", 381.26),
    ]


def test_dbt_is_sent_to_the_same_project(cloud):
    assert (cloud.dbt_target, cloud.dbt_settings) == ("bigquery", {"GCP_PROJECT_ID": "a-project"})
    assert cloud.dataset == "a-project.marketintel"
