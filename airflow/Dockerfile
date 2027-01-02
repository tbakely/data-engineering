# Airflow with the packages that our ingestion scripts need.
FROM apache/airflow:3.4.1
COPY ingestion/requirements.txt /requirements.txt
RUN pip install --no-cache-dir -r /requirements.txt
# Save the DuckDB Postgres extension in the image, so a run does not download it.
RUN python -c "import duckdb; duckdb.execute('install postgres')"
