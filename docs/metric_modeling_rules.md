# Metric modeling rules

Use the dbt marts for analytical calculations. Filter to delivered orders for the primary revenue KPIs. Keep all statuses in the facts so operational analyses can deliberately use other populations.

| Metric | Grain and policy |
|---|---|
| Order count and AOV | Use fact_orders, one row per order. For delivered AOV, average order_revenue among delivered orders. |
| Item and category revenue | Use fact_sales, one row per order item. Revenue is item price plus freight. Filter is_delivered = 1 for the primary revenue view. |
| Order revenue | Sum item revenue by order. Orders without items contribute zero. An order with multiple items is still one observation for order-level KPIs. |
| Freight | Sum fact_sales.freight_value. Freight is already included in revenue. |
| Payments | Sum actual payment records by order. Missing payment records yield a null total. An observed zero remains zero. Payment totals are separate from item revenue and are not assumed to match it. |
| Reviews | Use the latest scored review per order, ordered by answer timestamp, creation timestamp, then review ID. Missing scores remain null. |
| Delivery | Compare calendar dates for delivered orders. Positive delay means late. Same-day delivery counts as on time. Missing comparison dates yield unknown and null lateness. Non-delivered orders have null delay and lateness. Among delivered orders, average is_late_delivery to measure the late rate for known outcomes. |
| Customer location | Take the location associated with the latest purchase for each stable customer ID. Order ID and source customer ID break ties. For customers without purchases, use the first source customer ID in key order. |
| RFM | Score delivered purchases only. Recency uses the latest purchase date across the snapshot as the reference. Frequency counts delivered orders and monetary sums their revenue. |

See dbt/models/marts/fact_orders.sql, fact_sales.sql, dim_customers.sql, and dbt/tests/ for SQL and reconciliation.
