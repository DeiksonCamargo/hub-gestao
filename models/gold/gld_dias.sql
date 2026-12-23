-- Movimento de cada dia útil por squad. O que caiu em dia sem expediente conta no dia útil seguinte.
-- Entregas ficam no mês do prazo: o que saiu adiantado conta no primeiro dia útil desse mês.
with dias as (
    select d::date as dia
    from generate_series(date_trunc('month', '{{ var("primeira_semana") }}'::date),
                         date_trunc('month', '{{ var("ultima_semana") }}'::date) + interval '1 month - 1 day',
                         interval '1 day') as d
    where extract(isodow from d) < 6
      and d::date not in (select f.data from {{ ref('feriados') }} as f)
),

entregas as (
    select
        d.squad,
        e.prazo,
        -- greatest ignora nulo: sem o case, o que não saiu contaria como entregue no começo do mês
        case when e.entregue_em is not null
             then greatest(e.entregue_em, date_trunc('month', e.prazo)::date) end as saiu_em
    from {{ ref('slv_entregas_versoes') }} as e
    left join {{ ref('slv_departamentos') }} as d on d.fonte = 'acessorias' and d.departamento_id = e.departamento_id
    where e.valido_ate is null
),

solicitacoes as (
    select d.squad, s.aberta_em::date as aberta_em, s.finalizada_em::date as finalizada_em
    from {{ ref('slv_solicitacoes_versoes') }} as s
    left join {{ ref('slv_departamentos') }} as d on d.fonte = 'acessorias' and d.departamento_id = s.departamento_id
    where s.valido_ate is null
),

fatos as (
    select squad, prazo as data, 'prevista' as fato from entregas
    union all
    select squad, saiu_em, 'entregue' from entregas
    where date_trunc('month', saiu_em) = date_trunc('month', prazo)
    union all
    select squad, aberta_em, 'aberta' from solicitacoes
    union all
    select squad, finalizada_em, 'finalizada' from solicitacoes where finalizada_em is not null
),

no_dia as (
    select f.squad, f.fato, (select min(d.dia) from dias as d where d.dia >= f.data) as dia
    from fatos as f
    where f.data >= date_trunc('month', '{{ var("primeira_semana") }}'::date)
)

select
    d.dia,
    q.squad,
    count(*) filter (where n.fato = 'prevista')   as previstas,
    count(*) filter (where n.fato = 'entregue')   as entregues,
    count(*) filter (where n.fato = 'aberta')     as abertas,
    count(*) filter (where n.fato = 'finalizada') as finalizadas
from dias as d
cross join (select distinct squad from {{ ref('squads') }}) as q
left join no_dia as n on n.dia = d.dia and n.squad = q.squad
group by d.dia, q.squad
