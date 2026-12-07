with sales as (
    select
        order_id,
        sum(price + freight_value) as item_revenue,
        sum(revenue) as sales_revenue,
        min(is_delivered) as min_delivered,
        max(is_delivered) as max_delivered
    from {{ ref('fact_sales') }}
    group by order_id
),

payments as (
    select order_id, sum(payment_value) as payment_amount
    from {{ ref('stg_order_payments') }}
    group by order_id
)

select o.order_id
from {{ ref('fact_orders') }} o
left join sales s using (order_id)
left join payments p using (order_id)
where o.order_revenue is distinct from coalesce(s.sales_revenue, 0)
    or s.sales_revenue is distinct from s.item_revenue
    or o.order_total_payment_value is distinct from p.payment_amount
    or (s.order_id is not null and (
        o.is_delivered is distinct from s.min_delivered
        or o.is_delivered is distinct from s.max_delivered
    ))
