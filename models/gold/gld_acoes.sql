-- Ações dos comitês com as datas em que cada situação foi vista.
select
    'C-' || a.acao_id                                          as item_id,
    a.comite,
    max(a.titulo)                                              as titulo,
    max(a.responsavel) filter (where a.valido_ate is null)     as responsavel,
    max(d.squad) filter (where a.valido_ate is null)           as squad,
    max(a.prazo) filter (where a.valido_ate is null)           as prazo,
    min(a.visto_em)                                            as criada_em,
    min(a.visto_em) filter (where a.situacao = 'em andamento') as iniciada_em,
    min(a.visto_em) filter (where a.concluida_em is not null)  as concluida_em
from {{ ref('slv_acoes_versoes') }} as a
left join {{ ref('slv_departamentos') }} as d on d.fonte = 'acessorias' and d.departamento_id = a.departamento_id
group by a.acao_id, a.comite
