# Build the two-page Power BI dashboard

The finished dashboard is [dubai_property.pbix](dubai_property.pbix). To refresh it on another computer, choose **Transform data > Edit parameters** and set `DataFolder` to your own copy of `outputs\sample`. The steps below rebuild it by hand. Use the check numbers as you go.

## 1. Load the data

1. Open Power BI Desktop. Choose **Get data > Text/CSV**.
2. Load `outputs/sample/mart_area_growth.csv`, then `outputs/sample/mart_sales.csv`.
3. Check the types: dates are Date, amounts and changes are Decimal, `area` is Text.

## 2. Connect the tables

In **Model view**, drag `mart_area_growth[area]` onto `mart_sales[area]`. It should be one-to-many, with a single filter direction from areas to sales.

```mermaid
erDiagram
    mart_area_growth ||--o{ mart_sales : "area"
```

## 3. Add the measures

Create each measure in `measures.dax`. Format the ones ending in `%` as percentages.

Put `Sales Latest`, `Sales Before` and `Sales Value Change %` on cards with no filters. They should show **2,452**, **1,850** and **+32.9%**. If not, check the relationship and the column types.

## 4. Page 1: Where is growth coming from?

| Visual | Fields |
|---|---|
| 3 cards | Sales Value Change %, Sales Count Change %, Sales Value Latest |
| Stacked bar, sorted by total | Axis `mart_area_growth[area]`; values Volume Effect, Price Effect, Mix Effect |
| Table | area, main_driver, has_few_sales, Like-for-like Price Change % |

Title: the finding, for example "More sales, not higher prices, drove growth in 9 of 10 areas".

## 5. Page 2: One area up close

| Visual | Fields |
|---|---|
| Slicer, single select | `mart_area_growth[area]` |
| Waterfall or 3 cards | Volume Effect, Price Effect, Mix Effect |
| Clustered bar | Axis `mart_sales[home_type]`; value Median Price per sqm; legend `mart_sales[period]` |
| Line | Axis `sale_month` (an added column: the first day of the month of `transaction_date`); value count of `transaction_number` |

Check: for Area F the three effects are **+211.9m**, **+10.6m** and **+38.1m** AED.

## 6. Finish

Add a text box to both pages: "Simulated data. Invented areas and sales." Use the same colors as the docs: sales `#f47230`, price `#257de0`, mix `#9c9c9c`.
