# Local warehouse and assistant operations

Use a dedicated PostgreSQL database. The bootstrap administrator creates service roles and assigns project tables to the warehouse writer. Keep the administrator password out of the application and ETL environments. The writer owns source and mart relations. The analytics login can read the six dbt marts and the refresh-status row. The bootstrap removes default PUBLIC grants and the legacy reader's direct database, schema, and table access in this database. Catalog visibility remains available.

Run the Prefect flow to publish a refresh. The source replacement transaction marks the warehouse building. When dbt and its tests succeed, the flow marks it ready. A failed build marks it failed. A process interruption after source commit can leave building in place. Rerun the flow to recover. The assistant and Python reporting check readiness in a PostgreSQL read-only transaction. Parallel orchestrated refreshes are rejected with a PostgreSQL advisory lock.

The dbt models publish separately. Avoid running dbt directly against a warehouse serving consumers. For development, use a separate target. A manual dbt command does not manage refresh status or acquire the orchestration lock.

Queries are generated on demand and limited to one supported PostgreSQL SELECT against the marts. Query execution has a five-second statement timeout and returns at most 1,000 rows, with truncation surfaced. Opt in to a summary to send a small preview of returned rows to OpenAI. The six example questions and deterministic SQL live in app/evaluation.py. Use them to compare generated query results on your own warehouse.

Integration tests are opt-in outside CI. Start a fresh disposable project database with a name beginning olist_test_, set DB_HOST to 127.0.0.1, configure the two service passwords, and set OLIST_TEST_POSTGRES=1 before running uv run pytest. These tests replace the snapshot in that disposable database.
