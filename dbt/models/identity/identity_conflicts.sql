-- Devices used by MORE THAN ONE person (e.g. a family laptop).
-- We refuse to guess: these are NOT merged, and are listed here for review.
select
    anonymous_id,
    count(distinct user_id)                      as people_on_device,
    string_agg(user_id, ', ' order by user_id)   as user_ids
from {{ ref('int_device_links') }}
group by anonymous_id
having count(distinct user_id) > 1
