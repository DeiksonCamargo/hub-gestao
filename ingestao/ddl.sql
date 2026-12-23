create schema if not exists bronze;

create table if not exists bronze.respostas (
    id              bigserial   primary key,
    id_execucao     uuid        not null,
    fonte           text        not null,
    recurso         text        not null,
    pagina          int         not null,
    url_requisicao  text        not null,
    status_http     int,          -- nulo quando não houve resposta
    payload         jsonb,
    referencia_em   timestamp   not null,  -- relógio da simulação, horário de Brasília
    ingerido_em     timestamptz not null default now()
);

-- Só entra aqui a carga que terminou sem falha: é dela que parte a próxima incremental.
create table if not exists bronze.cargas (
    id              bigserial   primary key,
    id_execucao     uuid        not null,
    fonte           text        not null,
    recurso         text        not null,
    referencia_em   timestamp   not null,
    concluida_em    timestamptz not null default now()
);
