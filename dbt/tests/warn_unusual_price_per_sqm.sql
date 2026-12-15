-- Possible but unusual prices. Warns only: a person should look, the pipeline carries on.
{{ config(severity='warn') }}
select transaction_number, area, amount_aed, size_sqm, price_per_sqm
from {{ ref('int_home_sales') }}
where price_per_sqm < 1000 or price_per_sqm > 200000
