-- Each customer must have exactly ONE current status per purpose.
select customer_id, purpose, count(*) as rows_found
from {{ ref('consent_current') }}
group by customer_id, purpose
having count(*) > 1
