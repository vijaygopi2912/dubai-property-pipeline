# Property Monitor: dashboard guide

Three pages on what moved property sales. All areas and sales are invented.

## Use it

1. Download [dubai_property.pbix](dubai_property.pbix) and open it in Power BI Desktop (free, Windows). The data is already inside.
2. Change pages with the menu on the left. In Power BI Desktop, hold **Ctrl** while you click a menu or clear button. Option boxes need only a plain click.
3. Click several options in a box to combine them. Click one again to remove it. **Clear all choices** resets the page.

## Pages

| Page | Question it answers | What you can click |
|---|---|---|
| Market overview | Did sales grow because of more sales, higher prices or different homes? | Pick one or more areas |
| Area explorer | What changed in one area? | Pick one area |
| Price checker | What does a home like this sell for? | Pick type, size, status and area. A note says if there are too few sales to trust |

## Check your numbers

With nothing chosen, you should see:

| Number | Should show |
|---|---|
| Sales value, AED | 4,086.8M, up 32.9% |
| Homes sold | 2,452, up 32.5% |
| Areas growing | 10 of 10 |
| Area F: number of sales / prices / mix, AED | +211.9M / +10.6M / +38.1M |
| Typical price of all homes, AED | 1.41M |

## Refresh it on another computer

Choose **Transform data > Edit parameters**, set `DataFolder` to your own copy of `outputs\sample`, then press **Refresh**.

## How it is built

```mermaid
erDiagram
    mart_area_growth ||--o{ mart_sales : "area"
```

- The bars on the first two pages split the change in sales value into three parts that add up exactly.
- "Like for like" compares the same home types in both years. The plain median does not.
- "Typical price" is the median of the matching sales in the latest 12 months.
- All measures are in [measures.dax](measures.dax).
