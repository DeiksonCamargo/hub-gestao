select distinct on ((item ->> 'id')::int)
    (item ->> 'id')::int as agente_id,
    item ->> 'name'      as agente
from ({{ bronze_itens('huggy', 'agents') }}) as i
order by (item ->> 'id')::int, referencia_em desc, id_resposta desc
