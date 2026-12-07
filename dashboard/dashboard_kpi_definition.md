# Dashboard KPI definitions

The report uses the tested dbt facts and dimensions. See the [warehouse metric policy](../docs/metric_modeling_rules.md) for source semantics.

| Measure | Definition |
| --- | --- |
| Delivered Orders | Count delivered rows in `fact_orders`. In a selected product category, count distinct delivered orders represented by `fact_sales`. |
| Delivered Revenue | Sum freight-inclusive order revenue for delivered orders. In a selected category, sum freight-inclusive delivered item revenue for that category. |
| Average Order Value | Divide delivered order revenue by delivered order count at order grain. |
| Avg Review Score | Average each qualifying delivered order's latest recorded review. A category filter uses distinct qualifying order IDs. |
| Late Delivery Rate | Average the delivered orders' late flag. Orders with unknown timing have a null flag and are excluded. A category filter uses distinct qualifying order IDs. |
| Orders Count | Count all orders at order grain for delivery distribution charts. |
| Category Revenue and Category Orders | Sum delivered item revenue and count distinct delivered order IDs by category. |
| Total Customers and Avg Revenue per Customer | Count stable customer IDs. Average RFM monetary value among customers with at least one delivered order for the revenue metric. |
