# Power BI warehouse report

Open [OlistWarehouseProject.pbip](powerbi/OlistWarehouseProject.pbip) in Power BI Desktop. It retains the executive, product, delivery, and customer segmentation pages from the historical report. [Current exports](exports/current/) show the four refreshed pages. The original PBIX and PNGs at the root of [exports](exports/) remain historical CSV-based artifacts.

## Refresh

1. Start the project database and run the Prefect flow. Confirm the warehouse is ready before refreshing Power BI.
2. Open the project and select **Home → Transform data → Edit parameters** if the defaults differ from your setup. Set **WarehouseServer** to the PostgreSQL address and port, and **WarehouseDatabase** to the project database. The defaults are `127.0.0.1:5432` and `ai_analytics_ecommerce`.
3. Select **Refresh**. Choose **Database** authentication with user `olist_analytics` and your local `ANALYTICS_DB_PASSWORD`. The project definition carries no credentials or imported data cache. An unencrypted connection is appropriate only for a trusted loopback deployment, such as the disposable verification database.
4. Confirm the imported results before distributing or exporting the report. Power BI reads the marts directly, so check readiness before each refresh.

## Model and reconciliation

The project imports the six PostgreSQL marts. Date and stable-customer keys filter both facts through one-to-many, single-direction relationships. Product and seller dimensions filter the item fact. Order and item facts have no direct relationship. Delivery charts use order-grain rows. Category review measures transfer the distinct qualifying order IDs from the item fact to the order fact.

The overview's category slicer switches revenue and order counts to delivered category measures and filters reviews and lateness to matching orders. Product visuals use freight-inclusive item revenue. The category revenue-share donut shows each category's share within the displayed top ten. Segmentation uses the warehouse RFM data. See [dashboard KPIs](dashboard_kpi_definition.md).

Power BI Desktop refreshed a working copy from the full disposable PostgreSQL warehouse with the analytics role. [Reconciliation DAX](powerbi/reconcile.dax) and [reference SQL](powerbi/reconcile.sql) matched 37 values across nine groups. The checks cover all six table counts, executive KPIs, monthly revenues, category revenues and reviews, delivery outcomes, customer segments, and representative category, year, and state slicers. Average order value is compared at the Power BI fixed decimal precision of four places.

| Delivered-order KPI | Verified value |
| --- | --- |
| Orders | 96,478 |
| Revenue including freight | 15,419,773.75 |
| Average order value | 159.8268 |
| Late delivery rate with known timing | 6.773090% |
| Average recorded review score | 4.15590826 |
