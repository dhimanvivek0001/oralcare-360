-- The trusted customer view: one row per real person.
with registrations as (
    select
        user_id,
        min(event_timestamp)                                                as registered_at,
        (array_agg(market order by event_timestamp))[1]                     as home_market,
        (array_agg(properties ->> 'language' order by event_timestamp desc))[1] as language
    from {{ ref('stg_events') }}
    where event_name = 'newsletter_registered'
    group by user_id
),

devices as (
    select customer_id, count(*) as devices
    from {{ ref('identity_map') }}
    where identifier_type = 'anonymous_id'
    group by customer_id
),

emails as (
    select customer_id, identifier as email
    from {{ ref('identity_map') }}
    where identifier_type = 'email'
)

select
    r.user_id                 as customer_id,
    e.email,
    r.home_market,
    r.language,
    r.registered_at,
    coalesce(d.devices, 0)    as linked_devices
from registrations r
left join emails  e on e.customer_id = r.user_id
left join devices d on d.customer_id = r.user_id
