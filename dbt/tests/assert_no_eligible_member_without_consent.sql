-- Nobody may be marked eligible for an audience unless email_eligibility says they're emailable.
select a.customer_id, a.audience_name
from {{ ref('audience_members') }} a
join {{ ref('email_eligibility') }} e using (customer_id)
where a.eligible and not e.is_emailable
