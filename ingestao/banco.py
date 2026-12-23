"""Conexão e gravação na bronze. Só inclui linhas."""
import os
from pathlib import Path

import psycopg

RAIZ = Path(__file__).resolve().parents[1]


def carregar_env(caminho=RAIZ / ".env"):
    if not caminho.exists():
        return
    for linha in caminho.read_text(encoding="utf-8").splitlines():
        linha = linha.strip()
        if linha and not linha.startswith("#") and "=" in linha:
            chave, valor = linha.split("=", 1)
            os.environ.setdefault(chave.strip(), valor.strip())


def conectar():
    carregar_env()
    return psycopg.connect(
        host=os.environ.get("POSTGRES_HOST", "127.0.0.1"), port=os.environ.get("POSTGRES_PORT", "5433"),
        dbname=os.environ["POSTGRES_DB"], user=os.environ["POSTGRES_USER"],
        password=os.environ["POSTGRES_PASSWORD"], autocommit=True)  # cada resposta é gravada ao chegar


class Bronze:
    def __init__(self, conexao):
        self.conexao = conexao
        conexao.execute((Path(__file__).parent / "ddl.sql").read_text(encoding="utf-8"))

    def gravar(self, **linha):
        colunas = ", ".join(linha)
        marcas = ", ".join("%s::jsonb" if c == "payload" else "%s" for c in linha)
        self.conexao.execute(f"insert into bronze.respostas ({colunas}) values ({marcas})", list(linha.values()))

    def ultima_carga(self, fonte, recurso):
        return self.conexao.execute(
            "select max(referencia_em) from bronze.cargas where fonte = %s and recurso = %s",
            (fonte, recurso)).fetchone()[0]

    def concluir(self, id_execucao, fonte, recurso, referencia_em):
        self.conexao.execute(
            "insert into bronze.cargas (id_execucao, fonte, recurso, referencia_em) values (%s, %s, %s, %s)",
            (id_execucao, fonte, recurso, referencia_em))
