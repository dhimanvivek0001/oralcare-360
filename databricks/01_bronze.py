# Databricks notebook source
from pyspark.sql import functions as F

LANDING = "/Volumes/workspace/oralcare/landing/"

bronze = (spark.read.text(LANDING)
          .withColumnRenamed("value", "raw_json")
          .withColumn("source_file", F.col("_metadata.file_path"))
          .withColumn("ingested_at", F.current_timestamp()))

display(bronze)

# COMMAND ----------

(bronze.write
       .mode("overwrite")
       .saveAsTable("workspace.oralcare.bronze_events"))

spark.table("workspace.oralcare.bronze_events").count()

# COMMAND ----------

# MAGIC %sql
# MAGIC SELECT source_file, count(*) AS lines, min(ingested_at) AS loaded_at
# MAGIC FROM workspace.oralcare.bronze_events
# MAGIC GROUP BY source_file