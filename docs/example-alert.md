# Pipeline stopped at: test

- Time: 2026-12-15 14:42:03
- Files in this batch: 2026-12-12_SIMULATED_bad_transactions.csv
- Published outputs: not changed

## Reason

**no_impossible_sales**: Got 3 results, configured to fail if != 0

- {'source_file': '2026-12-12_SIMULATED_bad_transactions.csv', 'transaction_number': 'SIM-900003', 'transaction_date': '2026-12-04', 'amount_aed': '-3763364.000', 'size_sqm': '354.630'}
- {'source_file': '2026-12-12_SIMULATED_bad_transactions.csv', 'transaction_number': 'SIM-900005', 'transaction_date': '2026-12-06', 'amount_aed': '2727652.000', 'size_sqm': '0.000'}
- {'source_file': '2026-12-12_SIMULATED_bad_transactions.csv', 'transaction_number': 'SIM-900007', 'transaction_date': '2031-01-01', 'amount_aed': '450031.000', 'size_sqm': '39.630'}

**no_duplicates_within_a_file**: Got 1 result, configured to fail if != 0

- {'source_file': '2026-12-12_SIMULATED_bad_transactions.csv', 'transaction_number': 'SIM-900000', 'times_seen': '2'}

**sales_have_an_area**: Got 1 result, configured to fail if != 0

- {'source_file': '2026-12-12_SIMULATED_bad_transactions.csv', 'transaction_number': 'SIM-900009', 'transaction_date': '2026-12-10'}
