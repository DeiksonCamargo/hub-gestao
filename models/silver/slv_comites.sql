select distinct on (item ->> 'id')
    item ->> 'id'       as comite,
    item ->> 'nome'     as nome,
    item ->> 'objetivo' as objetivo,
    item -> 'membros'   as membros
from ({{ bronze_itens('interno', 'comites') }}) as i
order by item ->> 'id', referencia_em desc, id_resposta desc
