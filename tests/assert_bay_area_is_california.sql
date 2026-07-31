select case_number
from {{ ref('fct_lca_latest') }}
where is_bay_area and worksite_state <> 'CA'
