from typing import NamedTuple


class Example(NamedTuple):
    question: str
    reference_sql: str


EXAMPLES = (
    Example(
        "What was the total revenue including freight for orders purchased in 2018 and delivered?",
        """
        SELECT SUM(order_revenue) AS delivered_revenue
        FROM public.fact_orders
        WHERE is_delivered = 1
          AND order_date >= DATE '2018-01-01' AND order_date < DATE '2019-01-01'
        """,
    ),
    Example(
        "Show monthly delivered revenue including freight by purchase month in 2018.",
        """
        SELECT DATE_TRUNC('month', order_date)::date AS purchase_month,
               SUM(order_revenue) AS delivered_revenue
        FROM public.fact_orders
        WHERE is_delivered = 1
          AND order_date >= DATE '2018-01-01' AND order_date < DATE '2019-01-01'
        GROUP BY 1
        ORDER BY 1
        """,
    ),
    Example(
        "Which five English product categories had the highest delivered revenue including freight?",
        """
        SELECT p.product_category_name_english AS category, SUM(s.revenue) AS delivered_revenue
        FROM public.fact_sales AS s
        JOIN public.dim_products AS p ON s.product_id = p.product_id
        WHERE s.is_delivered = 1
        GROUP BY 1
        ORDER BY 2 DESC, 1
        LIMIT 5
        """,
    ),
    Example(
        "What percentage of delivered orders with known timing were late? Round to two decimals.",
        """
        SELECT ROUND(AVG(is_late_delivery) * 100, 2) AS late_delivery_pct
        FROM public.fact_orders
        WHERE is_delivered = 1 AND is_late_delivery IS NOT NULL
        """,
    ),
    Example(
        "How many delivered orders had no recorded payment total?",
        """
        SELECT COUNT(*) AS orders_with_missing_payment
        FROM public.fact_orders
        WHERE is_delivered = 1 AND order_total_payment_value IS NULL
        """,
    ),
    Example(
        "How many distinct customers had a delivered order purchased in 2018?",
        """
        SELECT COUNT(DISTINCT customer_unique_id) AS delivered_customers
        FROM public.fact_orders
        WHERE is_delivered = 1
          AND order_date >= DATE '2018-01-01' AND order_date < DATE '2019-01-01'
        """,
    ),
)

UNSUPPORTED_QUESTION = "Which payment type was the most common across all orders?"
