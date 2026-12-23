with lidas as (
    select
        (item ->> 'SolID')::int                                                        as solicitacao_id,
        (item ->> 'EmpID')::int                                                        as empresa_id,
        item ->> 'SolAssunto'                                                          as assunto,
        item ->> 'SolTipo'                                                             as tipo,
        item ->> 'SolPrioridade'                                                       as prioridade,
        item ->> 'SolStatus'                                                           as status,
        (item ->> 'DptoID')::int                                                       as departamento_id,
        item -> 'SolOfficeResp' ->> 0                                                  as responsavel,
        to_timestamp(nullif(item ->> 'SolDHAbertura', ''), 'DD/MM/YYYY HH24:MI:SS')::timestamp    as aberta_em,
        to_date(nullif(item ->> 'SolDTPrazo', ''), 'DD/MM/YYYY')                       as prazo,
        to_timestamp(nullif(item ->> 'SolDHFinalizacao', ''), 'DD/MM/YYYY HH24:MI:SS')::timestamp as finalizada_em,
        to_timestamp(nullif(item ->> 'SolDHUAt', ''), 'DD/MM/YYYY HH24:MI:SS')::timestamp         as atualizada_em,
        referencia_em                                                                  as visto_em,
        id_resposta
    from ({{ bronze_itens('acessorias', 'requests') }}) as i
),

{{ versoes('lidas', 'solicitacao_id', ['empresa_id', 'assunto', 'tipo', 'prioridade', 'status', 'departamento_id',
                                       'responsavel', 'aberta_em', 'prazo', 'finalizada_em', 'atualizada_em']) }}
