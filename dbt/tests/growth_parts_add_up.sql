-- Volume + price + mix must equal the change in sales value (2 AED allowed for rounding).
select area, value_change_aed, volume_effect_aed, price_effect_aed, mix_effect_aed
from {{ ref('mart_area_growth') }}
where abs(value_change_aed - volume_effect_aed - price_effect_aed - mix_effect_aed) > 2
