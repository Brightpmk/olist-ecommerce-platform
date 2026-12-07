# Snapshot data quality

The pipeline expects the eight Olist CSVs listed in config/config.yaml. etl/extract.py checks that each required file contains data rows and has the expected columns. IDs and source text are read as strings before conversion. etl/transform.py trims structured values, converts supported dates and numbers, rejects malformed nonblank values, and collapses identical rows after normalization.

etl/validate.py rejects conflicting rows at the declared source keys. It checks required values, source relationships, order statuses, review score bounds, and nonnegative amounts. Blank optional dates, unscored reviews, and absent product attributes are allowed. A present payment row requires an amount. An order with no payment records is allowed and gets a null total in the order fact.

The JSON report at data/processed/data_quality_report.json records raw counts, cleaned counts, rows removed, and cleaned null counts per source. The report describes the prepared snapshot and can exist even if loading or dbt fails.

Source replacement truncates all eight source tables together and inserts parent rows before child rows. PostgreSQL commits the replacement and its readiness update in one transaction. The truncate has exclusive source-table locks and does not cascade to unlisted tables. A failure during insertion rolls back the replacement. The loader preserves existing source schemas and leaves retired tables in place. dbt builds and tests the marts after source commit. Models publish separately. After correcting a failed build, rerun the Prefect flow so consumers see the new readiness status. See [local warehouse operations](application_operations.md).

The dbt generic and singular tests cover required fields, model and source grains, relationships, and item, order, and payment reconciliation. See dbt/models/marts/schema.yml and dbt/tests/.
