-- THE compliance test. Recomputes each customer's latest email decision straight from the raw
-- events (independently of consent_current), and fails if anyone whose last word was
-- "withdrawn" is marked emailable. Zero rows = PASS.
with decisions as (
    select user_id as customer_id, event_timestamp,
           case when event_name = 'newsletter_registered'
                then case when (properties ->> 'consent_email')::boolean then 'granted' else 'withdrawn' end
                else properties ->> 'status' end as status
    from {{ ref('stg_events') }}
    where user_id is not null
      and (event_name = 'newsletter_registered'
           or (event_name = 'consent_updated' and properties ->> 'purpose' = 'email'))
),
last_word as (
    select distinct on (customer_id) customer_id, status
    from decisions
    order by customer_id, event_timestamp desc, case when status = 'withdrawn' then 0 else 1 end
)
select e.customer_id, l.status as last_decision, e.is_emailable
from {{ ref('email_eligibility') }} e
join last_word l using (customer_id)
where l.status = 'withdrawn' and e.is_emailable
