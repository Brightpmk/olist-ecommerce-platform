with item_totals as (
    select
        order_id,
        sum(revenue) as order_revenue
    from {{ ref('stg_order_items') }}
    group by order_id
),

payment_totals as (
    select
        order_id,
        sum(payment_value) as order_total_payment_value,
        max(payment_installments) as payment_installments_max,
        count(distinct payment_type) as payment_type_nunique
    from {{ ref('stg_order_payments') }}
    group by order_id
),

ranked_reviews as (
    select
        order_id,
        review_score,
        row_number() over (
            partition by order_id
            order by review_answer_timestamp desc nulls last,
                     review_creation_date desc nulls last,
                     review_id
        ) as review_rank
    from {{ ref('stg_order_reviews') }}
    where review_score is not null
),

orders as (
    select
        o.order_id,
        o.customer_id,
        c.customer_unique_id,
        o.order_status,
        o.order_purchase_timestamp,
        o.order_purchase_timestamp::date as order_date,
        case when o.order_status = 'delivered'
            then o.order_delivered_customer_date::date - o.order_estimated_delivery_date::date
        end as delivery_delay_days
    from {{ ref('stg_orders') }} o
    join {{ ref('stg_customers') }} c on o.customer_id = c.customer_id
)

select
    o.order_id,
    o.customer_id,
    o.customer_unique_id,
    o.order_status,
    case when o.order_status = 'delivered' then 1 else 0 end as is_delivered,
    case when o.order_status = 'canceled' then 1 else 0 end as is_canceled,
    o.order_purchase_timestamp,
    o.order_date,
    coalesce(i.order_revenue, 0) as order_revenue,
    r.review_score,
    case
        when o.delivery_delay_days > 0 then 1
        when o.delivery_delay_days <= 0 then 0
    end as is_late_delivery,
    case
        when o.order_status <> 'delivered' then 'not_delivered'
        when o.delivery_delay_days is null then 'unknown'
        when o.delivery_delay_days > 0 then 'late'
        else 'on_time_or_early'
    end as delivery_status,
    o.delivery_delay_days,
    p.order_total_payment_value,
    p.payment_installments_max,
    coalesce(p.payment_type_nunique, 0) as payment_type_nunique
from orders o
left join item_totals i on o.order_id = i.order_id
left join payment_totals p on o.order_id = p.order_id
left join ranked_reviews r on o.order_id = r.order_id and r.review_rank = 1
