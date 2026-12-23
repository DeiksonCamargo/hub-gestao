-- Solicitações abertas no fechamento de cada semana, com os dias úteis desde a última atualização.
with abertas as (
    select
        g.semana,
        'S-' || s.solicitacao_id as item_id,
        s.assunto                as titulo,
        e.empresa,
        d.squad,
        s.responsavel,
        s.status,
        s.aberta_em,
        s.atualizada_em,
        floor({{ minutos_uteis('s.atualizada_em', 'g.fechamento') }}
              / (60 * ({{ var('fecha') }} - {{ var('abre') }})))::int as dias_parada
    from {{ ref('gld_semanas') }} as g
    inner join {{ ref('slv_solicitacoes_versoes') }} as s
        on s.visto_em <= g.fechamento
        and (s.valido_ate is null or s.valido_ate > g.fechamento)
        and s.finalizada_em is null
    left join {{ ref('slv_empresas') }} as e using (empresa_id)
    left join {{ ref('slv_departamentos') }} as d on d.fonte = 'acessorias' and d.departamento_id = s.departamento_id
)

select
    *,
    dias_parada > {{ var('parada_dias') }} as esquecida
from abertas
