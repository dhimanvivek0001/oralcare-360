# OralCare 360 – Event Tracking Plan

| event_name | Fired when | Required properties | Identity | Consent needed to market on it? |
|---|---|---|---|---|
| page_viewed | Any page loads | page_url, page_title | anonymous_id | Yes |
| product_viewed | Product page loads | product_id, product_category | anonymous_id | Yes |
| guide_downloaded | User clicks "Download" on an oral-health guide | guide_id, guide_topic | anonymous_id (+ user_id if logged in) | Yes |
| newsletter_registered | Signup form submitted | email, consent_email (true/false), language | anonymous_id + user_id (identity link) | No – this event creates consent |
| consent_updated | Customer changes a consent setting | purpose (email/sms/app_push), status (granted/withdrawn), channel_source | user_id | No – it controls consent; it must apply before any send |
| app_opened | App comes to the foreground | app_version | user_id (app users are logged in) | Yes |
| sample_requested | Dentist orders samples in the professional portal | practice_id, product_id, quantity | user_id (dentist account) | B2B only – never enters consumer journeys |
| order_completed | Payment confirmed | order_id, order_value, currency (EUR/GBP), items | user_id | Yes (for marketing); always kept for finance |

## User stories
1. As a CRM manager in Germany, I want customers who withdraw email consent to stop entering journeys immediately, so that we never email someone without valid consent.
2. As a marketing analyst, I want duplicate events with the same event_id to be counted once, so that campaign reports match the real number of customer actions.
3. As a dental-portal manager, I want dentist sample requests kept out of consumer audiences, so that professionals don't receive retail promotions.