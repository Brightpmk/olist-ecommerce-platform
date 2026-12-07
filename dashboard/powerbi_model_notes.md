# Power BI compatibility and migration

The checked-in PBIX and PNGs are historical exports. A copy of the PBIX opened in Power BI Desktop. Inspection of its local Analysis Services model found seven imported tables backed by missing local CSV files: customer_rfm_summary, dim_date_clean, dim_products, fact_sales, kpi_monthly_summary, dim_customers, and dim_sellers. Refreshing the sales partition in that copy failed because its legacy source could not be found. The checked-in report was preserved.

## Reconnect a working copy

1. Run the Prefect refresh and confirm the warehouse is ready. Add a PostgreSQL import connection using the olist_analytics role. Import public.fact_orders, public.fact_sales, public.dim_date, public.dim_customers, public.dim_products, and public.dim_sellers.
2. Replace dim_date_clean with dim_date. Use dim_date[date] as the date key, one row per date. Derive a year-month display label from it and sort the label chronologically. Replace kpi_monthly_summary visuals with measures over the date dimension and order fact.
3. Replace customer_rfm_summary with dim_customers. Use customer_unique_id, rfm_segment, and monetary. Frequency counts delivered orders. Use frequency = 1 for one-time customers and frequency > 1 for repeat customers. Keep frequency = 0 customers separate if displayed.
4. Create one-to-many, single-direction relationships from dim_date[date] and dim_customers[customer_unique_id] to both facts on order_date and customer_unique_id, respectively. Connect dim_products[product_id] and dim_sellers[seller_id] to fact_sales. Remove the legacy date_key and customer_id joins. Keep the facts separate.
5. Move order KPIs, review score, delivery status and delay visuals to fact_orders. Rebuild any delay buckets from delivery_status and delivery_delay_days. Retain product category revenue and distinct order counts on fact_sales. For review scores by category, filter the order fact by the distinct matching item order IDs using TREATAS. A plain average at item grain overweights multi-item orders.
6. Rebind all four report pages, refresh the copy, and compare with the reference SQL in app/evaluation.py and the reporting outputs. Check matrix totals, date and customer slicers, unknown delivery timing, and the customer segmentation page before replacing the historical artifact.

The migration and visual rebind have not been completed. Existing CSV partition and relationship findings were verified in Desktop. The proposed PostgreSQL-backed Power BI report and its DAX output remain unverified.
