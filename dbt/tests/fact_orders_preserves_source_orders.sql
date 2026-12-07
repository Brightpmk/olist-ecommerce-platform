select s.order_id
from {{ ref('stg_orders') }} s
left join {{ ref('fact_orders') }} o using (order_id)
where o.order_id is null
