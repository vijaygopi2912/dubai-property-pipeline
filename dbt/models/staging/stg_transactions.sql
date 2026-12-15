-- One row per row in the new files: tidy text, real dates and real numbers. Nothing is dropped here.
select
    nullif(trim(transaction_number), '') as transaction_number,
    {{ parse_date('trim(transaction_date)') }} as transaction_date,
    trim(transaction_type) as transaction_type,
    trim(registration_type) as registration_type,
    trim(usage) as usage,
    nullif(upper(trim(area)), '') as area,
    trim(property_type) as property_type,
    trim(property_sub_type) as property_sub_type,
    coalesce(nullif(trim(room_s), ''), 'Not stated') as rooms,
    {{ dbt.safe_cast("replace(amount, ',', '')", api.Column.translate_type('numeric')) }} as amount_aed,
    {{ dbt.safe_cast("replace(transaction_size_sq_m, ',', '')", api.Column.translate_type('numeric')) }} as size_sqm,
    trim(master_project) as master_project,
    trim(project) as project,
    lower(trim(transaction_type)) like 'sale%' as is_sale,
    lower(source_file) like '%simulated%' as is_simulated,
    source_file
from {{ source('raw', 'landing') }}
