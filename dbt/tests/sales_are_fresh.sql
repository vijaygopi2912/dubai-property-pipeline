-- Fails when the newest sale is too old, or when there are no sales at all.
select max(transaction_date) as newest_sale
from {{ ref('fct_transactions') }}
where is_sale
having max(transaction_date) is null
    or max(transaction_date)
        < {{ dbt.dateadd('day', -1 * var('max_age_days'), "cast('" ~ var('as_of_date') ~ "' as date)") }}
