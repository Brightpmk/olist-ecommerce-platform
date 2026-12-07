with modeled_keys as (
    select order_id, order_item_id, count(*) as row_count
    from {{ ref('fact_sales') }}
    group by order_id, order_item_id
),

source_keys as (
    select order_id, order_item_id
    from {{ ref('stg_order_items') }}
)

-- A missing key, an extra key, or more than one row per key all violate item grain.
select
    coalesce(s.order_id, m.order_id) as order_id,
    coalesce(s.order_item_id, m.order_item_id) as order_item_id
from source_keys s
full join modeled_keys m using (order_id, order_item_id)
where s.order_id is null or m.row_count is distinct from 1
