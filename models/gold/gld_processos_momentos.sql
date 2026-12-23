-- Em que etapa cada processo estava em cada momento, e há quantos dias úteis não andava.
select
    m.semana,
    m.ordem,
    m.momento,
    p.processo_id,
    p.passo,
    p.concluido_em is not null as concluido,
    floor({{ minutos_uteis('p.atualizado_em', 'm.momento') }}
          / (60 * ({{ var('fecha') }} - {{ var('abre') }})))::int as dias_parado
from {{ ref('gld_momentos') }} as m
inner join {{ ref('slv_processos_versoes') }} as p
    on p.visto_em <= m.momento
    and (p.valido_ate is null or p.valido_ate > m.momento)
