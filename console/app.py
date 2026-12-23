"""OralCare 360 - Operations & QA console.
One screen that answers: did every event arrive, who are our customers, who can we contact,
and what happened to every email? Plus a customer lookup for support and audit questions.
"""
import os
import pandas as pd
import psycopg
import streamlit as st

DB_URL = os.getenv("DATABASE_URL", "postgresql://oralcare:oralcare_dev@localhost:5433/oralcare")
st.set_page_config(page_title="OralCare 360 - Ops & QA", layout="wide")


@st.cache_data(ttl=30)
def q(sql: str, params: tuple = ()) -> pd.DataFrame:
    """Run a read-only query and return a table. Cached for 30 seconds."""
    with psycopg.connect(DB_URL) as conn:
        cur = conn.execute(sql, params)
        return pd.DataFrame(cur.fetchall(), columns=[c.name for c in cur.description])


def one(sql: str):
    return q(sql).iat[0, 0]


st.title("OralCare 360 - Operations & QA console")
st.caption("Portfolio simulation of an oral-care brand's MarTech platform. Synthetic data. Refreshes every 30 s.")

# ---------------- headline KPIs ----------------
k = st.columns(6)
k[0].metric("Events accepted", f"{one('SELECT count(*) FROM raw_events'):,}")
k[1].metric("Quarantined", f"{one('SELECT count(*) FROM quarantine_events'):,}")
k[2].metric("Customers", f"{one('SELECT count(*) FROM analytics.customers'):,}")
k[3].metric("Emailable", f"{one('SELECT count(*) FROM analytics.email_eligibility WHERE is_emailable'):,}")
delivered = one("SELECT count(*) FROM activation_logs WHERE outcome = 'delivered'")
failed = one("SELECT count(*) FROM activation_logs WHERE outcome = 'failed'")
k[4].metric("Emails delivered", f"{delivered:,}")
k[5].metric("Failed sends", f"{failed:,}")

tab_in, tab_id, tab_consent, tab_aud, tab_journey, tab_lookup = st.tabs(
    ["1 Ingestion", "2 Identity", "3 Consent", "4 Audiences", "5 Journeys", "6 Customer lookup"])

# ---------------- 1. ingestion ----------------
with tab_in:
    c1, c2 = st.columns(2)
    c1.subheader("Accepted events by type")
    c1.bar_chart(q("SELECT event_name, count(*) AS events FROM raw_events GROUP BY 1 ORDER BY 2 DESC"),
                 x="event_name", y="events")
    c2.subheader("Why events were quarantined")
    c2.dataframe(q("""SELECT split_part(reason, ':', 1) AS field, count(*) AS events
                      FROM (SELECT unnest(errors) AS reason FROM quarantine_events) r
                      GROUP BY 1 ORDER BY 2 DESC"""), hide_index=True, width="stretch")
    st.subheader("Batch load runs (reconciliation)")
    st.dataframe(q("""SELECT run_id, sent, accepted, duplicate, quarantined, reconciled, finished_at
                      FROM load_runs ORDER BY run_id DESC"""), hide_index=True, width="stretch")

# ---------------- 2. identity ----------------
with tab_id:
    c1, c2 = st.columns(2)
    c1.subheader("Identifiers resolved to customers")
    c1.dataframe(q("SELECT identifier_type, count(*) AS identifiers FROM analytics.identity_map GROUP BY 1 ORDER BY 1"),
                 hide_index=True, width="stretch")
    c1.subheader("Devices per customer")
    c1.dataframe(q("SELECT linked_devices, count(*) AS customers FROM analytics.customers GROUP BY 1 ORDER BY 1"),
                 hide_index=True, width="stretch")
    c2.subheader("Shared devices - NOT merged (review queue)")
    c2.dataframe(q("SELECT * FROM analytics.identity_conflicts ORDER BY anonymous_id"),
                 hide_index=True, width="stretch")

# ---------------- 3. consent ----------------
with tab_consent:
    by_market = q("""SELECT home_market AS market,
                            count(*) FILTER (WHERE is_emailable) AS emailable,
                            count(*) FILTER (WHERE NOT is_emailable) AS not_emailable
                     FROM analytics.email_eligibility GROUP BY 1 ORDER BY 1""")
    c1, c2 = st.columns(2)
    c1.subheader("Email consent by market")
    c1.bar_chart(by_market, x="market", y=["emailable", "not_emailable"])
    c2.subheader("Consent decisions (audit trail)")
    c2.dataframe(q("SELECT origin, status, count(*) AS decisions FROM analytics.consent_history GROUP BY 1, 2 ORDER BY 1, 2"),
                 hide_index=True, width="stretch")
    c2.metric("Consent events ignored (no known person)", f"{one('SELECT count(*) FROM analytics.consent_unattributed'):,}")

