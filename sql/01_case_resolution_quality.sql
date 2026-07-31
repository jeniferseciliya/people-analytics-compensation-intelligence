select
    count(*) as disclosure_rows,
    count(distinct case_number) as distinct_cases,
    count(*) - count(distinct case_number) as rows_above_case_grain,
    min(decision_date) as first_decision,
    max(decision_date) as last_decision
from stg_lca_cases;
