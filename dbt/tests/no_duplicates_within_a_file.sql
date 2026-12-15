-- The same transaction number twice in one file: which row is right? Stop and ask.
select source_file, transaction_number, count(*) as times_seen
from {{ ref('stg_transactions') }}
group by source_file, transaction_number
having count(*) > 1
