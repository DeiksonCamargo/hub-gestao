"""Roda as 8 semanas da simulação: sobe a API, avança o relógio e faz cada carga.

Recomeça a bronze do zero a cada execução. Os dados são todos sintéticos.
"""
import sys

import requests

from ingestao.banco import Bronze, conectar
from ingestao.extrair import Config, executar
from simulador.api import TOKEN, Simulador, servir
from simulador.calendario import agenda
from simulador.gerador import gerar


def main():
    # o limite de 100 por minuto fica desligado: aqui, uma semana passa em segundos
    servidor, url = servir(Simulador(gerar(), limite_por_minuto=0))
    config = Config(f"{url}/acessorias", TOKEN, f"{url}/huggy/v3", TOKEN, f"{url}/interno/v1", TOKEN)
    falhas, momentos = 0, agenda()
    with conectar() as conexao:
        bronze = Bronze(conexao)
        conexao.execute("truncate bronze.respostas, bronze.cargas restart identity")
        for n, agora in enumerate(momentos, 1):
            requests.post(f"{url}/_simulador/agora", json={"agora": agora.isoformat()}, timeout=10).raise_for_status()
            falhas += executar(bronze, requests.Session, agora, config)
            if n % 10 == 0 or n == len(momentos):
                print(f"{n}/{len(momentos)} cargas, até {agora:%d/%m %Hh}")
        total, bytes_ = conexao.execute(
            "select count(*), pg_size_pretty(pg_total_relation_size('bronze.respostas')) from bronze.respostas").fetchone()
        print(f"{total} respostas na bronze ({bytes_}), {falhas} falha(s)")
    servidor.shutdown()
    return 1 if falhas else 0


if __name__ == "__main__":
    sys.exit(main())
