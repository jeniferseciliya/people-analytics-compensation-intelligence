select case_number
from {{ ref('fct_lca_latest') }}
where is_salary_valid
  and salary_floor_annualized + 1 < prevailing_wage_annualized
