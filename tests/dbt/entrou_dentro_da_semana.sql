-- O que entrou depois foi visto entre o corte e o fechamento; o planejado não tem essa data.
select i.semana, i.item_id
from {{ ref('gld_kickoff_itens') }} as i
inner join {{ ref('gld_semanas') }} as s using (semana)
where (i.origem = 'planejado' and i.entrou_em is not null)
   or (i.origem = 'entrou depois' and not coalesce(i.entrou_em > s.corte and i.entrou_em <= s.fechamento, false))
