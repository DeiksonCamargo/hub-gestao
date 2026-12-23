"""Conferência cruzada: recalcula a gold a partir dos eventos do gerador, sem SQL.

Olha o estado de cada item nos instantes da agenda, que é tudo o que a ingestão poderia ter visto.
Termina com erro se um único item divergir.
"""
import sys
from datetime import datetime, timedelta

from ingestao.banco import conectar
from simulador import calendario as cal
from simulador.gerador import gerar


def minutos_uteis(inicio, fim):
    total, dia = timedelta(), inicio.date()
    while dia <= fim.date():
        if cal.dia_util(dia):
            abre = datetime(dia.year, dia.month, dia.day, cal.ABRE)
            fecha = datetime(dia.year, dia.month, dia.day, cal.FECHA)
            total += max(timedelta(), min(fim, fecha) - max(inicio, abre))
        dia += timedelta(days=1)
    return total.total_seconds() / 60


def esperado_da_semana(itens, semana):
    """{item: (origem, concluído)} pelo estado no corte, nas cargas seguintes e no fechamento."""
    def pronto(e):
        return bool(e.get("entregue_em") or e.get("finalizada_em"))

    def da_semana(e):
        return e["prazo"] <= semana.fim if e["prazo"] else True

    depois = [a for a in cal.agenda() if semana.corte < a <= semana.fechamento]
    resultado = {}
    for chave, item in itens.items():
        no_corte, no_fim = item.estado(semana.corte), item.estado(semana.fechamento)
        if not no_fim or (no_corte and pronto(no_corte)):
            continue
        if no_corte and da_semana(no_corte):
            resultado[chave] = ("planejado", pronto(no_fim))
        elif any(e and da_semana(e) for e in map(item.estado, depois)):
            resultado[chave] = ("entrou depois", pronto(no_fim))
    return resultado


def sla_esperado(dados, ultima_carga, ate):
    saida = {}
    for prefixo, grupo, inicio, fim in (("S", dados.solicitacoes, "aberta_em", "finalizada_em"),
                                        ("A", dados.atendimentos, "aberto_em", "atendido_em")):
        for item in grupo:
            e = item.estado(ultima_carga)
            if e:
                termino = e[fim] or e.get("encerrado_em") or ate
                saida[f"{prefixo}-{item.id}"] = minutos_uteis(e[inicio], termino)
    return saida


def main():
    dados, falhas, conferidos = gerar(), 0, 0
    itens = {**{f"E-{i.id}": i for i in dados.entregas}, **{f"S-{i.id}": i for i in dados.solicitacoes}}
    with conectar() as conexao:
        for s in cal.semanas():
            gold = {i: (o, c) for i, o, c in conexao.execute(
                "select item_id, origem, concluido from gold.gld_kickoff_itens where semana = %s", (s.inicio,))}
            certo = esperado_da_semana(itens, s)
            conferidos += len(certo)
            for chave in sorted(gold.keys() | certo.keys()):
                if gold.get(chave) != certo.get(chave):
                    falhas += 1
                    print(f"{s.inicio} {chave}: gold {gold.get(chave)}, eventos {certo.get(chave)}")
        gold = dict(conexao.execute("select item_id, minutos from gold.gld_sla"))
    certo = sla_esperado(dados, cal.agenda()[-1], cal.semanas()[-1].fechamento)
    conferidos += len(certo)
    for chave in sorted(gold.keys() | certo.keys()):
        if chave not in gold or chave not in certo or abs(float(gold[chave]) - certo[chave]) > .06:
            falhas += 1
            print(f"SLA {chave}: gold {gold.get(chave)}, eventos {certo.get(chave)}")
    print(f"{conferidos} itens conferidos, {falhas} divergência(s)")
    return 1 if falhas else 0


if __name__ == "__main__":
    sys.exit(main())
