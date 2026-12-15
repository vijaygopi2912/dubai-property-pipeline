-- One row per home sale in the two periods, for Power BI.
select
    transaction_number,
    transaction_date,
    area,
    home_type,
    property_sub_type,
    rooms,
    registration_type,
    amount_aed,
    size_sqm,
    round(price_per_sqm, 2) as price_per_sqm,
    period,
    is_simulated
from {{ ref('int_home_sales') }}
