# 0005: a página vira um hub, com uma fonte interna

## Contexto

A primeira versão era um painel de relatório. Quem planeja a semana precisa de outra coisa: abrir o
squad, ver o quadro por dia, saber o que está parado e acompanhar o que os comitês combinaram.

## Decisão

- **Navegação de hub:** menu lateral com páginas gerais, squads e comitês. Cada squad tem painel,
  quadro da semana, solicitações e entregas.
- **O quadro volta no tempo.** A silver guarda cada mudança (decisão 0003), então a gold materializa o
  estado de cada item no corte, no fim de cada dia e no fechamento. O visitante escolhe o momento.
- **Terceira fonte, `interno`.** Ações de comitê e a leitura de sentimento das conversas não existem na
  documentação do Acessórias nem da Huggy. Em vez de inventar campos nelas, há uma API interna simulada,
  com contrato próprio. A leitura de sentimento é sorteada pelo gerador; não há modelo de IA por trás.
- **Ação de comitê é item da semana** do squad de quem responde por ela, como qualquer entrega.
- **Parado** conta dias úteis desde a última atualização da solicitação, no fechamento da semana.
- **Só leitura.** A página é estática: nada do que se clica é gravado.

## Consequências

- Os números da primeira versão mudaram, porque entraram solicitações esquecidas e ações de comitê.
- A conferência cruzada passou a cobrir também os momentos e as solicitações paradas.
- Central de atas, planejamento, processos e wiki ficam para a próxima etapa e não aparecem no menu.
