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
- **A fonte interna guarda também atas, processos e comentários.** Os três seguem o mesmo relógio: uma
  ata só tem pautas depois da reunião, e um comentário só aparece depois de escrito.
- **Planejamento usa o que se sabia no fechamento,** não o que aconteceu depois. É a regra do planejado,
  aplicada uma sexta antes. Trocar responsável ou dia é simulação e dura até recarregar a página.
- **Nada é gravado.** A página é estática, sem servidor.

## Consequências

- Os números da primeira versão mudaram, porque entraram solicitações esquecidas e ações de comitê.
- A conferência cruzada passou a cobrir os momentos, as solicitações paradas, os processos, a próxima
  semana e os totais por dia. Ela achou um erro que os testes não pegavam: no PostgreSQL, `greatest`
  ignora nulos, e entregas ainda não feitas contavam como feitas no começo do mês.
- Atas, comentários e textos da wiki são modelos escritos à mão e sorteados pelo gerador.
