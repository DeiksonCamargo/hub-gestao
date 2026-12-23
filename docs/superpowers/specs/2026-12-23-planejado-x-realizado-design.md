# Planejado x realizado: desenho

Data: 2026-12-23. Status: aprovado em 2026-12-23.

## Intenção
Mostrar, com um escritório contábil fictício, como dados de duas ferramentas viram um retrato
da semana: do que foi combinado na segunda, quanto saiu até sexta, e quanto do trabalho entrou
depois?

**Fora desta versão:** atas de reunião, assistente, envio real para chat, login, servidor.

**Não pode:** usar dado, código ou regra de empresa real; chamar as APIs reais; apresentar
número sintético como resultado de negócio.

## Abordagens consideradas
| Opção | Prós | Contras |
|---|---|---|
| **Página estática com JSON exportado** (escolhida) | grátis, sempre no ar, sem segredo | dados só mudam quando reexportados |
| Aplicação com servidor | tarefas mudam de verdade | hospedagem, segurança e manutenção |
| Só repositório | mais rápido | quem não programa não vê o resultado |

## Fluxo
gerador (semente fixa) → API simulada (relógio simulado) → ingestão → bronze → silver → gold →
JSON → página.

## Período
De 05/10 a 27/11/2026, 8 semanas. Há feriado em duas segundas (12/10 e 02/11) e numa sexta
(20/11), que são os casos de borda do corte e do fechamento.

## Regras
| Regra | Definição |
|---|---|
| Corte | 9h do primeiro dia útil da semana |
| Fechamento | 16h do último dia útil da semana |
| Planejado | aberto no corte, com prazo até sexta, ou solicitação sem prazo. Não muda depois |
| Entrou depois | apareceu, ou teve o prazo trazido para a semana, entre o corte e o fechamento |
| Concluído | o que se sabia no fechamento |
| Metas | 30 horas úteis por solicitação; 15 minutos úteis até o primeiro atendimento |
| Expediente | dias úteis, das 8h às 18h |

As metas e os horários foram inventados para este projeto.

## Gold
| Tabela | Grão |
|---|---|
| `gld_semanas` | semana, com corte e fechamento |
| `gld_kickoff_itens` | semana x item |
| `gld_semana_squad` | semana x squad |
| `gld_sla` | solicitação ou atendimento |

## Página
Abas Semana, Relatório de sexta, SLA e fila, Como foi feito. Filtros de semana e squad. Visual do
portfólio, claro e escuro. Aviso fixo de que o escritório e os dados são fictícios.
