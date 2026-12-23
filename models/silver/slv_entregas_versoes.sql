-- EntID identifica a entrega; ID, dentro de Config, é a obrigação de origem (decisão 0001).
with lidas as (
    select
        (e -> 'Config' ->> 'EntID')::int                       as entrega_id,
        (item ->> 'ID')::int                                   as empresa_id,
        e ->> 'Nome'                                           as nome,
        e -> 'Config' ->> 'Tipo'                               as tipo,
        (e -> 'Config' ->> 'DptoID')::int                      as departamento_id,
        nullif(e -> 'Config' ->> 'RespPrazo', '')              as responsavel,
        nullif(e ->> 'EntDtPrazo', '0000-00-00')::date         as prazo,
        nullif(e ->> 'EntDtEntrega', '0000-00-00')::date       as entregue_em,
        referencia_em                                          as visto_em,
        id_resposta
    from ({{ bronze_itens('acessorias', 'deliveries') }}) as i
    cross join lateral jsonb_array_elements(item -> 'Entregas') as e
),

{{ versoes('lidas', 'entrega_id', ['empresa_id', 'nome', 'tipo', 'departamento_id', 'responsavel', 'prazo', 'entregue_em']) }}
