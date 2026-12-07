import pytest

from app.validator import InvalidQuery, validate_sql


@pytest.mark.parametrize("sql", [
    "SELECT order_id FROM fact_orders;",
    'SELECT * FROM "public"."fact_orders"',
    "SELECT * FROM fact_orders WHERE order_id = 'contains;a semicolon'",
    "SELECT * FROM fact_orders /* trailing comment */",
    "WITH x AS (SELECT * FROM fact_orders) SELECT * FROM x",
    "SELECT * FROM fact_orders WHERE order_id IN (SELECT order_id FROM fact_sales)",
    "SELECT COUNT(*), ROUND(AVG(is_late_delivery) * 100, 2) FROM public.fact_orders",
    "SELECT EXTRACT(MONTH FROM order_date) FROM fact_orders",
    "SELECT order_id FROM fact_orders WHERE order_date BETWEEN DATE '2018-04-01' AND DATE '2018-06-30'",
    "SELECT order_id FROM fact_orders WHERE order_date NOT BETWEEN DATE '2018-04-01' AND DATE '2018-06-30'",
])
def test_read_only_analytics_sql(sql):
    assert "public.fact_orders" in validate_sql(sql)


@pytest.mark.parametrize("sql", [
    "",
    "SELECT",
    "SELECT 1",
    "SELECT * FROM fact_orders; SELECT * FROM dim_date",
    "DELETE FROM fact_orders",
    "WITH changed AS (UPDATE fact_orders SET is_delivered = 0 RETURNING *) SELECT * FROM changed",
    "SELECT * INTO copied FROM fact_orders",
    "SELECT * FROM fact_orders FOR UPDATE",
    "SELECT * FROM staging.fact_orders",
    "SELECT * FROM warehouse.public.fact_orders",
    "SELECT * FROM fact_orders, public.orders",
    "SELECT * FROM fact_orders WHERE order_id IN (SELECT order_id FROM orders)",
    "SELECT * FROM pg_catalog.pg_tables",
    "SELECT * FROM fact_orders TABLESAMPLE SYSTEM (1)",
    "SELECT public.sum(order_revenue) FROM fact_orders",
    "SELECT current_user FROM fact_orders",
    "SELECT * FROM fact_orders WHERE order_id = $1",
    "SELECT * FROM fact_orders, (WITH orders AS (SELECT * FROM fact_orders) SELECT * FROM orders) x, orders",
    "WITH RECURSIVE x AS (SELECT * FROM fact_orders) SELECT * FROM x",
])
def test_sql_outside_analytics_grammar_is_rejected(sql):
    with pytest.raises(InvalidQuery):
        validate_sql(sql)
