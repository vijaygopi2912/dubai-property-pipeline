-- Home sales in the latest 12 full months ("current") and the 12 months before ("previous").
with homes as (
    select
        *,
        amount_aed / size_sqm as price_per_sqm,
        property_sub_type || ' | ' || rooms || ' | ' || registration_type as home_type
    from {{ ref('fct_transactions') }}
    where is_sale
      and lower(usage) like 'residential%'
      and lower(property_type) <> 'land'
),

last_sale as (
    -- A month counts as full when the newest sale falls in its last three days.
    select {{ dbt.date_trunc('month', dbt.dateadd('day', 3, 'max(transaction_date)')) }} as period_end
    from homes
),

periods as (
    select
        cast(period_end as date) as period_end,
        cast({{ dbt.dateadd('month', -12, 'period_end') }} as date) as current_start,
        cast({{ dbt.dateadd('month', -24, 'period_end') }} as date) as previous_start
    from last_sale
)

select
    homes.*,
    case when transaction_date >= current_start then 'current' else 'previous' end as period,
    previous_start,
    current_start,
    period_end
from homes
cross join periods
where transaction_date >= previous_start and transaction_date < period_end
