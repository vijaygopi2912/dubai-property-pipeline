# Trying the models on BigQuery

**Status: an example for learning. Nothing here has been run on BigQuery.** The tested path is DuckDB.

BigQuery is Google's cloud data warehouse. The idea is the same as DuckDB: tables and SQL. The difference is that the data and the computing live in Google's data centres, and you pay for storage and for the data each query reads.

```mermaid
flowchart LR
    A[CSV files] --> B["pipeline.py load"]
    B --> C[landing.csv]
    C -->|bq load| D[(BigQuery raw.landing)]
    D -->|dbt build| E[(BigQuery tables)]
```

## Before you start

- You need a Google Cloud project and the `gcloud` and `bq` tools.
- The free BigQuery sandbox does not allow `MERGE`, as far as I know. The first build creates the tables; a second, incremental build needs a project with billing on. Check Google's current limits and prices first.

## Steps (PowerShell)

1. Install the adapter in the project's virtual environment.

   ```powershell
   .venv\Scripts\pip install dbt-bigquery
   ```

2. Sign in and say which project to use.

   ```powershell
   gcloud auth application-default login
   $env:GCP_PROJECT = "your-project-id"
   $env:BQ_DATASET = "property_pipeline"
   $env:BQ_LOCATION = "EU"
   ```

3. Load the files locally, then save the landing table as one CSV. If the sample is already loaded, delete the `warehouse` folder first.

   ```powershell
   .venv\Scripts\python pipeline.py load
   .venv\Scripts\python -c "import duckdb; duckdb.connect('warehouse/sample.duckdb').sql('from raw.landing').write_csv('warehouse/landing.csv')"
   ```

4. Copy it to BigQuery, every column as text, as in DuckDB.

   ```powershell
   $schema = .venv\Scripts\python -c "import pipeline; print(','.join(c + ':STRING' for c in [*pipeline.COLUMNS, 'source_file', 'file_hash']))"
   bq --location=$env:BQ_LOCATION mk --dataset "$($env:GCP_PROJECT):raw"
   bq load --replace --source_format=CSV --skip_leading_rows=1 "$($env:GCP_PROJECT):raw.landing" warehouse/landing.csv $schema
   ```

5. Put the example profile in its own folder and build.

   ```powershell
   New-Item -ItemType Directory -Force warehouse/bigquery
   Copy-Item dbt/profiles.bigquery.example.yml warehouse/bigquery/profiles.yml
   .venv\Scripts\dbt build --project-dir dbt --profiles-dir warehouse/bigquery --vars "{as_of_date: '2026-12-15'}"
   ```

## What is different

| Topic | DuckDB | BigQuery |
|---|---|---|
| Reading text as a date | `try_strptime` | `safe.parse_date` |
| Median | exact `median()` | `approx_quantiles()`, approximate, so prices may differ slightly |
| Loading files | `pipeline.py load` | `bq load` |
| Cost | free, on your laptop | storage plus data read |

The first two are handled in `dbt/macros/warehouse_differences.sql`. The other models use plain SQL or dbt's built-in cross-database macros. Expect to fix a few things on the first real run.
`pipeline.py` itself works only with DuckDB, so alerts and CSV publishing are not part of this path.
