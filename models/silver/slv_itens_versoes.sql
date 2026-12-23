-- Entregas, solicitações e ações de comitê no mesmo formato: é o que entra no planejamento da semana.
select
    'E-' || e.entrega_id            as item_id,
    'entrega'                       as tipo,
    e.nome                          as titulo,
    e.empresa_id,
    d.squad,
    e.responsavel,
    e.prazo,
    e.entregue_em is not null       as concluido,
    false                           as aguardando_cliente,
    case when e.entregue_em is null then 'a fazer' else 'concluído' end as andamento,
    null                            as comite,
    null                            as prioridade,
    e.visto_em,
    e.valido_ate
from {{ ref('slv_entregas_versoes') }} as e
left join {{ ref('slv_departamentos') }} as d on d.fonte = 'acessorias' and d.departamento_id = e.departamento_id

union all

select
    'S-' || s.solicitacao_id,
    'solicitacao',
    s.assunto,
    s.empresa_id,
    d.squad,
    s.responsavel,
    s.prazo,
    s.finalizada_em is not null,
    s.status = 'Cliente',
    case s.status when 'Nova' then 'a fazer' when 'Resolvendo' then 'em andamento'
                  when 'Cliente' then 'aguardando cliente' else 'concluído' end,
    null,
    s.prioridade,
    s.visto_em,
    s.valido_ate
from {{ ref('slv_solicitacoes_versoes') }} as s
left join {{ ref('slv_departamentos') }} as d on d.fonte = 'acessorias' and d.departamento_id = s.departamento_id

union all

select
    'C-' || a.acao_id,
    'acao',
    a.titulo,
    null,
    d.squad,
    a.responsavel,
    a.prazo,
    a.concluida_em is not null,
    false,
    case when a.situacao = 'concluída' then 'concluído' else a.situacao end,
    a.comite,
    null,
    a.visto_em,
    a.valido_ate
from {{ ref('slv_acoes_versoes') }} as a
left join {{ ref('slv_departamentos') }} as d on d.fonte = 'acessorias' and d.departamento_id = a.departamento_id
