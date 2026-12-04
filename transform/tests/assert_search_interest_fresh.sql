{{ config(severity='warn') }}
-- Search interest is re-read about quarterly (python ingestion/search_interest_refresh.py, docs/search_interest_plan.md). Warn past 120 days.
select max(cast(exported_on as date)) as last_export
from {{ ref('search_interest') }}
having max(cast(exported_on as date)) < current_date - 120
