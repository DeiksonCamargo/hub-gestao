{% test chave_unica(model, colunas) %}
select {{ colunas | join(', ') }} from {{ model }}
group by {{ colunas | join(', ') }} having count(*) > 1
{% endtest %}