# ---------------- 4. audiences ----------------
with tab_aud:
    st.subheader("Audience size: eligible vs suppressed")
    st.bar_chart(q("""SELECT audience_name,
                             count(*) FILTER (WHERE eligible) AS eligible,
                             count(*) FILTER (WHERE NOT eligible) AS suppressed
                      FROM analytics.audience_members GROUP BY 1 ORDER BY 1"""),
                 x="audience_name", y=["eligible", "suppressed"])
    st.subheader("What eligible people care about (personalisation)")
    st.dataframe(q("""SELECT audience_name, personalisation, count(*) AS people
                      FROM analytics.audience_members WHERE eligible AND audience_name <> 're_engagement'
                      GROUP BY 1, 2 ORDER BY 1, 3 DESC"""), hide_index=True, width="stretch")

# ---------------- 5. journeys ----------------
with tab_journey:
    runs = q("SELECT DISTINCT run_date FROM journey_enrolments ORDER BY 1 DESC")
    if runs.empty:
        st.info("No journey runs yet. Run: python journey_engine.py 2026-12-22")
    else:
        day = st.selectbox("Run date", runs["run_date"])
        c1, c2 = st.columns(2)
        c1.subheader("Decisions")
        c1.dataframe(q("""SELECT journey_name, decision, count(*) AS people FROM journey_enrolments
                          WHERE run_date = %s GROUP BY 1, 2 ORDER BY 1, 2""", (day,)),
                     hide_index=True, width="stretch")
        c1.subheader("Why people were not emailed")
        c1.dataframe(q("""SELECT reason, count(*) AS people FROM journey_enrolments
                          WHERE run_date = %s AND decision <> 'enrolled' GROUP BY 1 ORDER BY 2 DESC""", (day,)),
                     hide_index=True, width="stretch")
        c2.subheader("Delivery attempts (retries)")
        c2.dataframe(q("""SELECT a.attempt, a.outcome, count(*) AS sends FROM activation_logs a
                          JOIN journey_enrolments e ON e.id = a.enrolment_id
                          WHERE e.run_date = %s GROUP BY 1, 2 ORDER BY 1, 2""", (day,)),
                     hide_index=True, width="stretch")
        checks = q("""SELECT
              (SELECT count(*) FROM journey_enrolments j JOIN analytics.email_eligibility e USING (customer_id)
               WHERE j.run_date = %s AND j.decision IN ('enrolled','holdout') AND NOT e.is_emailable) AS consent_violations,
              (SELECT count(*) FROM (SELECT customer_id FROM journey_enrolments
               WHERE run_date = %s AND decision = 'enrolled' GROUP BY 1 HAVING count(*) > 1) x) AS double_emails""",
                   (day, day))
        ok = int(checks.iat[0, 0]) == 0 and int(checks.iat[0, 1]) == 0
        (c2.success if ok else c2.error)(
            f"QA checks: consent violations = {checks.iat[0, 0]}, people emailed twice = {checks.iat[0, 1]}")

# ---------------- 6. customer lookup ----------------
with tab_lookup:
    st.subheader("Everything we know about one customer")
    key = st.text_input("Customer id, email or anonymous id", "USR00001").strip()
    match = q("""SELECT customer_id FROM analytics.identity_map
                 WHERE identifier = %s OR identifier = lower(%s) LIMIT 1""", (key, key))
    if match.empty:
        st.warning("No customer found for that identifier.")
    else:
        cid = match.iat[0, 0]
        st.dataframe(q("SELECT * FROM analytics.email_eligibility WHERE customer_id = %s", (cid,)),
                     hide_index=True, width="stretch")
        c1, c2 = st.columns(2)
        c1.markdown("**Identifiers**")
        c1.dataframe(q("SELECT identifier_type, identifier, match_rule FROM analytics.identity_map WHERE customer_id = %s",
                       (cid,)), hide_index=True, width="stretch")
        c1.markdown("**Consent history**")
        c1.dataframe(q("""SELECT changed_at, status, channel_source, origin FROM analytics.consent_history
                          WHERE customer_id = %s ORDER BY changed_at""", (cid,)), hide_index=True, width="stretch")
        c2.markdown("**Audiences**")
        c2.dataframe(q("SELECT audience_name, personalisation, decision FROM analytics.audience_members WHERE customer_id = %s",
                       (cid,)), hide_index=True, width="stretch")
        c2.markdown("**Journey decisions and sends**")
        c2.dataframe(q("""SELECT e.run_date, e.journey_name, e.decision, e.reason, a.attempt, a.outcome
                          FROM journey_enrolments e LEFT JOIN activation_logs a ON a.enrolment_id = e.id
                          WHERE e.customer_id = %s ORDER BY e.run_date, a.attempt""", (cid,)),
                     hide_index=True, width="stretch")
