-- A year-on-year comparison needs 24 months. Allow three days before the first sale.
select min(transaction_date) as first_sale, min(previous_start) as needed_from
from {{ ref('int_home_sales') }}
having min(transaction_date) > {{ dbt.dateadd('day', 3, 'min(previous_start)') }}
