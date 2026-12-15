FROM apache/airflow:slim-3.1.5-python3.12
# dbt lives in its own virtual environment so its packages cannot clash with Airflow's.
COPY requirements.txt /tmp/requirements.txt
RUN python -m venv /home/airflow/pipeline-venv \
 && /home/airflow/pipeline-venv/bin/pip install --no-cache-dir -r /tmp/requirements.txt
