# Local warehouse and assistant operations

Use a dedicated PostgreSQL database. The bootstrap administrator creates service roles and assigns project tables to the warehouse writer. Keep the administrator password out of the application and ETL environments. The writer owns source and mart relations. The analytics login can read the six dbt marts and the refresh-status row. The bootstrap removes default PUBLIC grants and the legacy reader's direct database, schema, and table access in this database. Catalog visibility remains available.

## Bootstrap an existing deployment

Run the bootstrap from the repository root with administrator access to the dedicated project database. Wait for any active refresh to finish first. The script sets the two service-role passwords from the environment and marks the warehouse `waiting`. After it succeeds, run the ETL flow to rebuild the marts and restore reader access.

### Existing Docker Compose volume

Use the same Compose project and volume as the existing deployment. Set `DB_NAME`, `WAREHOUSE_DB_PASSWORD`, and `ANALYTICS_DB_PASSWORD` in the project's `.env`. Use the existing administrator password for the database. Changing `POSTGRES_PASSWORD` in Compose does not change the password stored in an existing PostgreSQL volume.

```sh
docker compose up -d --wait db
docker compose exec -T db psql -U postgres -d ai_analytics_ecommerce -f /opt/olist-db/bootstrap_roles.sql
```

Replace `ai_analytics_ecommerce` with your configured database name if it differs. The PostgreSQL image runs its initialization script automatically only when the volume is first created. The command above applies it to the existing database while preserving the volume.

After bootstrap succeeds, refresh the warehouse and pick up the current analytics credentials in the app container.

```sh
docker compose run --build --rm etl
docker compose up --build -d assistant
```

### Existing PostgreSQL installation

Set `WAREHOUSE_DB_PASSWORD` and `ANALYTICS_DB_PASSWORD` in the shell environment that launches `psql`. The bootstrap reads these variables from that environment. `psql` does not load the repository's `.env` file. Set the same service passwords and connection settings in `.env` for the ETL and assistant.

```sh
psql -h 127.0.0.1 -p 5432 -U postgres -d ai_analytics_ecommerce -f db/bootstrap_roles.sql
```

Substitute your server address, port, administrator login, and project database as needed. Authenticate as that administrator using your PostgreSQL setup. After bootstrap succeeds, run `uv run --frozen python main_etl.py`.

## Refresh and query the warehouse

Run the Prefect flow to publish a refresh. The source replacement transaction marks the warehouse building. When dbt and its tests succeed, the flow marks it ready. A failed build marks it failed. A process interruption after source commit can leave building in place. Rerun the flow to recover. The assistant and Python reporting check readiness in a PostgreSQL read-only transaction. Parallel orchestrated refreshes are rejected with a PostgreSQL advisory lock.

The dbt models publish separately. Avoid running dbt directly against a warehouse serving consumers. For development, use a separate target. A manual dbt command does not manage refresh status or acquire the orchestration lock.

Queries are generated on demand and limited to one supported PostgreSQL SELECT against the marts. Query execution has a five-second statement timeout and returns at most 1,000 rows, with truncation surfaced. Opt in to a summary to send a small preview of returned rows to OpenAI. The six example questions and deterministic SQL live in app/evaluation.py. Use them to compare generated query results on your own warehouse.

Integration tests are opt-in outside CI. Start a fresh disposable project database with a name beginning olist_test_, set DB_HOST to 127.0.0.1, configure the two service passwords, and set OLIST_TEST_POSTGRES=1 before running uv run pytest. These tests replace the snapshot in that disposable database.
