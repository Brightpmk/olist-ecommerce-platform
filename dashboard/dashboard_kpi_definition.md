# KPI definitions for the PostgreSQL-backed Power BI model

These calculations apply to the current dbt marts. See powerbi_model_notes.md for the historical PBIX and migration status.

| KPI | Measure |
|---|---|
| Delivered orders | CALCULATE(COUNTROWS(fact_orders), fact_orders[is_delivered] = 1) |
| Delivered revenue | CALCULATE(SUM(fact_orders[order_revenue]), fact_orders[is_delivered] = 1) |
| Average delivered order value | DIVIDE([Delivered Revenue], [Delivered Orders]) |
| Delivered category revenue | CALCULATE(SUM(fact_sales[revenue]), fact_sales[is_delivered] = 1) |
| Delivered category orders | CALCULATE(DISTINCTCOUNT(fact_sales[order_id]), fact_sales[is_delivered] = 1) |
| Average review score | CALCULATE(AVERAGE(fact_orders[review_score]), fact_orders[is_delivered] = 1) |
| Late delivery rate | CALCULATE(AVERAGE(fact_orders[is_late_delivery]), fact_orders[is_delivered] = 1), formatted as a percentage |
| Revenue growth | Use PREVIOUSMONTH(dim_date[date]) for the previous month and DIVIDE(current revenue - previous revenue, previous revenue). |

Order and item revenue include freight. The late rate excludes unknown delivery timing. A blank review score is distinct from a low score. Payment totals on fact_orders preserve missing records as blank and measure payments separately from sales revenue.
