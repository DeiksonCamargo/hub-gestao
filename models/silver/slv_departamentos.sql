-- Cada ferramenta tem os próprios códigos de departamento; o seed diz a qual squad pertencem.
with todos as (
    select 'acessorias' as fonte, (item ->> 'ID')::int as departamento_id, item ->> 'Nome' as departamento,
           referencia_em, id_resposta
    from ({{ bronze_itens('acessorias', 'departments') }}) as a
    union all
    select 'huggy', (item ->> 'id')::int, item ->> 'name', referencia_em, id_resposta
    from ({{ bronze_itens('huggy', 'departments') }}) as h
),

atuais as (
    select distinct on (fonte, departamento_id) *
    from todos
    order by fonte, departamento_id, referencia_em desc, id_resposta desc
)

select a.fonte, a.departamento_id, a.departamento, s.squad
from atuais as a
left join {{ ref('squads') }} as s using (fonte, departamento_id)
