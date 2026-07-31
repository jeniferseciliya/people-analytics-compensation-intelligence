select
    job_family,
    market_region,
    employer_name,
    count(*) as certified_filings,
    sum(total_worker_positions) as certified_positions,
    round(median(case when is_salary_valid then salary_floor_annualized end), 0)
        as median_salary_floor
from {{ ref('fct_lca_latest') }}
where is_certified
group by 1, 2, 3
