# Databricks notebook source
from pyspark.sql import functions as F
# Bring in the toolbox and call it F.

silver = spark.table("workspace.oralcare.silver_events")
# Open the clean Silver table (40 events).

fx = spark.createDataFrame([("EUR", 1.0), ("GBP", 1.17)], ["currency", "to_eur"])
# Make a tiny table of exchange rates: 1 euro = 1 euro, 1 pound = 1.17 euros.
# These are example rates for learning, not today's real rate.

events = (silver.join(fx, on="currency", how="left")
# Stick the right exchange rate onto each event, by matching its currency.
# "left" = keep every event, even ones with no currency (like product views).

          .withColumn("revenue_eur", F.round(F.col("order_value") * F.col("to_eur"), 2)))
          # New column: order value × rate = money in euros, rounded to 2 decimals.
          # Events with no order (views, downloads) stay empty.

display(events.filter(F.col("event_name") == "order_completed")
              .select("market", "order_value", "currency", "to_eur", "revenue_eur"))
# Show only the orders, so we can check the conversion.

# COMMAND ----------

daily = (events.groupBy("event_date", "market")
# Make one row for each day + country.

    .agg(
    # For each of those rows, work out these numbers:

        F.count("*").alias("events"),
        # How many actions in total.

        F.countDistinct("anonymous_id").alias("visitors"),
        # How many DIFFERENT visitors (each person counted once).

        F.sum(F.when(F.col("event_name") == "product_viewed", 1).otherwise(0)).alias("product_views"),
        # Count product views: 1 for each view, 0 for anything else, then add up.

        F.sum(F.when(F.col("event_name") == "guide_downloaded", 1).otherwise(0)).alias("guide_downloads"),
        # Count guide downloads the same way.

        F.sum(F.when(F.col("event_name") == "order_completed", 1).otherwise(0)).alias("orders"),
        # Count orders the same way.

        F.round(F.sum("revenue_eur"), 2).alias("revenue_eur"),
        # Add up the money (all in euros now), rounded to 2 decimals.
    ))

(daily.write.mode("overwrite").option("overwriteSchema", "true")
      .saveAsTable("workspace.oralcare.gold_daily_market_kpis"))
# Save it as the Gold table "gold_daily_market_kpis". Replace it if it already exists.

check = spark.table("workspace.oralcare.gold_daily_market_kpis").agg(F.sum("events")).first()[0]
# Open the saved Gold table and add up all its actions.

assert check == silver.count(), "GOLD DOES NOT MATCH SILVER"
# The Gold total must equal Silver's 40. If not, stop with a red error.

print("gold events:", check, "= silver events:", silver.count(), "-> MATCHES")
# Print the check.

display(spark.table("workspace.oralcare.gold_daily_market_kpis").orderBy("event_date", "market"))
# Show the scorecard.

# COMMAND ----------

funnel = (silver.groupBy("market")
# Make one row per country.

    .agg(
        F.countDistinct("anonymous_id").alias("visitors"),
        # How many different people visited at all.

        F.countDistinct(F.when(F.col("event_name") == "product_viewed", F.col("anonymous_id"))).alias("viewed_product"),
        # How many different people viewed a product.
        # "when" keeps the person's ID only on view rows; the others become empty and aren't counted.

        F.countDistinct(F.when(F.col("event_name") == "guide_downloaded", F.col("anonymous_id"))).alias("downloaded_guide"),
        # How many different people downloaded a guide.

        F.countDistinct(F.when(F.col("event_name") == "order_completed", F.col("anonymous_id"))).alias("ordered"),
        # How many different people placed an order.
    )
    .withColumn("view_to_order_pct", F.expr("round(100 * try_divide(ordered, viewed_product), 1)")))
    # Conversion rate: of the people who viewed a product, what percent ordered.
    # "try_divide" gives empty instead of crashing if a number would be divided by zero.

(funnel.write.mode("overwrite").option("overwriteSchema", "true")
       .saveAsTable("workspace.oralcare.gold_funnel"))
# Save it as the Gold table "gold_funnel".

display(spark.table("workspace.oralcare.gold_funnel").orderBy("market"))
# Show the funnel, one row per country.

# COMMAND ----------

# MAGIC %sql
# MAGIC SELECT market,
# MAGIC        sum(events)                AS events,
# MAGIC        sum(orders)                AS orders,
# MAGIC        round(sum(revenue_eur), 2) AS revenue_eur
# MAGIC FROM workspace.oralcare.gold_daily_market_kpis
# MAGIC GROUP BY market
# MAGIC ORDER BY revenue_eur DESC NULLS LAST