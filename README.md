# MarketIntel

Every weekday, MarketIntel collects the closing prices of four technology stocks and of a fund that
follows the S&P 500, works out how each has done, and draws a page that shows which of them beat
the fund.

It is a learning project about data pipelines, not investment advice.

![The page: a table with the newest numbers of each stock, and a chart of their growth](docs/page.png)

## Try it

You need [uv](https://docs.astral.sh/uv/getting-started/installation/), which also installs Python.

```bash
git clone https://github.com/hanshalili/MarketIntel.git
cd MarketIntel
uv run marketintel
```

Then open `data/index.html` in a browser. No key is needed: without one, MarketIntel uses the real
prices in [`sample/`](sample), which end on 31 March 2026, and the page says so.

For the newest prices, copy `.env.example` to `.env` and add a free
[Alpha Vantage key](https://www.alphavantage.co/support/#api-key). It allows 25 requests a day, and
a run uses five.

## How it works

```mermaid
flowchart LR
    source["Alpha Vantage"] -->|fetch| answers["Raw answers<br>as files"]
    answers -->|load| prices[("Table of prices<br>in DuckDB or BigQuery")]
    prices -->|build| numbers[("Daily numbers<br>by dbt")]
    numbers -->|draw| page["Web page"]
```

| Step | What it does |
| --- | --- |
| `fetch` | Gets the newest 100 trading days of each stock and keeps the answer unchanged. |
| `load` | Puts the closing prices into one table. A day that is already there is replaced, so running twice changes nothing. |
| `build` | Lets [dbt](dbt/models) work out growth, averages, volatility and the distance from the high, and then test them. |
| `draw` | Writes the page. If a dbt test failed, this step does not run and the last good page stays. |

Three rules keep the comparison fair:

- All growth is counted from the first day on which every stock has a price.
- An average stays empty until it has as many days as its name says.
- Prices are corrected for the stock splits in [`splits.csv`](dbt/seeds/splits.csv), so a 4-for-1
  split does not look like a 75% loss. A move of more than 30% in a day that is not listed there
  stops the run. Dividends are not counted.

To follow other stocks, eight at most, change [`stocks.csv`](dbt/seeds/stocks.csv). They need a
key, because the sample holds only these five.

## Every day, and in the cloud

`docker compose up --build` starts Airflow at <http://localhost:8080> and prints its password.
Switch on [`marketintel_daily`](dags/marketintel_daily.py) there. It runs once right away, and then
every weekday at 20:00 in New York, after the market closes.

With a Google Cloud project in `.env` as well, the raw answers are kept in Cloud Storage and the
tables in BigQuery. [Terraform](infra/main.tf) makes both, and `destroy` in the place of `apply`
removes them again:

```bash
gcloud auth application-default login
terraform -chdir=infra init
terraform -chdir=infra apply -var project=YOUR_PROJECT_ID
uv run --extra google marketintel
```

## Tests

```bash
uv sync --all-extras
uv run pytest
```

The tests need no key and no network. One of them works out every number of the newest day a second
time, in plain Python. Replayed answers stand in for Alpha Vantage, and DuckDB for BigQuery. On
GitHub, the Docker version also runs its schedule once, and Terraform checks its file. Not tested:
Alpha Vantage and Google Cloud themselves.

## License

[MIT](LICENSE)
