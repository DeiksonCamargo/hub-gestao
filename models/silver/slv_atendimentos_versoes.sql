with lidas as (
    select
        (item ->> 'id')::int                as atendimento_id,
        (item ->> 'departmentId')::int      as departamento_id,
        (item ->> 'agentId')::int           as agente_id,
        item ->> 'situation'                as situacao,
        (item ->> 'createdAt')::timestamp   as aberto_em,
        (item ->> 'attendedAt')::timestamp  as atendido_em,
        (item ->> 'closedAt')::timestamp    as encerrado_em,
        referencia_em                       as visto_em,
        id_resposta
    from ({{ bronze_itens('huggy', 'chats') }}) as i
),

{{ versoes('lidas', 'atendimento_id', ['departamento_id', 'agente_id', 'situacao', 'aberto_em', 'atendido_em', 'encerrado_em']) }}
