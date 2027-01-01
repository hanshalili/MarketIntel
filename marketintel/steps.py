"""The four steps of a run, in order. The command line and the Airflow schedule both use them."""

import os
import subprocess

from marketintel import config, page, prices, storage


def fetch(symbol: str) -> str:
    """Keep the newest answer for one stock, named after its last trading day. Returns the name."""
    answer = prices.fetch(symbol)
    newest = max(row["day"] for row in prices.parse(answer))
    name = f"raw/{symbol}/{newest}.json"
    storage.connect().keep(name, answer)
    return name


def load(names: list[str]) -> None:
    """Put the kept answers into the table of prices."""
    store = storage.connect()
    store.save_prices([row for name in names for row in prices.parse(store.read(name))])


def build() -> None:
    """Let dbt work out the daily numbers and test them. A failed test stops the run here."""
    store = storage.connect()
    options = [f"--project-dir={config.DBT}", f"--profiles-dir={config.DBT}"]
    subprocess.run(
        ["dbt", "build", f"--target={store.dbt_target}", *options],
        env=os.environ | store.dbt_settings,
        check=True,
    )


def draw() -> str:
    """Write the page. Returns where it is."""
    config.DATA.mkdir(exist_ok=True)
    file = config.DATA / "index.html"
    file.write_text(page.render(storage.connect().metrics()))
    return str(file)
