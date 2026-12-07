select
    i.order_id,
    i.order_item_id,
    i.product_id,
    i.seller_id,
    o.customer_unique_id,
    o.order_date,
    o.is_delivered,
    i.price,
    i.freight_value,
    i.revenue
from {{ ref('stg_order_items') }} i
join {{ ref('fact_orders') }} o on i.order_id = o.order_id
