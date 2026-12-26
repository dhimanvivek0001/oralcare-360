-- reconciliation: must equal accepted events sent (41)
SELECT count(*) AS events FROM raw_events;
-- nested properties (needed the partition-inherit fix)
SELECT event_id, properties.product_id, properties.product_category FROM raw_events WHERE event_name = 'product_viewed' LIMIT 10;
-- by market and type
SELECT market, event_name, count(*) AS events FROM raw_events GROUP BY market, event_name ORDER BY market, events DESC;
-- partition pruning: 0.24 KB scanned vs the whole table
SELECT count(*) AS events FROM raw_events WHERE dt = '2026-12-24';
