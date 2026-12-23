{# Cada item tem exatamente uma versão vigente e nenhuma versão com intervalo vazio. #}
{% test uma_versao_vigente(model, chave) %}
select {{ chave }} from {{ model }}
group by {{ chave }}
having count(*) filter (where valido_ate is null) <> 1
    or bool_or(valido_ate <= visto_em)
{% endtest %}
