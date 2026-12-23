-- Every consent decision ever made, oldest to newest. Append-only by design: nothing is overwritten,
-- so we can always prove WHAT a customer agreed to, WHEN, and WHERE.
-- Two sources of consent:
--   1. newsletter_registered  -> the tick-box at sign-up (consent_email true/false)
--   2. consent_updated        -> later changes (preference centre, app settings, CRM)
-- Rule: consent only counts if it is tied to a KNOWN person (user_id).
--       Anonymous consent events are excluded (see consent_unattributed) - never guessed.
with signup_consent as (
    select
        user_id                                                     as customer_id,
        'email'                                                     as purpose,
        case when (properties ->> 'consent_email')::boolean
             then 'granted' else 'withdrawn' end                    as status,
        source                                                      as channel_source,
        event_timestamp                                             as changed_at,
        event_id,
        'newsletter_registered'                                     as origin
    from {{ ref('stg_events') }}
    where event_name = 'newsletter_registered'
),

later_changes as (
    select
        user_id                        as customer_id,
        properties ->> 'purpose'       as purpose,
        properties ->> 'status'        as status,
        properties ->> 'channel_source' as channel_source,
        event_timestamp                as changed_at,
        event_id,
        'consent_updated'              as origin
    from {{ ref('stg_events') }}
    where event_name = 'consent_updated'
      and user_id is not null
)

select * from signup_consent
union all
select * from later_changes
