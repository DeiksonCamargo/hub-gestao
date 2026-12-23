-- A última versão de cada ata: agendada ou realizada, com pautas e decisões.
select distinct on ((item ->> 'id')::int)
    (item ->> 'id')::int           as ata_id,
    item ->> 'tipo'                as tipo,
    item ->> 'grupo'               as grupo,
    item ->> 'titulo'              as titulo,
    (item ->> 'inicio')::timestamp as inicio,
    item ->> 'situacao'            as situacao,
    item -> 'participantes'        as participantes,
    (item ->> 'duracao_min')::int  as duracao_min,
    item -> 'pautas'               as pautas
from ({{ bronze_itens('interno', 'atas') }}) as i
order by (item ->> 'id')::int, referencia_em desc, id_resposta desc
