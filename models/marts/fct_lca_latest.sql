with ranked as (
    select
        *,
        row_number() over (
            partition by case_number
            order by
                decision_date desc,
                case
                    when case_status = 'Certified - Withdrawn' then 4
                    when case_status = 'Withdrawn' then 3
                    when case_status = 'Denied' then 2
                    when case_status = 'Certified' then 1
                    else 0
                end desc,
                source_file desc
        ) as determination_rank
    from {{ ref('stg_lca_cases') }}
)

select * exclude (determination_rank)
from ranked
where determination_rank = 1
