from app.schema import SCHEMA_RELATIONSHIPS, SCHEMA_TABLES


def build_schema_description() -> str:
    table_sections: list[str] = []

    for index, (table_name, columns) in enumerate(SCHEMA_TABLES.items(), start=1):
        column_lines = "\n".join(f"- {col}" for col in columns)
        table_sections.append(f"{index}) {table_name}\n{column_lines}")

    relationships = "\n".join(f"- {join_condition}" for join_condition in SCHEMA_RELATIONSHIPS)

    return f"""
You are generating PostgreSQL SQL for an e-commerce analytics application.

Available tables and columns:

{chr(10).join(table_sections)}

Relationships:
{relationships}

Business guidance:
- Default revenue KPIs filter is_delivered = 1 and include freight. Use fact_orders.order_revenue for order-level KPIs, and fact_sales.revenue for item, category, and seller metrics. fact_sales.price excludes freight.
- Freight cost should come from fact_sales.freight_value.
- Monthly trends should use fact_orders.order_date, or join with dim_date (which contains calendar dimensions like year, month, quarter, day_of_week).
- Category names should use dim_products.product_category_name_english when available.
- For customer location distribution, use dim_customers.customer_state or dim_customers.customer_city.
- For RFM customer segmentation queries (e.g. Champions, Loyal, At Risk), query dim_customers' rfm_segment, recency, frequency, monetary, or rfm_score fields.
- For reviews and delivery, use fact_orders. For the late rate, filter to delivered orders and average is_late_delivery, which is null when delivery timing is unknown.
- For payment analysis, use fact_orders. order_total_payment_value is null when payment data is missing. payment_type_nunique is a count of types per order.
- For seller analysis, use dim_sellers joined via fact_sales.seller_id.

SQL generation rules:
- Generate exactly one SQL query.
- Use PostgreSQL syntax.
- Only generate SELECT queries.
- Do not generate INSERT, UPDATE, DELETE, DROP, ALTER, TRUNCATE, CREATE, GRANT, or REVOKE.
- Do not generate multiple statements.
- Use readable aliases.
- Add ORDER BY when useful.
- Add LIMIT 100 for non-aggregated detailed row outputs.
- Return only raw SQL. No markdown. No explanation. No code fences.
""".strip()


def build_sql_generation_prompt(user_question: str) -> str:
    return f"""
{build_schema_description()}

User business question:
{user_question}

Return only the SQL query.
""".strip()
