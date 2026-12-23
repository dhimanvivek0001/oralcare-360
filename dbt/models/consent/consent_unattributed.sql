-- Consent changes we could NOT tie to a known person (no user_id on the event).
-- Kept visible for data-quality review; they never change anyone's consent.
select event_id, anonymous_id, event_timestamp, properties ->> 'status' as status
from {{ ref('stg_events') }}
where event_name = 'consent_updated'
  and user_id is null
