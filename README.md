# Dubai property pipeline

A personal project: a small, tested data pipeline that asks **which areas are growing, and is it because of higher prices or more sales?**

> **All results here use simulated data.** The files copy the column layout of the Dubai Land Department (DLD) transactions download, but the areas and sales are invented. Nothing here describes the real Dubai market.

## Finding

**In the sample, sales value grew in all 10 areas, and more sales was the main reason in 9.** Total value rose 32.9%: +985m AED from more sales, +109m from higher prices, and -84m because different homes were sold.

![Sales value growth split by area](docs/images/growth_split.png)

## Dashboard

Three pages in Power BI: [powerbi/dubai_property.pbix](powerbi/dubai_property.pbix). All areas and sales are invented. How to use it: [dashboard guide](powerbi/dashboard-guide.md).

**Market overview.** Did sales grow because of more sales, higher prices or different homes? Pick one or more areas.

![Market overview page](docs/images/powerbi_page1.png)

**Area explorer.** What changed in one area? Pick one area.

![Area explorer page](docs/images/powerbi_page2.png)

**Price checker.** What does a home like this sell for? Pick type, size, status and area. A note says if there are too few sales to trust.

![Price checker page](docs/images/powerbi_page3.png)

## How it works

```mermaid
flowchart LR
    A[CSV files] --> B[Detect new files]
    B --> C[Load as text]
    C --> D{Tests pass?}
    D -->|yes| E[Merge into one table]
    E --> F[Build and test results]
    F --> G[Publish CSVs for Power BI]
    D -->|no| H[Stop and write an alert]
```

- **DuckDB** stores the data, **dbt** builds and tests the tables, **Airflow** runs the steps in order.
- **Loading is incremental.** Loading the same rows again adds nothing. A corrected row replaces the old one.
- **Bad data is stopped twice:** before it enters the main table, and again before results are published.
- **Prices are compared like for like:** same area, property type, number of rooms, and ready or off-plan.
- **Growth is split into three parts that add up exactly:** more sales, higher prices, different homes sold.

In the simulation the true price change is known. Like-for-like missed it by 1.8 points on average, the plain median by 2.4.

## Run it

You need Python 3.12 and Git. In PowerShell, from the project folder:

```powershell
python -m venv .venv
.venv\Scripts\pip install -r requirements.txt
.venv\Scripts\python pipeline.py run
```

Results go to `outputs/sample/`. Then try:

| Command | What it does |
|---|---|
| `.venv\Scripts\python pipeline.py run --source data/bad` | Loads a broken file. It should stop, write an alert and leave the results alone |
| `.venv\Scripts\python -m pytest` | Proves the loading and quality rules on tiny files. Takes several minutes |
| `.venv\Scripts\python scripts/make_charts.py` | Redraws the charts and `key_numbers.md` |

To start again from nothing, delete the `warehouse` folder.

### With Airflow

You need Docker Desktop running.

```powershell
docker compose up --build --detach
```

Open <http://localhost:8090> and turn on `property_pipeline`. Use **Trigger** to choose a source folder; `data/bad` shows a failed test stopping the publish step. The container is slow to start, so allow a few minutes. Stop it with `docker compose down`. On Linux, the container's user also needs write access to the project folder.

Run either Airflow or the command line at one time, not both: DuckDB allows one writer.

## What is in here

| Path | What it is |
|---|---|
| `pipeline.py` | The four steps: detect, load, test, publish |
| `dbt/` | SQL models, metric definitions and data tests |
| `dags/` | The Airflow schedule for the same four steps |
| `tests/` | End-to-end tests |
| `outputs/sample/` | Published results and key numbers |
| `powerbi/` | The three-page dashboard, its measures and a guide |
| [Project manual](docs/project-manual.md) | The project explained in pictures |
| [Business summary](docs/business-summary.md) | One page for a manager |
| [Real data guide](docs/real-data-guide.md) | How to run it on DLD files you download |
| [BigQuery guide](docs/bigquery-guide.md) | An example setup, not run |

## Limits

- The data is simulated, so there is no conclusion about real areas.
- No real DLD file has been tested. Expect some adjustment on the first one.
- Like-for-like covers only home types with at least 5 sales in both years. It ignores building age, floor and view.
- Areas under 60 sales in either year are flagged. No sample area is that small.
- A sale deleted at the source stays in the table, because files only add or correct rows.
- A batch is accepted or refused as a whole. One bad file holds back the good files beside it.

## Data credit

The column layout follows the [Dubai Land Department open data page](https://dubailand.gov.ae/en/open-data/real-estate-data). No DLD data is included: its terms allow personal, noncommercial use and do not allow redistribution. This project is not connected to DLD.
