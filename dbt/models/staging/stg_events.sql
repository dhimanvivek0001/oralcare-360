-- One clean row per accepted event. Pulls the useful bits out of the JSON payload.
select
    event_id,
    event_name,
    anonymous_id,
    user_id,
    event_timestamp,
    received_at,
    market,
    source,
    payload -> 'properties'                   as properties,
    lower(payload -> 'properties' ->> 'email') as email
from {{ source('raw', 'raw_events') }}
