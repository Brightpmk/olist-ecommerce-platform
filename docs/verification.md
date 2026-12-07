# Verification record

## Clean snapshot and full dataset

Verification used an isolated Git archive with a fresh environment, a separate Docker Compose project, and the eight configured Olist CSVs. The copy used its own database volume and generated service passwords. The original workspace and any user database were outside the test setup.

```sh
uv sync --frozen --python 3.13
docker compose config --quiet
docker compose up -d --wait db
docker compose build etl assistant
docker compose run --rm etl
docker compose run --rm etl
docker compose up -d assistant
uv run --frozen python analysis/scripts/run_analysis.py
```

Both full loads built 14 models and passed 38 dbt data tests. The verified row counts were 99,441 orders, 112,650 items, 96,096 stable customers, 32,951 products, 3,095 sellers, and 774 dates. Delivered revenue reconciled between the order and item facts. The restricted role rendered the ready Streamlit form and generated five PNGs and five summary CSVs. All four sample SQL queries and the code cells in the three notebooks executed.

## Automated tests

```sh
uv run --frozen pytest -q -p no:cacheprovider
```

With the [disposable PostgreSQL integration setup](application_operations.md) enabled, **68 tests passed**. The PostgreSQL tests checked role grants, read-only transactions, the timeout and row cap, failure visibility, and role access after a successful rebuild. They also forced a late foreign-key error and verified source rollback. A separate check stopped at the committed source-load boundary to model an interrupted refresh and verified that application reads were blocked until a successful rerun. In a full-data trial, stopping the earlier loader before source commit preserved the previously ready snapshot.

## Assistant evaluation

The final live OpenAI sample compared values against deterministic PostgreSQL queries. It passed six [reference questions](../app/evaluation.py) and four new questions. These covered distinct July delivered orders with a seller in São Paulo, monthly delivered revenue from April through June, the average recorded review for late delivered 2018 orders, and March delivered orders filtered by a customer's latest São Paulo location. A request for shipment tracking numbers was declined because the marts do not contain them.

An earlier monthly query was rejected when the model generated a PostgreSQL BETWEEN expression. The validator now recognizes PostgreSQL's parsed BETWEEN and NOT BETWEEN forms, with regression tests. This sample measures these questions only. UI tests use mocked model responses.

## Power BI

A working Power BI Project refreshed from PostgreSQL as the analytics reader. Its [DAX and SQL reconciliation](../dashboard/powerbi_model_notes.md#model-and-reconciliation) matched 37 values, including table counts, executive KPIs, representative visual data, and slicer behavior. All four pages rendered in Desktop and were captured as [current exports](../dashboard/exports/current/).
