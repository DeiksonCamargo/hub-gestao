-- Toda semana tem uma linha por squad, mesmo sem item.
with squads as (
    select distinct squad from {{ ref('squads') }}
),

contagens as (
    select
        s.semana,
        q.squad,
        count(*) filter (where i.origem = 'planejado')                      as planejado,
        count(*) filter (where i.origem = 'planejado' and i.concluido)      as planejado_concluido,
        count(*) filter (where i.origem = 'entrou depois')                  as depois,
        count(*) filter (where i.origem = 'entrou depois' and i.concluido)  as depois_concluido,
        count(*) filter (where i.veio_da_anterior)                          as veio_da_anterior
    from {{ ref('gld_semanas') }} as s
    cross join squads as q
    left join {{ ref('gld_kickoff_itens') }} as i on i.semana = s.semana and i.squad = q.squad
    group by s.semana, q.squad
)

select
    *,
    round(100.0 * planejado_concluido / nullif(planejado, 0), 1)    as pct_planejado,
    round(100.0 * depois_concluido / nullif(depois, 0), 1)          as pct_depois,
    round(100.0 * depois / nullif(planejado + depois, 0), 1)        as pct_entrou_depois
from contagens
