{#
  Fica só com as linhas em que algo mudou desde a carga anterior e fecha o intervalo de validade.
  O estado num instante é a versão com visto_em <= instante < valido_ate (nulo = ainda vale).
#}
{% macro versoes(relacao, chave, campos) %}
marcadas as (
    select
        *,
        row_number() over por_item = 1
        or ({{ campos | join(', ') }}) is distinct from
           ({% for c in campos %}lag({{ c }}) over por_item{% if not loop.last %}, {% endif %}{% endfor %}) as mudou
    from {{ relacao }}
    window por_item as (partition by {{ chave }} order by visto_em, id_resposta)
)

select
    {{ chave }},
    {{ campos | join(',\n    ') }},
    visto_em,
    lead(visto_em) over (partition by {{ chave }} order by visto_em) as valido_ate
from marcadas
where mudou
{% endmacro %}
