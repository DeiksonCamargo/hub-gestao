# Planejado x realizado: a semana de um escritório contábil fictício

Projeto de portfólio que responde, toda sexta: **do que foi combinado na segunda, quanto saiu? E
quanto do trabalho entrou depois?**

Duas APIs simuladas, carga incremental, histórico de versões e arquitetura medalhão, com Python,
PostgreSQL e dbt. O resultado aparece numa página estática com o kick-off, o relatório da semana e o
SLA.

> **Escritório e dados fictícios.** O formato segue a documentação pública do
> [Acessórias](https://api.acessorias.com/documentation) e da
> [Huggy](https://developers.huggy.io/pt/API/api-v3.html). Não há vínculo com essas empresas, nem
> dado, código ou regra de empresa real. Os números descrevem o gerador, não um escritório de verdade.

## Arquitetura

```mermaid
flowchart LR
    ger["gerador<br/>(semente fixa)"] --> api["API simulada<br/>Acessórias e Huggy"]
    rel["relógio simulado"] --> api
    api -->|"71 cargas"| bronze["bronze<br/>respostas cruas"]
    bronze -->|dbt| silver["silver<br/>uma linha por<br/>mudança de estado"]
    silver -->|dbt| gold["gold<br/>kick-off, squads, SLA"]
    gold --> json["dados.json"] --> pagina["página"]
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
| Metas | 30 horas úteis por solicitação; 15 minutos úteis até o primeiro atendimento |

As metas e os horários foram inventados para o projeto e ficam em `vars`, no `dbt_project.yml`.

## O que as APIs exigiram

- **Entregas só de hoje ou ontem.** A listagem geral do Acessórias não aceita data anterior. A
  primeira carga vai empresa por empresa, e um dia perdido faz a carga voltar a esse modo.
- **Erro com HTTP 200.** Erro de negócio vem como `{"Erro": ...}` com status 200, e conta como falha.
- **Fim da lista é uma página vazia.** Não há total nem próxima página. Uma fonte começa em 1, a outra em 0.
- **Limite de 100 requisições por minuto**, com resposta 429 sem corpo nem tempo de espera.
- **Sem filtro por data nos atendimentos.** A Huggy obriga a varredura completa.

## Qualidade

- **Testes em Python** do contrato das APIs, do gerador, da ingestão, do relatório e da página.
- **3 testes unitários no dbt**, com os casos difíceis: feriado na segunda e na sexta, prazo mudado no
  meio da semana, item aberto e fechado entre duas cargas, minutos úteis atravessando o feriado.
- **Testes de dados no dbt**: chaves, valores aceitos, uma versão vigente por item, soma por squad.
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
dele: `python servir.py`.

Para desligar o banco, mantendo os dados: `docker compose stop`.

## Decisões

| Decisão | Resumo |
|---|---|
| [0001 — Fontes](docs/decisoes/0001-fontes-simuladas.md) | APIs simuladas a partir da documentação pública, com as suposições listadas. |
| [0002 — Relógio](docs/decisoes/0002-relogio-simulado.md) | A fonte muda com o tempo, como uma de verdade. |
| [0003 — Versões](docs/decisoes/0003-versoes-na-silver.md) | A silver guarda cada mudança de estado. |
| [0004 — Corte](docs/decisoes/0004-corte-e-fechamento.md) | O planejado é um retrato e não muda depois. |

## Limitações

- Nada foi testado contra as APIs reais. Onde a documentação não define o formato, há suposições.
- Os prazos das obrigações são ilustrativos e não servem como calendário fiscal.
- Mudanças que acontecem e se desfazem entre duas cargas não aparecem.
- Trabalho adiantado, com prazo em semana futura, não entra no percentual.
- O que é concluído depois do fechamento não conta em nenhuma semana.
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
├── site/             # página estática
├── tests/            # testes em Python e do dbt
└── docs/decisoes/    # registros de decisões
```

## Licença

Código sob a [licença MIT](LICENSE).
