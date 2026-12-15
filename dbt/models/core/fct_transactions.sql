-- One row per transaction, kept for good. New numbers are added; known numbers are updated.
{{ config(
    materialized='incremental',
    incremental_strategy='merge',
    unique_key='transaction_number',
    full_refresh=false
) }}

with newest_version as (
    select *
    from {{ ref('stg_transactions') }}
    where true
    -- Two new files can hold the same transaction: the later file name wins.
    qualify row_number() over (partition by transaction_number order by source_file desc) = 1
)

select n.*
from newest_version as n
{% if is_incremental() %}
left join {{ this }} as existing on n.transaction_number = existing.transaction_number
-- An older file loaded late must not overwrite a newer correction.
where existing.source_file is null or n.source_file >= existing.source_file
{% endif %}
