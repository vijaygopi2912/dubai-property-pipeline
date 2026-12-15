# Interview prep

Answers describe what this project does. Add your own experience in your own words.

**What is the project?**
A small data pipeline that asks which areas are growing, and whether prices or the number of sales is behind it. It loads CSV files, tests them, calculates the answer and publishes results for Power BI.

**What did you find?**
The data is simulated, so nothing about real Dubai. In the sample, sales value rose 32.9%, and more sales was the main reason in 9 of 10 areas.

**Why not use real data?**
The official download sits behind a CAPTCHA, and the terms do not allow redistribution. I kept the official column layout, so real files can be loaded by hand. The first real file will probably need small adjustments.

**How do you stop duplicates?**
Two ways. Each file's contents get a fingerprint, so a published file is skipped. And the main table has one row per transaction number, so a repeated row updates instead of adding.

**What happens when a record is corrected?**
The newer file wins, based on the date at the start of the file name. An older file loaded late cannot undo a correction. Both cases have a test.

**What happens when a file is bad?**
dbt tests the new rows before they reach the main table. If a test fails, everything after it is skipped, an alert lists the bad rows, and the last good results stay published.

**Why refuse the whole batch, not just the bad rows?**
Dropping rows quietly changes the totals and nobody notices. Stopping is safer for a small daily load. With many files a day, I would set bad rows aside and alert when there are too many.

**What does dbt add over plain SQL scripts?**
It works out the order of the queries, runs tests between them, and keeps the metric definitions next to the code.

**What does Airflow add?**
A schedule, a clear view of which step failed, and a rule that later steps do not run after a failure. The same four steps also run from one Python command.

**Why DuckDB?**
The data is small. It runs in one file with no server and no cost. It allows only one writer at a time, so a team would move to a warehouse such as BigQuery.

**Have you used BigQuery?**
For this project I wrote an example profile and setup guide, but have not run them. *(Update this if you try it.)*

**What does "like for like" mean here?**
Same area, property type, rooms, and ready or off-plan. I compare the median price per square metre for each type in both years, then average the changes, weighted by last year's sales value.

**Why does that matter?**
In Area F the plain median fell 4.9%, because villas, which cost less per square metre, took a bigger share. The same types of homes rose 1.7%.

**How does the growth split work?**
Extra sales times last year's average sale value is the volume part. This year's sales, times last year's average value, times the like-for-like price change is the price part. What is left is the mix of homes.

**Is that the only way to split it?**
No. Some of the change comes from price and volume moving together, and I count that in the price part. Another convention would move a little between the parts. The total stays the same.

**How do you know the method works?**
The simulation has a known true price change. Like-for-like missed it by 1.8 points on average, the plain median by 2.4. Like-for-like was closer in 7 of 10 areas, not all.

**Did you choose the sample to look good?**
No. Growth rates were drawn at random from one fixed seed, and I kept the first result.

**What would you improve?**
Try real files, account for building and floor, set bad rows aside instead of refusing a batch, and send alerts by email or chat.
