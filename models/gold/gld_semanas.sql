-- Corte no primeiro dia útil da semana e fechamento no último (decisão 0004).
with dias as (
    select d::date as dia, date_trunc('week', d)::date as semana
    from generate_series('{{ var("primeira_semana") }}'::date,
                         '{{ var("ultima_semana") }}'::date + 6, interval '1 day') as d
)

select
    semana,
    semana + 4 as fim,
    min(dia) + interval '{{ var("hora_corte") }} hours'      as corte,
    max(dia) + interval '{{ var("hora_fechamento") }} hours' as fechamento
from dias
where extract(isodow from dia) < 6
  and dia not in (select f.data from {{ ref('feriados') }} as f)
group by semana
