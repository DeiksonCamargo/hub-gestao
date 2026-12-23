-- Tempo em horário útil. Usa as datas do atendimento, e não a situação, porque a lista oficial de
-- situações está vazia na documentação (decisão 0001).
with referencia as (
    select max(fechamento) as ate from {{ ref('gld_semanas') }}
),

unidos as (
    select
        'S-' || s.solicitacao_id as item_id, 'solicitacao' as tipo, d.squad, s.responsavel,
        s.aberta_em as inicio, s.finalizada_em as fim, false as desistiu,
        {{ var('meta_solicitacao_min') }} as meta
    from {{ ref('slv_solicitacoes_versoes') }} as s
    left join {{ ref('slv_departamentos') }} as d on d.fonte = 'acessorias' and d.departamento_id = s.departamento_id
    where s.valido_ate is null

    union all

    select
        'A-' || a.atendimento_id, 'atendimento', d.squad, g.agente,
        a.aberto_em, coalesce(a.atendido_em, a.encerrado_em), a.atendido_em is null and a.encerrado_em is not null,
        {{ var('meta_atendimento_min') }}
    from {{ ref('slv_atendimentos_versoes') }} as a
    left join {{ ref('slv_departamentos') }} as d on d.fonte = 'huggy' and d.departamento_id = a.departamento_id
    left join {{ ref('slv_agentes') }} as g on g.agente_id = a.agente_id
    where a.valido_ate is null
),

medidos as (
    select u.*, {{ minutos_uteis('u.inicio', 'coalesce(u.fim, r.ate)') }} as minutos
    from unidos as u
    cross join referencia as r
)

select
    item_id,
    tipo,
    squad,
    responsavel,
    inicio,
    fim,
    date_trunc('week', inicio)::date as semana,
    extract(hour from inicio)::int   as hora,
    minutos,
    meta,
    case
        when desistiu then 'sem atendimento'
        when minutos > meta then 'estourou'
        when fim is null then 'em andamento'
        else 'cumpriu'
    end as resultado
from medidos
