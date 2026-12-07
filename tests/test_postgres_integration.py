import os
from pathlib import Path
import shutil

import pandas as pd
import pytest
from sqlalchemy import create_engine, text
from sqlalchemy.exc import DBAPIError
import yaml

from app import db
from app.config import Config
from app.evaluation import EXAMPLES
from app.schema import SCHEMA_TABLES
from etl.extract import SOURCE_COLUMNS, extract_all
from etl.load import load_to_postgres
from etl.transform import transform
import main_etl


pytestmark = pytest.mark.skipif(
    os.environ.get("OLIST_TEST_POSTGRES") != "1",
    reason="requires an explicitly enabled disposable Olist database",
)


@pytest.fixture(scope="module")
def warehouse(tmp_path_factory):
    assert Config.DB_HOST in {"127.0.0.1", "localhost"}
    assert Config.DB_NAME.startswith("olist_test_")
    project = tmp_path_factory.mktemp("warehouse")
    raw_dir = project / "raw"
    raw_dir.mkdir()
    (project / "config").mkdir()
    root = Path(main_etl.__file__).parent
    shutil.copytree(root / "dbt", project / "dbt",
                    ignore=shutil.ignore_patterns("target", "logs", ".user.yml"))
    tables = {table: f"{table}.csv" for table in SOURCE_COLUMNS}
    config = {"paths": {"raw_dir": "raw", "quality_report_path": "quality.json"}, "tables": tables}
    (project / "config/config.yaml").write_text(yaml.safe_dump(config), encoding="utf-8")

    fixtures = {
        "customers": [{"customer_id": "c1", "customer_unique_id": "person"}],
        "orders": [
            {"order_id": f"o{index}", "customer_id": "c1", "order_status": "delivered",
             "order_purchase_timestamp": f"2018-01-0{index} 10:00:00"}
            for index in (1, 2, 3)
        ],
        "order_items": [
            {"order_id": "o1", "order_item_id": 1, "product_id": "product", "seller_id": "seller",
             "price": "10.00", "freight_value": "2.00"}
        ],
        "order_payments": [{"order_id": "o1", "payment_sequential": 1,
                            "payment_type": "voucher", "payment_value": "12.00"}],
        "order_reviews": [{"review_id": "review", "order_id": "o1", "review_score": 4}],
        "products": [{"product_id": "product", "product_category_name": "livros"}],
        "sellers": [{"seller_id": "seller"}],
        "category_translation": [
            {"product_category_name": "livros", "product_category_name_english": "books"}
        ],
    }
    for table, records in fixtures.items():
        pd.DataFrame(records, columns=SOURCE_COLUMNS[table]).to_csv(raw_dir / tables[table], index=False)

    writer = create_engine(Config.warehouse_url(), hide_parameters=True)
    analytics = create_engine(Config.analytics_url(), hide_parameters=True)
    with pytest.MonkeyPatch.context() as patch:
        patch.setattr(main_etl, "ROOT", project)
        patch.setattr(db, "_engine", analytics)
        patch.setenv("PREFECT_HOME", str(project / "prefect"))
        patch.setenv("PREFECT_SERVER_ANALYTICS_ENABLED", "false")
        patch.setenv("DBT_SEND_ANONYMOUS_USAGE_STATS", "false")
        main_etl.olist_etl_flow()
        try:
            yield writer, analytics, project
        finally:
            analytics.dispose()
            writer.dispose()


def test_role_access_and_schema_contract(warehouse):
    _, analytics, _ = warehouse
    with analytics.connect() as connection:
        assert connection.scalar(text("SELECT current_user")) == "olist_analytics"
        assert connection.scalar(text("SHOW transaction_read_only")) == "on"
        postgres_role = connection.execute(text("""
            SELECT rolsuper, rolcreatedb, rolcreaterole, rolinherit, rolbypassrls
            FROM pg_catalog.pg_roles WHERE rolname = current_user
        """)).one()
        assert tuple(postgres_role) == (False, False, False, False, False)
        assert connection.scalar(text("""
            SELECT count(*) FROM pg_catalog.pg_auth_members
            WHERE member = (SELECT oid FROM pg_catalog.pg_roles WHERE rolname = current_user)
        """)) == 0
        assert not connection.scalar(text("""
            SELECT has_database_privilege(current_user, current_database(), 'CREATE, TEMP')
        """))
        assert not connection.scalar(text("SELECT has_schema_privilege('public', 'CREATE')"))
        assert not connection.scalar(text("SELECT has_schema_privilege('staging', 'USAGE')"))
        visible = connection.execute(text("""
            SELECT table_name, column_name
            FROM information_schema.columns
            WHERE table_schema = 'public'
        """)).all()
        columns = {}
        for table, column in visible:
            columns.setdefault(table, set()).add(column)
        assert columns.pop("warehouse_refresh") == {"singleton", "state", "updated_at"}
        assert columns == {table: set(fields) for table, fields in SCHEMA_TABLES.items()}

    # Use direct SQL and a read-write transaction to test grants independently of app checks.
    for sql in (
        "SELECT order_id FROM public.orders",
        "SELECT order_id FROM staging.stg_orders",
        "UPDATE public.fact_orders SET is_delivered = 0",
        "CREATE TABLE public.integration_check (id integer)",
        "CREATE TEMP TABLE integration_check (id integer)",
        "SET ROLE olist_warehouse",
    ):
        with pytest.raises(DBAPIError) as blocked, analytics.begin() as connection:
            connection.execute(text("SET TRANSACTION READ WRITE"))
            connection.execute(text(sql))
        assert blocked.value.orig.pgcode == "42501"


