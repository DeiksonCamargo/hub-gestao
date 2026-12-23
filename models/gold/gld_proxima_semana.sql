-- O que já se sabia, no fechamento de cada semana, sobre a semana seguinte: tudo o que segue aberto
-- com prazo até o fim dela, mais as solicitações sem prazo. É a mesma regra do planejado, vista antes.
select
    g.semana,
    v.item_id,
    v.tipo,
    v.titulo,
    coalesce(e.empresa, 'Interno') as empresa,
    v.comite,
    v.squad,
    v.responsavel,
    v.prazo,
    v.prioridade,
    v.andamento
from {{ ref('gld_semanas') }} as g
inner join {{ ref('slv_itens_versoes') }} as v
    on v.visto_em <= g.fechamento
    and (v.valido_ate is null or v.valido_ate > g.fechamento)
    and not v.concluido
    and coalesce(v.prazo <= g.fim + 7, v.tipo = 'solicitacao')
left join {{ ref('slv_empresas') }} as e using (empresa_id)
