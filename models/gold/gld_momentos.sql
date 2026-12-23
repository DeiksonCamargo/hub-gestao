-- Os instantes em que o quadro pode ser visto: corte, fim de cada dia e fechamento (decisão 0005).
with instantes as (
    select semana, corte as momento from {{ ref('gld_semanas') }}
    union
    select semana, fechamento from {{ ref('gld_semanas') }}
    union
    select s.semana, d + interval '{{ var("fecha") }} hours'
    from {{ ref('gld_semanas') }} as s
    cross join lateral generate_series(date_trunc('day', s.corte), s.fechamento, interval '1 day') as d
    where d + interval '{{ var("fecha") }} hours' < s.fechamento
)

select
    semana,
    row_number() over (partition by semana order by momento) as ordem,
    momento
from instantes