def test_execution_limits_and_actual_results(warehouse):
    writer, analytics, _ = warehouse
    frame, truncated = db.run_select_query("SELECT order_id FROM fact_orders ORDER BY order_id LIMIT 10000", max_rows=2)
    assert frame["order_id"].tolist() == ["o1", "o2"]
    assert truncated
    empty, truncated = db.run_select_query("SELECT order_id FROM fact_orders WHERE 1 = 0")
    assert empty.empty and not truncated

    amounts, _ = db.run_select_query(EXAMPLES[0].reference_sql)
    assert amounts.iloc[0, 0] == 12
    payments, _ = db.run_select_query(EXAMPLES[4].reference_sql)
    assert payments.iloc[0, 0] == 2

    with analytics.begin() as connection:
        db.open_read_snapshot(connection)
        assert connection.scalar(text("SHOW transaction_read_only")) == "on"

    with pytest.raises(DBAPIError) as read_only, writer.begin() as connection:
        db.open_read_snapshot(connection)
        connection.execute(text("UPDATE public.fact_orders SET is_delivered = 0"))
    assert read_only.value.orig.pgcode == "25006"

    with writer.begin() as connection:
        connection.execute(text("LOCK TABLE public.fact_orders IN ACCESS EXCLUSIVE MODE"))
        with pytest.raises(DBAPIError) as timed_out:
            db.run_select_query("SELECT order_id FROM fact_orders", statement_timeout_ms=100)
        assert timed_out.value.orig.pgcode == "57014"


def test_failed_refresh_blocks_consumers_and_success_restores_grants(warehouse):
    writer, _, project = warehouse
    bad_test = project / "dbt/tests/intentional_failure.sql"
    bad_test.write_text("select order_id from {{ ref('fact_orders') }} limit 1", encoding="utf-8")
    try:
        with pytest.raises(RuntimeError, match="Source snapshot committed"):
            main_etl.olist_etl_flow()
        with writer.connect() as connection:
            assert db.warehouse_status(connection) == "failed"
            assert connection.scalar(text("SELECT COUNT(*) FROM public.orders")) == 3
        with pytest.raises(db.WarehouseNotReady):
            db.run_select_query("SELECT order_id FROM fact_orders")
    finally:
        bad_test.unlink()

    main_etl.olist_etl_flow()
    frame, _ = db.run_select_query("SELECT order_id FROM fact_orders")
    assert len(frame) == 3


def test_source_rollback_and_interrupted_refresh_boundary(warehouse):
    writer, analytics, project = warehouse
    config = yaml.safe_load((project / "config/config.yaml").read_text(encoding="utf-8"))
    snapshot = transform(extract_all(project / "raw", config["tables"]))
    snapshot["customers"]["customer_city"] = "replacement"
    bad_reviews = snapshot["order_reviews"].assign(order_id="missing")

    # Force a database failure after the previous source rows have been cleared.
    with pytest.raises(pd.errors.DatabaseError) as load_error:
        load_to_postgres(Config.warehouse_url(), {**snapshot, "order_reviews": bad_reviews})
    assert load_error.value.__cause__.orig.pgcode == "23503"
    with writer.connect() as connection:
        assert connection.scalar(text("SELECT customer_city FROM public.customers")) is None
        assert connection.scalar(text("SELECT order_id FROM public.order_reviews")) == "o1"
    with analytics.connect() as connection:
        assert db.warehouse_status(connection) == "ready"

    # Stop at the source-commit boundary to represent an interruption before dbt.
    load_to_postgres(Config.warehouse_url(), snapshot)
    with writer.connect() as connection:
        assert connection.scalar(text("SELECT customer_city FROM public.customers")) == "replacement"
    with analytics.connect() as connection:
        assert db.warehouse_status(connection) == "building"
    with pytest.raises(db.WarehouseNotReady):
        db.run_select_query("SELECT order_id FROM fact_orders")

    main_etl.olist_etl_flow()
    frame, _ = db.run_select_query("SELECT order_id FROM fact_orders")
    assert len(frame) == 3
