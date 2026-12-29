# Hub de Gestão de Tarefas

Projeto de portfólio que responde, toda sexta: **do que foi combinado na segunda, quanto saiu? E
quanto do trabalho entrou depois?**

APIs simuladas, carga incremental, histórico de versões e arquitetura medalhão, com Python, PostgreSQL
e dbt. O resultado é um hub estático, com menu de seis squads e quatro comitês. Os Dashboards mostram o
quadro de qualquer semana em qualquer dia, do corte da segunda ao fechamento da sexta.

**[Abrir o hub](https://deiksoncamargo.github.io/hub-gestao/)** · **[Dicionário de dados e linhagem](https://deiksoncamargo.github.io/hub-gestao/dbt/)** (dbt docs)

> **Empresa e dados fictícios.** O formato segue a documentação pública do
> [Acessórias](https://api.acessorias.com/documentation) e da
> [Huggy](https://developers.huggy.io/pt/API/api-v3.html). Não há vínculo com essas empresas, nem
> dado, código ou regra de empresa real. Os números descrevem o gerador, não uma empresa de verdade.

![Desenho do hub: um gerador cria a empresa fictícia e alimenta três APIs simuladas, lidas em Python com carga incremental. As respostas cruas ficam na camada bronze do PostgreSQL em Docker. O dbt cria as camadas silver e gold e testa os dados. A gold vira um arquivo JSON que alimenta o hub navegável.](docs/desenho.webp)

## Arquitetura

```mermaid
flowchart LR
    ger["gerador<br/>(semente fixa)"] --> api["APIs simuladas<br/>Acessórias, Huggy<br/>e sistema interno"]
    rel["relógio simulado"] --> api
    api -->|"71 cargas"| bronze["bronze<br/>respostas cruas"]
    bronze -->|dbt| silver["silver<br/>uma linha por<br/>mudança de estado"]
    silver -->|dbt| gold["gold<br/>quadro, squads,<br/>paradas, SLA"]
    gold --> json["dados.json"] --> pagina["hub"]
```

| Camada | O que faz |
|---|---|
| **Bronze** | Uma linha por requisição, com a resposta sem transformação. Falhas também são gravadas. |
| **Silver** | Uma linha por mudança de estado, com a hora em que foi vista. Dá para voltar a qualquer instante. |
| **Gold** | O retrato da segunda comparado com o fechamento, e o tempo em horário útil. |

### Regras

| Regra | Definição |
|---|---|
| Corte | 9h do primeiro dia útil da semana |
| Fechamento | 16h do último dia útil |
| Planejado | aberto no corte, com prazo até sexta, ou solicitação sem prazo. Não muda depois |
| Entrou depois | apareceu, ou teve o prazo trazido para a semana, entre o corte e o fechamento |
| Esquecida | solicitação aberta há mais de 5 dias úteis sem atualização |
| Metas | 30 horas úteis por solicitação; 15 minutos úteis até o primeiro atendimento |

As metas e os horários foram inventados para o projeto e ficam em `vars`, no `dbt_project.yml`.

### O hub

| Página | O que mostra |
|---|---|
| Visão geral | atalhos, indicadores de cada squad, pessoas, solicitações que ninguém começou e comitês |
| Dashboards | visão geral, acompanhamento do quadro, comparação, mês, atenção, SLA e fila, relatório de sexta |
| Meu kick-off | tudo o que está com uma pessoa, de squad e de comitê |
| Planejamento | o que já se sabe da próxima semana, com simulação de responsável e dia |
| Central de Atas | kick-offs e reuniões de comitê, com pautas e decisões |
| Gestão de Processos | aberturas, alterações e encerramentos, por etapa e por quem precisa agir |
| Wiki | rotinas e glossário da empresa fictícia |
| Squad | painel, kick-off por dia, Kanban ou lista, solicitações, entregas e o que espera o cliente |
| Comitê | ações abertas e concluídas, e quem participa |

Os quadros têm busca, filtro por situação, tipo e prioridade, ordenação, agrupamento e visões de um
clique. Qualquer item do menu pode ser fixado no topo, e a escolha fica só no navegador.

A semana e o momento se escolhem apenas nos Dashboards. O resto do hub mostra o agora da empresa
fictício: quarta-feira da última semana simulada.

A página é estática: nada do que se muda nela é gravado.

## O que as APIs exigiram

- **Entregas só de hoje ou ontem.** A listagem geral do Acessórias não aceita data anterior. A
  primeira carga vai empresa por empresa, e um dia perdido faz a carga voltar a esse modo.
- **Erro com HTTP 200.** Erro de negócio vem como `{"Erro": ...}` com status 200, e conta como falha.
- **Fim da lista é uma página vazia.** Não há total nem próxima página. Uma fonte começa em 1, a outra em 0.
- **Limite de 100 requisições por minuto**, com resposta 429 sem corpo nem tempo de espera.
- **Sem filtro por data nos atendimentos.** A Huggy obriga a varredura completa.

## Qualidade

- **Testes em Python** do contrato das APIs, do gerador, da ingestão, do relatório e da página.
- **9 testes unitários no dbt**, com os casos difíceis: feriado na segunda e na sexta, prazo mudado no
  meio da semana, item aberto e fechado entre duas cargas, minutos úteis atravessando o feriado, o
  quadro em cada momento, a contagem de dias parados, a próxima semana, as etapas dos processos e o
  acumulado do mês.
- **Testes de dados no dbt**: chaves, valores aceitos, uma versão vigente por item, soma por squad.
- **Documentação**: todos os modelos e colunas têm descrição, publicada com a linhagem pelo dbt docs.
- **Conferência cruzada**: `exportar/conferir.py` recalcula tudo em Python, direto dos eventos do
  gerador, e falha se um item divergir.
- **CI** roda o pipeline inteiro e exige que o JSON publicado seja idêntico ao gerado.

## Como rodar

Pré-requisitos: Git, Python 3.13 e Docker Desktop aberto. Comandos em PowerShell, na raiz do projeto.
O banco usa a porta 5433.

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
python ingestao\criar_env.py
docker compose up -d --wait
.\.venv\Scripts\python.exe simular.py
.\dbt.ps1 build
.\.venv\Scripts\python.exe -m exportar.conferir
.\.venv\Scripts\python.exe -m exportar.gerar_json
```

`simular.py` recomeça a bronze a cada execução.

Se o PowerShell bloquear o `dbt.ps1`, libere scripts só na janela atual com
`Set-ExecutionPolicy -Scope Process RemoteSigned`.

Testes em Python:

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -t .
```

Para ver a página, com o repositório `DeiksonCamargo.github.io` na pasta ao lado, porque o estilo vem
dele (fonte e escolha de tema): `python servir.py`.

Para desligar o banco, mantendo os dados: `docker compose stop`.

## Decisões

| Decisão | Resumo |
|---|---|
| [0001 — Fontes](docs/decisoes/0001-fontes-simuladas.md) | APIs simuladas a partir da documentação pública, com as suposições listadas. |
| [0002 — Relógio](docs/decisoes/0002-relogio-simulado.md) | A fonte muda com o tempo, como uma de verdade. |
| [0003 — Versões](docs/decisoes/0003-versoes-na-silver.md) | A silver guarda cada mudança de estado. |
| [0004 — Corte](docs/decisoes/0004-corte-e-fechamento.md) | O planejado é um retrato e não muda depois. |
| [0005 — Hub](docs/decisoes/0005-hub-e-fonte-interna.md) | O quadro volta no tempo, e uma fonte interna guarda comitês e sentimentos. |

## Limitações

- Nada foi testado contra as APIs reais. Onde a documentação não define o formato, há suposições.
- Os prazos das obrigações são ilustrativos.
- Mudanças que acontecem e se desfazem entre duas cargas não aparecem.
- Trabalho adiantado, com prazo em semana futura, não entra no percentual.
- O que é concluído depois do fechamento não conta em nenhuma semana.
- O sentimento das conversas é sorteado pelo gerador. Não há modelo de IA.
- Não há entregas dispensadas nem canceladas na simulação.

## Estrutura

```
.
├── simulador/        # calendário, catálogo, gerador e API simulada
├── ingestao/         # cliente HTTP, carga incremental e DDL da bronze
├── simular.py        # roda as oito semanas
├── models/           # source bronze, modelos silver e gold
├── macros/           # versões, minutos úteis, leitura da bronze
├── seeds/            # feriados e departamento -> squad
├── exportar/         # relatório, JSON da página e conferência cruzada
├── site/             # hub estático
├── tests/            # testes em Python e do dbt
└── docs/decisoes/    # registros de decisões
```

## Licença

Código sob a [licença MIT](LICENSE).
