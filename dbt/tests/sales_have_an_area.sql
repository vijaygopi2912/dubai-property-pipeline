-- A sale without an area cannot be counted anywhere.
select source_file, transaction_number, transaction_date
from {{ ref('stg_transactions') }}
where is_sale and area is null
