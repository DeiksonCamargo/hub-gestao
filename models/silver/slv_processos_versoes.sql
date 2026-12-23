-- Uma linha por etapa vencida em cada processo.
with lidas as (
    select
        (item ->> 'id')::int                 as processo_id,
        item ->> 'tipo'                      as tipo,
        (item ->> 'empresa_id')::int         as empresa_id,
        item ->> 'responsavel'               as responsavel,
        (item ->> 'departamento_id')::int    as departamento_id,
        item -> 'passos'                     as passos,
        (item ->> 'passo')::int              as passo,
        (item ->> 'iniciado_em')::timestamp  as iniciado_em,
        (item ->> 'concluido_em')::timestamp as concluido_em,
        (item ->> 'atualizado_em')::timestamp as atualizado_em,
        referencia_em                        as visto_em,
        id_resposta
    from ({{ bronze_itens('interno', 'processos') }}) as i
),

{{ versoes('lidas', 'processo_id', ['tipo', 'empresa_id', 'responsavel', 'departamento_id', 'passos', 'passo',
                                    'iniciado_em', 'concluido_em', 'atualizado_em']) }}
