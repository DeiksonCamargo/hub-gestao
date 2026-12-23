-- Uma leitura por conversa encerrada. Sorteada pelo gerador, sem modelo de IA.
select distinct on ((item ->> 'atendimento_id')::int)
    (item ->> 'atendimento_id')::int as atendimento_id,
    item ->> 'sentimento'            as sentimento
from ({{ bronze_itens('interno', 'sentimentos') }}) as i
order by (item ->> 'atendimento_id')::int, referencia_em desc, id_resposta desc
