select distinct on ((item ->> 'ID')::int)
    (item ->> 'ID')::int    as empresa_id,
    item ->> 'Fantasia'     as empresa,
    item ->> 'Regime'       as regime,
    item ->> 'UF'           as uf
from ({{ bronze_itens('acessorias', 'companies') }}) as i
order by (item ->> 'ID')::int, referencia_em desc, id_resposta desc
