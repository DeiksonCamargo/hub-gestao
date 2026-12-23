# 0002 — Relógio simulado

- **Data:** 2026-12-23
- **Status:** aceita

## Contexto
O retrato da segunda só faz sentido se a fonte mudar com o tempo. Um arquivo estático tem só o
estado final.

## Decisão
Cada item do gerador é uma lista de eventos com hora. A API devolve o estado no instante do
relógio simulado, que só a rota de controle altera. A ingestão recebe o instante como parâmetro
e o grava em `referencia_em`; o relógio real fica em `ingerido_em`.

A simulação roda todo dia às 18h, e também no corte e no fechamento de cada semana.

## Alternativas consideradas
- **Gerar o histórico direto no banco:** pularia a ingestão, que é parte do que se quer mostrar.

## Consequências
- Oito semanas rodam em segundos ou poucos minutos.
- O limite de 100 requisições por minuto é testado, mas fica desligado na simulação acelerada.
