# 0001 — Fontes simuladas a partir da documentação pública

- **Data:** 2026-12-23
- **Status:** aceita

## Contexto
O projeto precisa de duas fontes realistas, sem usar dado de empresa real nem token de verdade.

## Decisão
Uma API simulada responde no formato das documentações públicas do
[Acessórias](https://api.acessorias.com/documentation) e da
[Huggy v3](https://developers.huggy.io/pt/API/api-v3.html). Os dados vêm de um gerador com
semente fixa. Os CNPJs têm dígito verificador inválido de propósito, para não coincidir com o de
nenhuma empresa.

## O que a documentação não diz e foi suposto
| Ponto | Suposição |
|---|---|
| `Config.EntID` e `Config.ID` nas entregas | `EntID` é a entrega; `ID`, com `Tipo`, é a obrigação de origem. Inferido do exemplo |
| Página de entregas | 50 entregas por página, agrupadas por empresa |
| `Status` de entrega feita após o prazo | `Ent. atrasada`. Nenhum modelo depende desse texto |
| `SolDTPrazo` | `DD/MM/AAAA`, como as outras datas de solicitação |
| Ordem de `/chats` | do mais novo para o mais antigo |
| Situações do atendimento | a seção "Types" está vazia; só entram valores vistos nos exemplos |

## Alternativas consideradas
- **Mascarar dados reais:** risco de vazamento e de expor regras de uma empresa.
- **CSV pronto:** não mostraria paginação, carga incremental nem limite de requisições.

## Consequências
- Trocar a URL base não garante que funcione na API real: as suposições precisam ser conferidas.
- Os resultados falam do gerador, não de um escritório de verdade.
