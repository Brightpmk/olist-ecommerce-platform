with ranked_locations as (
    select
        c.customer_unique_id,
        c.customer_city,
        c.customer_state,
        row_number() over (
            partition by c.customer_unique_id
            order by o.order_purchase_timestamp desc nulls last,
                     o.order_id desc nulls last,
                     c.customer_id
        ) as location_rank
    from {{ ref('stg_customers') }} c
    left join {{ ref('fact_orders') }} o on c.customer_id = o.customer_id
),

customer_rfm as (
    select
        customer_unique_id,
        (select max(order_date) from {{ ref('fact_orders') }}) - max(order_date) as recency,
        count(*) as frequency,
        sum(order_revenue) as monetary
    from {{ ref('fact_orders') }}
    where is_delivered = 1
    group by customer_unique_id
),

scored as (
    select
        customer_unique_id,
        recency,
        frequency,
        monetary,
        ntile(5) over (order by recency desc, customer_unique_id) as r_score,
        case
            when frequency = 1 then 1
            when frequency = 2 then 3
            else 5
        end as f_score,
        ntile(5) over (order by monetary, customer_unique_id) as m_score
    from customer_rfm
)

select
    l.customer_unique_id,
    l.customer_city,
    l.customer_state,
    coalesce(s.recency, -1) as recency,
    coalesce(s.frequency, 0) as frequency,
    coalesce(s.monetary, 0) as monetary,
    coalesce(s.r_score, 0) as r_score,
    coalesce(s.f_score, 0) as f_score,
    coalesce(s.m_score, 0) as m_score,
    case when s.customer_unique_id is not null
        then concat(s.r_score, s.f_score, s.m_score)
        else '000'
    end as rfm_score,
    case
        when s.customer_unique_id is null then 'Non-Active'
        when s.r_score >= 4 and s.f_score >= 3 then 'Champions'
        when s.r_score >= 3 and s.f_score >= 3 then 'Loyal Customers'
        when s.r_score >= 4 and s.f_score = 1 then 'Recent Customers'
        when s.r_score <= 2 and s.f_score >= 3 then 'At Risk'
        when s.r_score <= 2 and s.f_score = 1 then 'Lost'
        when s.r_score = 3 and s.f_score = 1 then 'About to Sleep'
        else 'Others'
    end as rfm_segment
from ranked_locations l
left join scored s on l.customer_unique_id = s.customer_unique_id
where l.location_rank = 1
