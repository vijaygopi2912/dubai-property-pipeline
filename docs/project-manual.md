# Project manual, in pictures

Read it top to bottom once, then use the [last picture](#12-everything-on-one-page) to revise.
**All data is simulated.** The areas and sales are invented.

## 1. The question

```mermaid
flowchart LR
    Q[Sales value went up] --> A[More homes sold?]
    Q --> B[Higher prices?]
    Q --> C[Bigger or different homes sold?]
```

Total sales value can rise for three reasons. This project measures each one, for each area.

## 2. The whole project

```mermaid
flowchart LR
    A[CSV files] --> B[Python loads them]
    B --> C[(DuckDB database)]
    C --> D[dbt cleans, tests and calculates]
    D --> E[Result CSVs]
    E --> F[Charts and Power BI]
    G[Airflow] -. runs each step in order .-> B
    G -.-> D
    G -.-> E
```

| Tool | Think of it as |
|---|---|
| DuckDB | A database in a single file. No server |
| dbt | A folder of `SELECT` queries, run in the right order, with tests |
| Airflow | A timetable that runs steps in order and shows which one failed |
| Docker | A sealed box that holds Airflow, so it runs the same anywhere |

## 3. What cleaning does

![Raw rows beside clean rows](images/before_after.png)

The files repeat rows, correct old amounts and spell areas in different ways. Afterwards there is one clean row per sale, holding the latest correction.

## 4. The journey of one transaction

```mermaid
flowchart TD
    A[Row in a CSV file] --> B[Landing: kept as text, exactly as received]
    B --> C[Staging: real dates, real numbers, tidy names]
    C --> D{Number seen before?}
    D -->|no| E[Add a new row]
    D -->|yes, this file is newer| F[Update the old row]
    D -->|yes, this file is older| G[Ignore it]
    E --> H[(fct_transactions: one row per number)]
    F --> H
```

This is **incremental loading**. Only new files are read, and the same row can arrive twice without being counted twice.

## 5. A good file and a bad file

```mermaid
flowchart TD
    subgraph Good file
        A1[Detect] --> A2[Load] --> A3[Tests pass] --> A4[Merge] --> A5[Publish new results]
    end
    subgraph Bad file
        B1[Detect] --> B2[Load] --> B3[Tests fail] --> B4[Alert written]
        B3 --> B5[Old results stay in place]
    end
```

The bad file in `data/bad` has a repeated number, a negative price, a zero size, a date in 2031 and a missing area. People keep seeing the last good results, not wrong ones. See the [real alert it produced](example-alert.md).

## 6. Two gates

```mermaid
flowchart LR
    A[New rows] --> G1{Gate 1: are the rows possible?}
    G1 -->|yes| B[(Main table)]
    B --> G2{Gate 2: fresh, two full years, parts add up?}
    G2 -->|yes| C[Publish]
    G1 -->|no| X[Stop and alert]
    G2 -->|no| X
```

Gate 1 keeps bad rows out of the main table. Gate 2 keeps old or incomplete results away from readers.

## 7. The tables

```mermaid
erDiagram
    fct_transactions ||--o| mart_sales : "home sales, last 24 months"
    mart_sales }o--|| mart_area_growth : "grouped by area"
    fct_transactions {
        text transaction_number PK
        date transaction_date
        text area
        number amount_aed
        number size_sqm
    }
    mart_sales {
        text transaction_number PK
        text area FK
        text home_type
        number price_per_sqm
        text period
    }
    mart_area_growth {
        text area PK
        number volume_effect_aed
        number price_effect_aed
        number mix_effect_aed
        text main_driver
    }
```

One table of facts feeds two result tables. Mortgages, gifts, land and commercial sales stay in the facts but are left out of the results.

## 8. Prices and sales by area

![Median price and number of sales by area](images/price_and_sales.png)

Start simple: the middle price per square metre, and the number of homes sold. The black line is the year before.

## 9. Why the plain median can mislead

![Area F by type of home](images/mix_example.png)

In Area F, villas took a bigger share of sales, and villas cost less per square metre. That pulled the plain median down 4.9%, although the same types of homes went up 1.7%.

```mermaid
flowchart LR
    A[Group by area and type of home] --> B[Keep types with 5 or more sales in both years]
    B --> C[Price change for each type]
    C --> D[Average, weighted by last year's sales value]
```

That is the **like-for-like** price change. It compares a ready 2-bedroom flat with a ready 2-bedroom flat.

## 10. Is like-for-like really better?

![Plain median and like-for-like against the true answer](images/like_for_like.png)

The simulation knows the true price change, so both methods can be marked. Like-for-like missed by 1.8 points on average and the plain median by 2.4. It was closer in 7 of 10 areas, so it is better, not perfect.

## 11. Splitting price growth from volume growth

```mermaid
flowchart TD
    T["Change in sales value<br/>+261m"] --> V["Extra sales x last year's average sale value<br/>+212m"]
    T --> P["This year's sales x last year's average value x like-for-like price change<br/>+11m"]
    T --> M["Whatever is left: different homes sold<br/>+38m"]
```

![Area F from last year's value to this year's](images/growth_bridge.png)

Area F went from 215 to 328 sales, 113 more. Last year's average sale was about 1.88m AED, so the extra sales added about 212m. The three parts always add up to the total.

```mermaid
flowchart TD
    A{Did sales value grow?} -->|no| N[Not growing]
    A -->|yes| B{Which part is largest?}
    B --> C[More sales]
    B --> D[Higher prices]
    B --> E[Different homes sold]
```

![Growth split for every area](images/growth_split.png)

The largest part is named the main driver. More sales led in 9 areas. Area C is the exception: it had fewer sales, but larger or more valuable homes were sold.

## 12. Everything on one page

![One-page recap](images/recap.png)

## Words to know

| Word | Plain meaning |
|---|---|
| Staging | The first tidy copy of the raw data |
| Mart | A small results table made for a report |
| Incremental | Process only what is new |
| Idempotent | Running it twice gives the same result as running it once |
| DAG | Steps with arrows between them and no loops |
| Off-plan | A home sold before it is finished |
