-- Final audiences = behaviour match AND marketing consent. Everyone else is suppressed, with a reason.
select
    a.customer_id,
    a.audience_name,
    a.personalisation,
    e.email,
    e.home_market,
    e.language,
    e.is_emailable                                         as eligible,
    case when e.is_emailable then 'eligible' else 'suppressed: ' || e.reason end as decision,
    '{{ var("as_of", "2026-12-22") }}'::date                as as_of_date
from {{ ref('audience_candidates') }} a
join {{ ref('email_eligibility') }} e using (customer_id)
