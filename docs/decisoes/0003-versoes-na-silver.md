# 0003 — Silver guarda versões

- **Data:** 2026-12-23
- **Status:** aceita

## Contexto
Para saber o que estava aberto na segunda às 9h, não basta o estado atual de cada item.

## Decisão
Entregas, solicitações e atendimentos têm uma linha por mudança de estado, com `visto_em` e
`valido_ate`. O estado num instante é a versão em que `visto_em <= instante < valido_ate`.

`visto_em` é a hora em que a ingestão viu a mudança, não a hora em que ela ocorreu.

## Alternativas consideradas
- **Snapshot do dbt:** depende de rodar o dbt a cada carga e não pode ser refeito a partir da
  bronze.
- **Só o estado atual:** responde quanto foi feito, mas não o que tinha sido combinado.

## Consequências
- A silver inteira pode ser reconstruída da bronze.
- Mudanças que acontecem e se desfazem entre duas cargas não aparecem.
