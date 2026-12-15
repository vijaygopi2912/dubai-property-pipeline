-- One row per area: how much sales value changed, and how much of that is volume, price and mix.
with totals as (
    select
        area,
        min(previous_start) as previous_start,
        min(current_start) as current_start,
        min(period_end) as period_end,
        {{ dbt.bool_or('is_simulated') }} as is_simulated,
        sum(case when period = 'previous' then 1 else 0 end) as sales_previous,
        sum(case when period = 'current' then 1 else 0 end) as sales_current,
        sum(case when period = 'previous' then amount_aed else 0 end) as value_previous_aed,
        sum(case when period = 'current' then amount_aed else 0 end) as value_current_aed,
        {{ median("case when period = 'previous' then price_per_sqm end") }} as median_price_previous,
        {{ median("case when period = 'current' then price_per_sqm end") }} as median_price_current
    from {{ ref('int_home_sales') }}
    group by area
),

like_for_like as (
    -- Average price change of the comparable home types, weighted by last year's sales value.
    select
        area,
        sum(case when is_comparable then value_previous_aed * price_change end)
            / sum(case when is_comparable then value_previous_aed end) as price_change,
        sum(case when is_comparable then value_previous_aed else 0 end)
            / nullif(sum(value_previous_aed), 0) as comparable_share
    from {{ ref('int_home_type_prices') }}
    group by area
),

effects as (
    select
        totals.*,
        like_for_like.price_change as like_for_like_price_change,
        coalesce(like_for_like.comparable_share, 0) as comparable_share,
        value_current_aed - value_previous_aed as value_change_aed,
        -- Extra sales, each at last year's average sale value.
        (sales_current - sales_previous) * value_previous_aed / nullif(sales_previous, 0) as volume_effect_aed,
        -- This year's sales at last year's average sale value, times the like-for-like price change.
        sales_current * value_previous_aed / nullif(sales_previous, 0)
            * like_for_like.price_change as price_effect_aed
    from totals
    inner join like_for_like on totals.area = like_for_like.area
),

with_mix as (
    select
        *,
        -- What is left: larger, smaller or different types of homes were sold.
        value_change_aed - volume_effect_aed - price_effect_aed as mix_effect_aed
    from effects
)

select
    area,
    is_simulated,
    previous_start,
    current_start,
    period_end,
    sales_previous,
    sales_current,
    round(sales_current / nullif(sales_previous, 0) - 1, 6) as sales_count_change,
    round(median_price_previous, 0) as median_price_previous,
    round(median_price_current, 0) as median_price_current,
    round(median_price_current / median_price_previous - 1, 6) as median_price_change,
    round(like_for_like_price_change, 6) as like_for_like_price_change,
    round(comparable_share, 6) as comparable_share,
    value_previous_aed,
    value_current_aed,
    value_change_aed,
    round(value_current_aed / nullif(value_previous_aed, 0) - 1, 6) as value_change,
    round(volume_effect_aed, 0) as volume_effect_aed,
    round(price_effect_aed, 0) as price_effect_aed,
    round(mix_effect_aed, 0) as mix_effect_aed,
    case
        when price_effect_aed is null then 'too few sales to say'
        when value_change_aed <= 0 then 'not growing'
        when volume_effect_aed >= price_effect_aed and volume_effect_aed >= mix_effect_aed then 'more sales'
        when price_effect_aed >= mix_effect_aed then 'higher prices'
        else 'different homes sold'
    end as main_driver,
    least(sales_previous, sales_current) < {{ var('min_area_sales') }}
        or comparable_share < 0.5 as has_few_sales
from with_mix
