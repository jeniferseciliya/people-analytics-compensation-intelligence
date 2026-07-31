select
    job_family,
    market_region,
    count(*) as certified_filings,
    sum(total_worker_positions) as certified_positions,
    round(median(salary_floor_annualized), 0) as median_salary_floor,
    round(quantile_cont(salary_floor_annualized, 0.25), 0) as salary_floor_p25,
    round(quantile_cont(salary_floor_annualized, 0.75), 0) as salary_floor_p75,
    round(median(salary_premium_pct) * 100, 1) as median_premium_pct,
    round(avg(case when salary_premium_pct <= 0.02 then 1 else 0 end) * 100, 1)
        as low_premium_share_pct
from {{ ref('fct_lca_latest') }}
where is_certified and is_salary_valid
group by 1, 2
