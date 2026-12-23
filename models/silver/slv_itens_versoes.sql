-- Entregas e solicitações no mesmo formato: é o que entra no planejamento da semana.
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
    s.visto_em,
    s.valido_ate
from {{ ref('slv_solicitacoes_versoes') }} as s
left join {{ ref('slv_departamentos') }} as d on d.fonte = 'acessorias' and d.departamento_id = s.departamento_id
