-- Each customer's CURRENT consent per purpose = their most recent decision.
-- If two changes share a timestamp, 'withdrawn' wins (when in doubt, don't send).
select distinct on (customer_id, purpose)
    customer_id,
    purpose,
    status,
    channel_source,
    changed_at as status_since,
    origin     as decided_by
from {{ ref('consent_history') }}
order by customer_id, purpose, changed_at desc,
         case when status = 'withdrawn' then 0 else 1 end


