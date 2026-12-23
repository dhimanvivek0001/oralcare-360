-- Who matches each audience's BEHAVIOUR rule, before consent is applied.
-- The as_of date is a dbt variable so audiences are reproducible ("as they were on date X").
{% set as_of = "'" ~ var('as_of', '2026-12-22') ~ "'::timestamptz" %}

with education as (
    -- 1) Oral-care education: downloaded at least one oral-health guide
    select customer_id,
           'oral_care_education' as audience_name,
           mode() within group (order by properties ->> 'guide_topic') as personalisation
    from {{ ref('int_customer_activity') }}
    where event_name = 'guide_downloaded' and event_timestamp < {{ as_of }}
    group by customer_id
),

product_interest as (
    -- 2) Product interest: viewed the SAME category 3+ times in the last 14 days
    select customer_id,
           'product_interest' as audience_name,
           properties ->> 'product_category' as personalisation,
           count(*) as views
    from {{ ref('int_customer_activity') }}
    where event_name = 'product_viewed'
      and event_timestamp >= {{ as_of }} - interval '14 days'
      and event_timestamp <  {{ as_of }}
    group by customer_id, properties ->> 'product_category'
    having count(*) >= 3
),

product_interest_top as (
    select distinct on (customer_id) customer_id, audience_name, personalisation
    from product_interest
    order by customer_id, views desc, personalisation      -- their most-viewed category
),

re_engagement as (
    -- 3) Re-engagement: was active (3+ actions) but nothing in the last 7 days
    select customer_id,
           're_engagement' as audience_name,
           'last seen ' || to_char(max(event_timestamp), 'YYYY-MM-DD') as personalisation
    from {{ ref('int_customer_activity') }}
    where event_timestamp < {{ as_of }}
    group by customer_id
    having count(*) >= 3
       and max(event_timestamp) < {{ as_of }} - interval '7 days'
)

select * from education
union all select * from product_interest_top
union all select * from re_engagement
