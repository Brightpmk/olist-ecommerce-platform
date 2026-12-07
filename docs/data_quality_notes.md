# Snapshot data quality

The pipeline expects the eight Olist CSVs listed in config/config.yaml. etl/extract.py checks that each required file contains data rows and has the expected columns. IDs and source text are read as strings before conversion. etl/transform.py trims structured values, converts supported dates and numbers, rejects malformed nonblank values, and collapses identical rows after normalization.

etl/validate.py rejects conflicting rows at the declared source keys. It checks required values, source relationships, order statuses, review score bounds, and nonnegative amounts. Blank optional dates, unscored reviews, and absent product attributes are allowed. A present payment row requires an amount. An order with no payment records is allowed and gets a null total in the order fact.

The JSON report at data/processed/data_quality_report.json records raw counts, cleaned counts, rows removed, and cleaned null counts per source. The report describes the prepared snapshot and can exist even if loading or dbt fails.

Source table initialization and replacement share one PostgreSQL transaction. The loader preserves existing source schemas and leaves any retired tables from earlier versions in place. dbt builds and tests the marts after source commit. A failed dbt build can leave marts at different refresh states. After correcting the failure, rebuild with `uv run --env-file .env dbt build --project-dir dbt --profiles-dir dbt` using the same database environment as the loader.

The dbt generic and singular tests cover required fields, model and source grains, relationships, and item, order, and payment reconciliation. See dbt/models/marts/schema.yml and dbt/tests/.
