# Databricks notebook source
from pyspark.sql import functions as F
from pyspark.sql.window import Window
from pyspark.sql.types import StructType, StructField, StringType
# Bring in the tools we need.

bronze = spark.table("workspace.oralcare.bronze_events")
# Open the Bronze table (50 raw lines).

envelope = StructType([
    StructField("event_id", StringType()),
    StructField("event_name", StringType()),
    StructField("anonymous_id", StringType()),
    StructField("user_id", StringType()),
    StructField("event_timestamp", StringType()),
    StructField("market", StringType()),
    StructField("source", StringType()),
    StructField("properties", StringType()),
])
# A form with 8 boxes that every event should fill in.

parsed = (bronze
    .withColumn("is_json", F.get_json_object("raw_json", "$").isNotNull())
    # yes/no: can this line be read at all?
    .withColumn("e", F.from_json("raw_json", envelope))
    # read the line and fill in the form
    .select("raw_json", "source_file", "ingested_at", "is_json", "e.*")
    # make each box its own column
    .withColumn("event_ts", F.expr("try_to_timestamp(event_timestamp)")))
    # turn the date into a real date (empty if it's written wrongly)

display(parsed)
# Show the result.

# COMMAND ----------

EVENTS = ["page_viewed", "product_viewed", "guide_downloaded", "sample_requested",
          "newsletter_registered", "consent_updated", "order_completed", "app_opened"]
# The 8 actions we allow.

rules = [
    (~F.col("is_json"), "malformed JSON"),
    (~F.col("event_id").rlike("^evt_[A-Za-z0-9]+$"), "bad or missing event_id"),
    (~F.col("event_name").isin(EVENTS), "unknown event_name"),
    (~F.col("market").isin("IE", "UK", "DE"), "market not IE/UK/DE"),
    (~F.col("source").isin("web", "app", "dental_portal", "crm"), "unknown source"),
    (F.col("anonymous_id").isNull() & F.col("user_id").isNull(), "no identity"),
    (F.col("event_ts").isNull(), "bad event_timestamp"),
    ((F.col("event_name") == "order_completed")
       & ~F.get_json_object("properties", "$.currency").isin("EUR", "GBP"),
     "order currency not EUR/GBP"),
]
# The checklist: (what counts as a mistake, what to write if it happens).

reasons = F.array(*[F.when(F.coalesce(test, F.lit(True)), F.lit(msg)) for test, msg in rules])
# Check every rule. Write its message if broken. If something is missing, count it as broken.

checked = parsed.withColumn("errors", F.filter(reasons, lambda r: r.isNotNull()))
# Keep only the real mistakes in a column called "errors". A good event gets an empty list.

display(checked.filter(F.size("errors") > 0).select("event_id", "market", "event_timestamp", "errors"))
# Show only the events with mistakes (expect 4).

# COMMAND ----------

valid   = checked.filter(F.size("errors") == 0)
# Good pile: no mistakes (46).
rejects = checked.filter(F.size("errors") > 0)
# Bad pile: one or more mistakes (4).

w = Window.partitionBy("event_id").orderBy("ingested_at", "source_file")
# Group events with the same reference number, in arrival order.
ranked = valid.withColumn("copy_no", F.row_number().over(w))
# Number them: first copy = 1, second copy = 2 ...

silver = (ranked.filter("copy_no = 1")
# Keep only the first copy of each event.
    .select("event_id", "event_name", "anonymous_id", "user_id",
            F.col("event_ts").alias("event_timestamp"),
            F.to_date("event_ts").alias("event_date"),
            "market", "source",
            F.get_json_object("properties", "$.product_id").alias("product_id"),
            F.get_json_object("properties", "$.product_category").alias("product_category"),
            F.get_json_object("properties", "$.order_value").cast("double").alias("order_value"),
            F.get_json_object("properties", "$.currency").alias("currency"),
            "properties", "source_file", "ingested_at"))
# The final tidy columns. The price becomes a real number.

duplicates = ranked.filter("copy_no > 1").count()
# Count the extra copies (6).

print("valid rows:", valid.count(), "| unique events:", silver.count(),
      "| duplicates:", duplicates, "| rejects:", rejects.count())
# Expect: valid rows: 46 | unique events: 40 | duplicates: 6 | rejects: 4

# COMMAND ----------

(silver.write.mode("overwrite").option("overwriteSchema", "true")
       .saveAsTable("workspace.oralcare.silver_events"))
# Save the clean events.

(rejects.select("raw_json", "errors", "source_file", "ingested_at")
        .write.mode("overwrite").option("overwriteSchema", "true")
        .saveAsTable("workspace.oralcare.silver_rejects"))
# Save the bad events with their reasons.

total    = bronze.count()
n_silver = spark.table("workspace.oralcare.silver_events").count()
n_rej    = spark.table("workspace.oralcare.silver_rejects").count()
# Count what's really in each table.

print(f"bronze {total} = silver {n_silver} + duplicates {duplicates} + rejects {n_rej}")
assert total == n_silver + duplicates + n_rej, "RECONCILIATION FAILED"
print("RECONCILED")
# Expect: bronze 50 = silver 40 + duplicates 6 + rejects 4, then RECONCILED

# COMMAND ----------

# MAGIC %sql
# MAGIC SELECT market, event_name, count(*) AS events, round(sum(order_value), 2) AS revenue
# MAGIC FROM workspace.oralcare.silver_events
# MAGIC GROUP BY market, event_name
# MAGIC ORDER BY market, events DESC