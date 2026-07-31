select
    market_region,
    count(*) as certified_filings,
    sum(total_worker_positions) as certified_positions,
    round(median(salary_floor_annualized), 0) as median_salary_floor,
    round(quantile_cont(salary_floor_annualized, 0.25), 0) as salary_floor_p25,
    round(quantile_cont(salary_floor_annualized, 0.75), 0) as salary_floor_p75,
    round(median(salary_premium_pct) * 100, 1) as median_prevailing_wage_premium_pct
from fct_lca_latest
where is_certified
  and is_salary_valid
  and job_family = 'People & Talent'
group by 1
order by median_salary_floor desc;
