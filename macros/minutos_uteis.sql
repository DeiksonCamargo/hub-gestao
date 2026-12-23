{# Minutos de expediente entre dois instantes, sem noite, fim de semana nem feriado. #}
{% macro minutos_uteis(inicio, fim) %}
(
    select round(coalesce(sum(greatest(0, extract(epoch from
        least({{ fim }}, d + interval '{{ var("fecha") }} hours')
        - greatest({{ inicio }}, d + interval '{{ var("abre") }} hours')))), 0) / 60.0, 1)
    from generate_series(date_trunc('day', {{ inicio }}), {{ fim }}, interval '1 day') as d
    where extract(isodow from d) < 6
      and d::date not in (select f.data from {{ ref('feriados') }} as f)
)
{% endmacro %}
