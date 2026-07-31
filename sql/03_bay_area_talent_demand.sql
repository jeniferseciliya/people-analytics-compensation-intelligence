select
    job_family,
    count(*) as certified_filings,
    sum(total_worker_positions) as certified_positions,
    sum(case when employment_action = 'New employment' then total_worker_positions else 0 end)
        as new_employment_positions,
    round(median(case when is_salary_valid then salary_floor_annualized end), 0)
        as median_salary_floor
from fct_lca_latest
where is_certified and is_bay_area
group by 1
order by certified_positions desc;
