-- O último momento do quadro tem que contar a mesma história do fechamento.
select i.semana, i.item_id, i.concluido, m.andamento
from {{ ref('gld_kickoff_itens') }} as i
left join (
    select distinct on (semana, item_id) * from {{ ref('gld_kickoff_momentos') }} order by semana, item_id, ordem desc
) as m using (semana, item_id)
where m.item_id is null
   or i.concluido <> (m.andamento = 'concluído')
   or i.prazo is distinct from m.prazo
