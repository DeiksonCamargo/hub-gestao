-- O resumo por squad tem que somar exatamente os itens da semana.
select s.semana, s.itens, i.itens as esperado
from (select semana, sum(planejado + depois) as itens from {{ ref('gld_semana_squad') }} group by semana) as s
full join (select semana, count(*) as itens from {{ ref('gld_kickoff_itens') }} group by semana) as i using (semana)
where s.itens is distinct from i.itens
