with employer_positions as (
    select
        job_family,
        market_region,
        employer_name,
        sum(total_worker_positions) as positions
    from fct_lca_latest
    where is_certified
    group by 1, 2, 3
), ranked as (
    select
        *,
        row_number() over (
            partition by job_family, market_region order by positions desc
        ) as employer_rank,
        sum(positions) over (partition by job_family, market_region) as market_positions
    from employer_positions
)
select
    job_family,
    market_region,
    round(sum(case when employer_rank <= 10 then positions else 0 end) / max(market_positions) * 100, 1)
        as top_10_position_share_pct
from ranked
group by 1, 2
order by top_10_position_share_pct desc;
