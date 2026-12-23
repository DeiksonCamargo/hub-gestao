-- Uma linha por item em cada semana de que ele participou.
with candidatas as (
    -- versões vivas em algum momento entre o corte e o fechamento
    select
        s.semana, s.fim, s.corte, s.fechamento,
        v.*,
        v.visto_em <= s.corte as valia_no_corte,
        coalesce(v.valido_ate > s.fechamento, true) as vale_no_fechamento,
        coalesce(v.prazo <= s.fim, v.tipo = 'solicitacao') as e_da_semana
    from {{ ref('gld_semanas') }} as s
    inner join {{ ref('slv_itens_versoes') }} as v
        on v.visto_em <= s.fechamento
        and (v.valido_ate is null or v.valido_ate > s.corte)
),

origens as (
    select
        semana,
        item_id,
        coalesce(bool_or(valia_no_corte and concluido), false)                     as pronto_no_corte,
        coalesce(bool_or(valia_no_corte and not concluido and e_da_semana), false) as planejado,
        min(visto_em) filter (where not valia_no_corte and e_da_semana)            as entrou_em
    from candidatas
    group by semana, item_id
),

itens as (
    select
        c.semana,
        c.item_id,
        c.tipo,
        c.titulo,
        coalesce(e.empresa, 'Interno') as empresa,
        c.comite,
        c.prioridade,
        c.squad,
        c.responsavel,
        c.prazo,
        case when o.planejado then 'planejado' else 'entrou depois' end as origem,
        case when not o.planejado then o.entrou_em end                 as entrou_em,
        c.concluido,
        c.aguardando_cliente,
        c.fim,
        c.fechamento
    from candidatas as c
    inner join origens as o using (semana, item_id)
    left join {{ ref('slv_empresas') }} as e using (empresa_id)
    where c.vale_no_fechamento
      and not o.pronto_no_corte
      and (o.planejado or o.entrou_em is not null)
)

select
    semana,
    item_id,
    tipo,
    titulo,
    empresa,
    comite,
    prioridade,
    squad,
    responsavel,
    prazo,
    origem,
    entrou_em,
    concluido,
    case
        when concluido then 'concluído'
        when aguardando_cliente then 'aguardando cliente'
        when prazo > fim then 'reprogramado'
        when responsavel is null then 'sem responsável'
        when entrou_em is not null
            and {{ minutos_uteis('entrou_em', 'fechamento') }} < {{ var('perto_do_fechamento_min') }}
            then 'chegou perto do prazo'
        else 'em aberto'
    end as situacao,
    exists (
        select 1 from itens as anterior
        where anterior.item_id = itens.item_id and anterior.semana = itens.semana - 7
    ) as veio_da_anterior
from itens
