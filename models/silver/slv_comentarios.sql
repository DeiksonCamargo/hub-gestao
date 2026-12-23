select distinct on ((item ->> 'id')::int)
    (item ->> 'id')::int       as comentario_id,
    item ->> 'item'            as item_id,
    item ->> 'autor'           as autor,
    item ->> 'texto'           as texto,
    (item ->> 'em')::timestamp as comentado_em
from ({{ bronze_itens('interno', 'comentarios') }}) as i
order by (item ->> 'id')::int, referencia_em desc, id_resposta desc
