-- Median price of the same type of home, in the same area, in both years.
with by_type as (
    select
        area,
        home_type,
        sum(case when period = 'previous' then 1 else 0 end) as sales_previous,
        sum(case when period = 'current' then 1 else 0 end) as sales_current,
        sum(case when period = 'previous' then amount_aed else 0 end) as value_previous_aed,
        {{ median("case when period = 'previous' then price_per_sqm end") }} as median_price_previous,
        {{ median("case when period = 'current' then price_per_sqm end") }} as median_price_current
    from {{ ref('int_home_sales') }}
    group by area, home_type
)

select
    *,
    sales_previous >= {{ var('min_segment_sales') }}
        and sales_current >= {{ var('min_segment_sales') }} as is_comparable,
    median_price_current / median_price_previous - 1 as price_change
from by_type
