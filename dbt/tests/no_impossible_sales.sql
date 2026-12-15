-- A sale must have a price, a size and a date that can exist.
select source_file, transaction_number, transaction_date, amount_aed, size_sqm
from {{ ref('stg_transactions') }}
where (is_sale and (coalesce(amount_aed, 0) <= 0 or coalesce(size_sqm, 0) <= 0))
   or transaction_date > cast('{{ var("as_of_date") }}' as date)
