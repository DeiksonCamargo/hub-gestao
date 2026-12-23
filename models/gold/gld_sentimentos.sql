-- Conversas encerradas até o fechamento de cada semana, pela semana em que chegaram.
select
    g.semana,
    d.squad,
    t.sentimento,
    count(*) as conversas
from {{ ref('slv_sentimentos') }} as t
inner join {{ ref('slv_atendimentos_versoes') }} as a on a.atendimento_id = t.atendimento_id and a.valido_ate is null
inner join {{ ref('gld_semanas') }} as g on g.semana = date_trunc('week', a.aberto_em)::date
left join {{ ref('slv_departamentos') }} as d on d.fonte = 'huggy' and d.departamento_id = a.departamento_id
where a.encerrado_em <= g.fechamento
group by g.semana, d.squad, t.sentimento
