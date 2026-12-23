-- Ações dos comitês, do sistema interno (decisão 0005).
with lidas as (
    select
        (item ->> 'id')::int              as acao_id,
        item ->> 'comite'                 as comite,
        item ->> 'titulo'                 as titulo,
        item ->> 'responsavel'            as responsavel,
        (item ->> 'departamento_id')::int as departamento_id,
        (item ->> 'prazo')::date          as prazo,
        item ->> 'situacao'               as situacao,
        (item ->> 'criada_em')::timestamp    as criada_em,
        (item ->> 'concluida_em')::timestamp as concluida_em,
        referencia_em                     as visto_em,
        id_resposta
    from ({{ bronze_itens('interno', 'acoes') }}) as i
),

{{ versoes('lidas', 'acao_id', ['comite', 'titulo', 'responsavel', 'departamento_id', 'prazo', 'situacao',
                                'criada_em', 'concluida_em']) }}
