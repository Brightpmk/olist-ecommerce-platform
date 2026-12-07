from app.schema import SCHEMA_RELATIONSHIPS, SCHEMA_TABLES


def build_sql_generation_prompt() -> str:
    tables = "\n".join(
        f"public.{table}({', '.join(columns)})" for table, columns in SCHEMA_TABLES.items()
    )
    relationships = "\n".join(f"- {relationship}" for relationship in SCHEMA_RELATIONSHIPS)
    return f"""Translate a business question into one PostgreSQL SELECT against these marts.

Allowed tables and columns:
{tables}

Relationships:
{relationships}

Metric rules:
- fact_orders has one row per order. fact_sales has one row per order item. Avoid repeating
  order-level revenue, payment, delivery or review values in an item-grain aggregation.
- Use is_delivered = 1 for default sales KPIs. order_revenue (orders) and revenue (items)
  include freight. price excludes freight. Use order_date for purchase-date trends.
- order_total_payment_value is null when there are no payments. Keep it separate from
  sales revenue. payment_type_nunique counts types per order. Type names are unavailable.
- For late delivery rate, filter delivered orders and average is_late_delivery. A null
  value means the outcome is unknown. review_score is the latest scored review per order.
- Count distinct customer_unique_id for people. dim_customers contains one row per person
  and supplies customer location and RFM segments. Use English category names.

Output a JSON object with exactly one key, sql. Use a SQL string for a supported question.
Use {{"sql": null}} when the question can't be answered from these marts or would need a
write or unavailable detail. Avoid guessing fields, metrics, filters, or business meaning.
Use ordinary SELECT expressions, nonrecursive CTEs, joins, casts and common aggregates.
Avoid functions other than abs, avg, ceil, count, date_part, date_trunc, dense_rank,
extract, floor, lag, lead, length, lower, max, min, rank, round, row_number, sum, to_char,
trim and upper. Return one aggregate row for a total, count, or rate unless the question
asks for a breakdown. A date filter never implies grouping. For a requested monthly
breakdown, return the period as date_trunc('month', order_date)::date and order by it.
Use unique output column names. Return JSON only."""
