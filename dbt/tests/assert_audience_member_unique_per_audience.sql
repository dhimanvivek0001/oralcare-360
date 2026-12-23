-- A customer appears at most once in each audience.
select customer_id, audience_name, count(*)
from {{ ref('audience_members') }}
group by customer_id, audience_name
having count(*) > 1
