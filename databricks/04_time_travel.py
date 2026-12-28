# Databricks notebook source
# MAGIC %sql
# MAGIC DESCRIBE HISTORY workspace.oralcare.silver_events

# COMMAND ----------

# MAGIC %sql
# MAGIC SELECT count(*) AS events FROM workspace.oralcare.silver_events

# COMMAND ----------

# MAGIC %sql
# MAGIC SELECT count(*) AS events FROM workspace.oralcare.silver_events

# COMMAND ----------

# MAGIC %sql
# MAGIC DELETE FROM workspace.oralcare.silver_events WHERE market = 'UK'

# COMMAND ----------

# MAGIC %sql
# MAGIC SELECT market, count(*) AS events
# MAGIC FROM workspace.oralcare.silver_events
# MAGIC GROUP BY market

# COMMAND ----------

# MAGIC %sql
# MAGIC SELECT market, count(*) AS events
# MAGIC FROM workspace.oralcare.silver_events VERSION AS OF V
# MAGIC GROUP BY market

# COMMAND ----------

# MAGIC %sql
# MAGIC SELECT market, count(*) AS events
# MAGIC FROM workspace.oralcare.silver_events
# MAGIC GROUP BY market

# COMMAND ----------

# MAGIC %sql
# MAGIC DESCRIBE HISTORY workspace.oralcare.silver_events