-- 1) Every enrolled email must end as delivered or failed (nothing lost in between)
SELECT e.run_date,
       count(*)                                                    AS enrolled,
       count(*) FILTER (WHERE a.outcome = 'delivered')             AS delivered,
       count(*) FILTER (WHERE a.outcome = 'failed')                AS failed,
       count(*) FILTER (WHERE a.outcome IS NULL)                   AS not_yet_sent
FROM journey_enrolments e
LEFT JOIN activation_logs a ON a.enrolment_id = e.id AND a.outcome IN ('delivered', 'failed')
WHERE e.decision = 'enrolled'
GROUP BY e.run_date ORDER BY e.run_date;

-- 2) Retries: how many attempts did delivery take?
SELECT attempt, outcome, count(*) FROM activation_logs GROUP BY 1, 2 ORDER BY 1, 2;

-- 3) Compliance: nobody enrolled or held out without consent
SELECT count(*) AS violations
FROM journey_enrolments j
JOIN analytics.email_eligibility e USING (customer_id)
WHERE j.decision IN ('enrolled', 'holdout') AND NOT e.is_emailable;

-- 4) One email per person per day, at most
SELECT count(*) AS people_with_2plus_journeys_same_day
FROM (SELECT customer_id, run_date FROM journey_enrolments
      WHERE decision = 'enrolled' GROUP BY 1, 2 HAVING count(*) > 1) x;

-- 5) Why were people NOT emailed?
SELECT run_date, reason, count(*) FROM journey_enrolments
WHERE decision <> 'enrolled' GROUP BY 1, 2 ORDER BY 1, 3 DESC;
