# OralCare 360 – Event Tracking Plan

| event_name | Fired when | Required properties | Identity | Consent needed to market on it? |
|---|---|---|---|---|
| product_viewed | Product page loads | product_id, product_category | anonymous_id | Yes |
| newsletter_registered | Signup form submitted | email, consent_email (true/false), language | anonymous_id + user_id | No – this event creates consent |
| page_viewed | ? | ? | ? | ? |
| guide_downloaded | ? | ? | ? | ? |
| consent_updated | ? | ? | ? | ? |
| app_opened | ? | ? | ? | ? |
| sample_requested | ? | ? | ? | ? |
| order_completed | ? | ? | ? | ? |

## User stories
1. As a CRM manager in Germany, I want customers who withdraw email consent to stop entering journeys immediately, so that we never email someone without valid consent.
2. As a ? , I want ? , so that ? .
3. As a ? , I want ? , so that ? .