# Using the real Dubai Land Department data

The official page asks you to pass a CAPTCHA (a "prove you are a person" check), so a person has to download the files. This project does not automate that step.

> **Not tested yet:** no real file has been through this pipeline. The column names come from the official page, but the downloaded file may spell them differently.

## Terms first

The [DLD terms](https://dubailand.gov.ae/en/terms-conditions/), read on 15 December 2026, allow downloads "solely for your personal, noncommercial use" and do not allow redistribution. So:

- Real files, the database and `outputs/real/` are ignored by Git. Keep it that way.
- Ask DLD before you publish or share results built from the data, including in a portfolio.

## Steps

1. Open <https://dubailand.gov.ae/en/open-data/real-estate-data> and choose **Transactions**.
2. Choose dates that cover the **latest 24 full months**, for example 01-12-2024 to 30-11-2026. The comparison needs 12 months plus the 12 before.
3. Choose about 10 areas you know. If the page limits the size, download in several parts.
4. Click **Download as CSV** and complete the CAPTCHA yourself.
5. Rename each file so the name starts with the download date: `2026-12-15_business-bay.csv`. When a sale appears in two files, the later name wins.
6. Put all the files in `data/real`.
7. Run:

   ```powershell
   .venv\Scripts\python pipeline.py run --source data/real
   ```

Results appear in `outputs/real/`. To add a new month later, put the new file in the same folder and run the same command.

## If it stops

That is the pipeline doing its job. Open the newest file in `alerts/`.

| Alert says | What it means | What to do |
|---|---|---|
| `missing columns` | The file spells a column name differently | Add that spelling to `COLUMNS` at the top of `pipeline.py` |
| `must stay apart` | A file with SIMULATED in its name is in a real folder, or the other way round | Move the file |
| `no_duplicates_within_a_file` | One transaction number on several rows | Look at the rows. If one deal can cover several homes, the key needs to change to number plus property |
| `no_impossible_sales` | Price or size is zero, negative or unreadable, or the date is in the future | Check the rows with the source. Do not just delete them |
| `sales_have_an_area` | A sale has no area | Check the row with the source |
| `two_full_years_of_sales` | Less than 24 months of data | Download the missing months |
| `sales_are_fresh` | The newest sale is over 45 days old | Download a newer file |

The charts script refuses real data, because every chart it draws is labelled as simulated.
