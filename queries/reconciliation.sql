-- Where did every event go?
SELECT 'accepted (raw_events)'  AS destination, count(*) AS events FROM raw_events
UNION ALL
SELECT 'quarantined', count(*) FROM quarantine_events;

-- Why were events quarantined?
SELECT coalesce(event_id, '(missing)') AS event_id, unnest(errors) AS reason
FROM quarantine_events
ORDER BY event_id NULLS FIRST;

-- What did we accept, by market and event type?
SELECT market, event_name, count(*) AS events
FROM raw_events
GROUP BY market, event_name
ORDER BY market, event_name;

-- Audit trail: every pipeline run
SELECT run_id, sent, accepted, duplicate, quarantined, reconciled,
       to_char(finished_at, 'YYYY-MM-DD HH24:MI') AS finished
FROM load_runs
ORDER BY run_id;
