WITH kpis AS (
  SELECT count(*) AS orders,
         sum(order_revenue) AS revenue,
         round(avg(order_revenue), 4) AS aov,
         avg(is_late_delivery) AS late_rate,
         avg(review_score) AS review_score
  FROM public.fact_orders
  WHERE is_delivered=1
),
selected_categories AS (
  SELECT s.order_id, p.product_category_name_english AS category, s.revenue
  FROM public.fact_sales s JOIN public.dim_products p USING (product_id)
  WHERE s.is_delivered=1
    AND p.product_category_name_english IN ('bed_bath_table', 'health_beauty', 'furniture_decor')
),
category_orders AS (
  SELECT DISTINCT category, order_id FROM selected_categories
)
SELECT 'kpi' AS test_case, items.label, items.value
FROM kpis
CROSS JOIN LATERAL (VALUES ('orders', orders::numeric), ('revenue', revenue), ('aov', aov),
                          ('late_rate', late_rate), ('review_score', review_score)) AS items(label,value)
UNION ALL SELECT 'rows', 'orders', count(*) FROM public.fact_orders
UNION ALL SELECT 'rows', 'items', count(*) FROM public.fact_sales
UNION ALL SELECT 'rows', 'customers', count(*) FROM public.dim_customers
UNION ALL SELECT 'rows', 'products', count(*) FROM public.dim_products
UNION ALL SELECT 'rows', 'sellers', count(*) FROM public.dim_sellers
UNION ALL SELECT 'rows', 'dates', count(*) FROM public.dim_date
UNION ALL SELECT 'monthly_revenue', to_char(order_date,'YYYY-MM'), sum(order_revenue)
  FROM public.fact_orders WHERE is_delivered=1 AND order_date >= DATE '2018-04-01'
    AND order_date < DATE '2018-07-01' GROUP BY 2
UNION ALL SELECT 'category_revenue', category, sum(revenue) FROM selected_categories GROUP BY category
UNION ALL SELECT 'category_review', c.category, avg(o.review_score)
  FROM category_orders c JOIN public.fact_orders o USING (order_id) GROUP BY c.category
UNION ALL SELECT 'delivery', delivery_status, count(*) FROM public.fact_orders GROUP BY delivery_status
UNION ALL SELECT 'segment', rfm_segment, count(*) FROM public.dim_customers GROUP BY rfm_segment
UNION ALL SELECT 'category_slicer', 'revenue', sum(revenue)
  FROM selected_categories WHERE category='health_beauty'
UNION ALL SELECT 'category_slicer', 'orders', count(*)
  FROM category_orders WHERE category='health_beauty'
UNION ALL SELECT 'category_slicer', 'late_rate', avg(o.is_late_delivery)
  FROM category_orders c JOIN public.fact_orders o USING (order_id) WHERE c.category='health_beauty'
UNION ALL SELECT 'category_slicer', 'review_score', avg(o.review_score)
  FROM category_orders c JOIN public.fact_orders o USING (order_id) WHERE c.category='health_beauty'
UNION ALL SELECT 'year_state_slicer', 'orders', count(*)
  FROM public.fact_orders o JOIN public.dim_customers c USING (customer_unique_id)
  WHERE o.is_delivered=1 AND c.customer_state='SP'
    AND o.order_date >= DATE '2018-01-01' AND o.order_date < DATE '2019-01-01'
UNION ALL SELECT 'year_state_slicer', 'revenue', sum(o.order_revenue)
  FROM public.fact_orders o JOIN public.dim_customers c USING (customer_unique_id)
  WHERE o.is_delivered=1 AND c.customer_state='SP'
    AND o.order_date >= DATE '2018-01-01' AND o.order_date < DATE '2019-01-01'
ORDER BY 1, 2;
