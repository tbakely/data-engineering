# Airflow with the packages that our ingestion scripts need.
FROM apache/airflow:3.4.1
COPY ingestion/requirements.txt /requirements.txt
RUN pip install --no-cache-dir -r /requirements.txt
# Save the DuckDB Postgres extension in the image, so a run does not download it.
ENV DUCKDB_EXTENSION_DIRECTORY=/opt/airflow/duckdb
RUN python -c "import duckdb; duckdb.connect(config={'extension_directory': '/opt/airflow/duckdb'}).execute('install postgres')"
