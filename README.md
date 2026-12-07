# Olist E-commerce Analytics Platform

A local data engineering project for analyzing orders, product sales, payments, customer reviews, and fulfillment in the Brazilian Olist marketplace. It takes a public CSV snapshot through validation, relational storage, tested analytics marts, and reporting.

## Architecture

```mermaid
flowchart LR
    CSV[Eight Olist CSV files] --> ETL[Prefect and pandas]
    ETL --> DQ[JSON quality report]
    ETL --> Raw[PostgreSQL source tables]
    Raw --> Stage[dbt staging views]
    Stage --> Marts[dbt facts and dimensions]
    Marts --> App[Streamlit assistant]
    Marts --> Reports[Python reports and notebooks]
    Marts --> BI[Power BI Desktop]
    App <--> OpenAI[OpenAI SQL generation]
```

| Component | Responsibility |
| --- | --- |
| Python 3.11–3.13, pandas, Prefect | Parse, clean, validate, and load the snapshot. Run dbt and record refresh status. |
| PostgreSQL, SQLAlchemy, dbt Core | Store relational sources, build SQL models, test keys and relationships, and reconcile metrics. |
| Streamlit, OpenAI, pglast, Plotly | Generate SQL from a question, validate it, execute it with a restricted role, and present the result. |
| Matplotlib, notebooks, Power BI | Produce static reports, inspect the data, and present a four-page warehouse report. |
| uv, Docker Compose, pytest, GitHub Actions | Lock dependencies, run services locally, and automate unit and PostgreSQL integration tests. |

## Warehouse model

| Relation | Grain |
| --- | --- |
| `fact_orders` | One row per order. Includes fulfillment, latest scored review, payment summaries, and freight-inclusive order revenue. |
| `fact_sales` | One row per order item. Includes product, seller, price, freight, revenue, and delivery eligibility. |
| `dim_customers` | One row per stable customer ID. Uses the latest purchase location and includes delivered-order RFM. |
| `dim_products`, `dim_sellers` | One row per product or seller. |
| `dim_date` | One row per calendar date in the snapshot range. |

Default sales KPIs use delivered orders and include freight. Payment totals are separate from revenue and stay null when no payment was recorded. The late delivery rate excludes orders with unknown delivery timing. See the [metric definitions](docs/metric_modeling_rules.md).

## Run locally

Install Docker with Compose v2. Download the [Brazilian E-Commerce Public Dataset by Olist](https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce), then place the eight files named in [`config/config.yaml`](config/config.yaml) under `data/raw/`. The geolocation CSV is outside the pipeline.

Copy `.env.example` to `.env`. Set separate passwords for `POSTGRES_PASSWORD`, `WAREHOUSE_DB_PASSWORD`, and `ANALYTICS_DB_PASSWORD`. Set `OPENAI_API_KEY` to use natural-language SQL. No API key is needed for ingestion, dbt, or Python reporting.

```sh
docker compose up -d --wait db
docker compose run --build --rm etl
docker compose up --build -d assistant
```

Open the assistant at <http://localhost:8501>. PostgreSQL is exposed only on localhost. For an existing database volume or a PostgreSQL instance outside Docker, follow the [role bootstrap and recovery instructions](docs/application_operations.md). Rotate any legacy passwords you reused.

To generate Python reports from the ready warehouse, install [uv](https://docs.astral.sh/uv/) with Python 3.11–3.13 available and run the following from the repository root. The output includes five PNGs and five CSV summaries.

```sh
uv sync --frozen
uv run --frozen python analysis/scripts/run_analysis.py
```

## Reliability and access

- The source is a static snapshot, so full replacement keeps reruns predictable and incorporates historical corrections. File, column, type, key, relationship, and row-count checks run before loading. Identical rows can collapse and conflicting keys fail validation. The [quality report](docs/data_quality_notes.md) describes the prepared input.
- Source writes and the transition to `building` commit in one PostgreSQL transaction. A failed load rolls back to the previous snapshot. dbt then rebuilds the marts and runs tests. They publish separately. The flow reports `ready` only after dbt succeeds and marks a failed build `failed`. An interruption after source commit can leave `building`; rerun the flow to recover.
- The bootstrap administrator provisions a warehouse writer and an analytics reader. The reader can select the approved marts and refresh status. The assistant validates one PostgreSQL `SELECT`, executes it read-only, and applies a five-second statement timeout and a 1,000-row display cap.
- The assistant generates SQL per request. Semantic cache matches were removed because similar wording can imply different filters, date ranges, and grains. Summaries of a small preview are optional.

## Reporting and verification

- [`analysis/notebooks/`](analysis/notebooks/) and [`sql/sample_queries.sql`](sql/sample_queries.sql) show source inspection and warehouse analysis.
- The [Power BI project](dashboard/powerbi/OlistWarehouseProject.pbip) refreshes from the six PostgreSQL marts. Its full-data reconciliation matched 37 DAX and SQL values. See the [four refreshed page exports](dashboard/exports/current/) and [refresh and KPI notes](dashboard/powerbi_model_notes.md). The older CSV-based PBIX and PNGs remain in [historical exports](dashboard/exports/).

```sh
uv run --frozen pytest -q
```

PostgreSQL tests run in CI against a disposable database. To run them locally, use a dedicated `olist_test_*` database and enable `OLIST_TEST_POSTGRES=1` as described in the [operations guide](docs/application_operations.md). Keep application data out of the integration-test database.

The isolated verification passed 68 Python and PostgreSQL tests. Both full Olist reruns built 14 dbt models and passed 38 dbt data tests. See the [verification record](docs/verification.md) for the measured results and live assistant sample.

## Repository layout

| Path | Contents |
| --- | --- |
| `main_etl.py`, `config/`, `etl/`, `db/` | Snapshot flow, input contract, loader, and PostgreSQL bootstrap. |
| `dbt/` | Staging, dimensions, facts, and warehouse data tests. |
| `app/` | Assistant, SQL validation, query execution, and reference questions. |
| `analysis/`, `sql/`, `dashboard/` | Python reports, notebooks, example SQL, Power BI artifacts and guidance. |
| `tests/`, `.github/workflows/` | Unit and PostgreSQL integration tests and CI. |

This platform is designed for local batch analytics. It loads the configured CSVs into memory and rebuilds the marts each run. OpenAI output can vary, and a small reference evaluation measures only its sampled questions. Power BI and direct SQL clients need to check warehouse readiness before refresh.

[MIT License](LICENSE)
