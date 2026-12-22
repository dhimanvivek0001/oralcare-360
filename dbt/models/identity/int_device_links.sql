-- Every (browser/app id, person) pair we have direct evidence for:
-- an event that carried BOTH the anonymous_id and the user_id.
select
    anonymous_id,
    user_id,
    min(event_timestamp) as first_linked_at
from {{ ref('stg_events') }}
where anonymous_id is not null
  and user_id is not null
group by anonymous_id, user_id
