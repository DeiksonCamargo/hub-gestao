-- Como cada item da semana estava em cada momento. O que entrou depois só aparece a partir da entrada.
select
    i.semana,
    i.item_id,
    m.ordem,
    m.momento,
    v.andamento,
    v.prazo,
    v.responsavel
from {{ ref('gld_kickoff_itens') }} as i
inner join {{ ref('gld_momentos') }} as m
    on m.semana = i.semana
    and (i.entrou_em is null or i.entrou_em <= m.momento)
inner join {{ ref('slv_itens_versoes') }} as v
    on v.item_id = i.item_id
    and v.visto_em <= m.momento
    and (v.valido_ate is null or v.valido_ate > m.momento)
