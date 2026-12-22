-- Deterministic identity resolution: every identifier points to exactly ONE customer.
-- Rules (no fuzzy matching, no guessing):
--   1. user_id is the customer key                      -> customer_id = user_id
--   2. email from a registration                         -> that customer
--   3. anonymous_id seen together with exactly 1 user_id -> that customer
--      (anonymous ids seen with 2+ people are left out; see identity_conflicts)
with user_ids as (
    select distinct user_id as identifier, 'user_id' as identifier_type, user_id as customer_id,
           'user_id is the customer key' as match_rule
    from {{ ref('stg_events') }}
    where user_id is not null
),

emails as (
    select distinct on (user_id)
           email as identifier, 'email' as identifier_type, user_id as customer_id,
           'email given at registration' as match_rule
    from {{ ref('stg_events') }}
    where event_name = 'newsletter_registered'
    order by user_id, event_timestamp desc          -- latest email wins
),

devices as (
    select l.anonymous_id as identifier, 'anonymous_id' as identifier_type, l.user_id as customer_id,
           'device seen with exactly one registered person' as match_rule
    from {{ ref('int_device_links') }} l
    where l.anonymous_id not in (select anonymous_id from {{ ref('identity_conflicts') }})
)

select * from user_ids
union all
select * from emails
union all
select * from devices
