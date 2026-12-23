-- One row per customer: can marketing email this person RIGHT NOW, and why / why not?
select
    c.customer_id,
    c.email,
    c.home_market,
    c.language,
    coalesce(cc.status, 'no_record')                     as email_consent,
    cc.status_since,
    (cc.status = 'granted' and c.email is not null)      as is_emailable,
    case
        when cc.status is null       then 'no consent record'
        when cc.status = 'withdrawn' then 'consent withdrawn or never given'
        when c.email is null         then 'no email address'
        else 'granted'
    end                                                   as reason
from {{ ref('customers') }} c
left join {{ ref('consent_current') }} cc
       on cc.customer_id = c.customer_id
      and cc.purpose = 'email'
