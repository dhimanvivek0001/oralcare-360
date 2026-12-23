-- Every behavioural event, attributed to a KNOWN customer.
-- Events arrive under an anonymous_id (browser) or a user_id (logged in);
-- identity_map turns either one into the customer it belongs to.
select
    coalesce(by_user.customer_id, by_device.customer_id) as customer_id,
    e.event_id,
    e.event_name,
    e.event_timestamp,
    e.market,
    e.properties
from {{ ref('stg_events') }} e
left join {{ ref('identity_map') }} by_user
       on by_user.identifier_type = 'user_id' and by_user.identifier = e.user_id
left join {{ ref('identity_map') }} by_device
       on by_device.identifier_type = 'anonymous_id' and by_device.identifier = e.anonymous_id
where e.event_name in ('product_viewed', 'guide_downloaded', 'order_completed')
  and coalesce(by_user.customer_id, by_device.customer_id) is not null
