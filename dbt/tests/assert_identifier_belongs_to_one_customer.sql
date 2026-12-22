-- The golden rule of identity: no identifier may point to two different customers.
-- A dbt test PASSES when this query returns ZERO rows.
select identifier, identifier_type, count(distinct customer_id) as customers
from {{ ref('identity_map') }}
group by identifier, identifier_type
having count(distinct customer_id) > 1
