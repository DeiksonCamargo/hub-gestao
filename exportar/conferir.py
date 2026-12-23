"""Conferência cruzada: recalcula a gold a partir dos eventos do gerador, sem SQL.

Olha o estado de cada item nos instantes da agenda, que é tudo o que a ingestão poderia ter visto.
Termina com erro se um único item divergir.
"""
import sys
from collections import Counter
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


def pronto(e):
    return bool(e.get("entregue_em") or e.get("finalizada_em") or e.get("concluida_em"))


def andamento(e):
    if pronto(e):
        return "concluído"
    return {"Resolvendo": "em andamento", "Cliente": "aguardando cliente",
            "em andamento": "em andamento"}.get(e.get("status") or e.get("situacao"), "a fazer")


def momentos_da_semana(semana):
    return [a for a in cal.agenda() if semana.corte <= a <= semana.fechamento]


def esperado_da_semana(itens, semana):
    """{item: (origem, concluído)} pelo estado no corte, nas cargas seguintes e no fechamento."""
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


def quadro_esperado(itens, semana, da_semana):
    """{(item, momento): situação}. O que entrou depois só conta a partir da primeira carga em que é da semana."""
    quadro = {}
    for chave, (origem, _) in da_semana.items():
        entrou = origem == "planejado"
        for momento in momentos_da_semana(semana):
            e = itens[chave].estado(momento)
            entrou = entrou or bool(momento > semana.corte and e and (not e["prazo"] or e["prazo"] <= semana.fim))
            if entrou:
                quadro[chave, momento] = andamento(e)
    return quadro


def paradas_esperadas(solicitacoes, semana):
    abertas = ((f"S-{i.id}", i.estado(semana.fechamento)) for i in solicitacoes)
    return {chave: int(minutos_uteis(e["atualizado_em"], semana.fechamento) // (60 * (cal.FECHA - cal.ABRE)))
            for chave, e in abertas if e and not pronto(e)}


def processos_esperados(processos, semana):
    quadro = {}
    for p in processos:
        for momento in momentos_da_semana(semana):
            e = p.estado(momento)
            if e:
                parado = int(minutos_uteis(e["atualizado_em"], momento) // (60 * (cal.FECHA - cal.ABRE)))
                quadro[p.id, momento] = (e["passo"], bool(e["concluido_em"]), parado)
    return quadro


def proxima_esperada(itens, semana):
    vistos = ((chave, item.estado(semana.fechamento)) for chave, item in itens.items())
    return {chave: e["prazo"] for chave, e in vistos
            if e and not pronto(e) and (e["prazo"] <= semana.fim + timedelta(days=7) if e["prazo"] else True)}


def dias_esperados(dados, ultima_carga):
    """{(dia, fato): quantos}, somando os squads. O que cai em dia sem expediente vai para o próximo dia útil."""
    comeco, conta = cal.INICIO.replace(day=1), Counter()
    fim = (cal.FIM.replace(day=1) + timedelta(days=32)).replace(day=1)

    def somar(dia, fato):
        if dia < comeco:
            return
        while not cal.dia_util(dia):
            dia += timedelta(days=1)
        if dia < fim:
            conta[dia, fato] += 1

    for e in filter(None, (i.estado(ultima_carga) for i in dados.entregas)):
        somar(e["prazo"], "previstas")
        saiu, mes = e.get("entregue_em"), e["prazo"].replace(day=1)
        if saiu and max(saiu, mes).replace(day=1) == mes:
            somar(max(saiu, mes), "entregues")
    for s in filter(None, (i.estado(ultima_carga) for i in dados.solicitacoes)):
        somar(s["aberta_em"].date(), "abertas")
        if s["finalizada_em"]:
            somar(s["finalizada_em"].date(), "finalizadas")
    return dict(conta)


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

    def comparar(rotulo, gold, certo):
        nonlocal falhas, conferidos
        conferidos += len(certo)
        for chave in sorted(gold.keys() | certo.keys()):
            if gold.get(chave) != certo.get(chave):
                falhas += 1
                print(f"{rotulo} {chave}: gold {gold.get(chave)}, eventos {certo.get(chave)}")

    itens = {**{f"E-{i.id}": i for i in dados.entregas}, **{f"S-{i.id}": i for i in dados.solicitacoes},
             **{f"C-{i.id}": i for i in dados.acoes}}
    with conectar() as conexao:
        for s in cal.semanas():
            gold = {i: (o, c) for i, o, c in conexao.execute(
                "select item_id, origem, concluido from gold.gld_kickoff_itens where semana = %s", (s.inicio,))}
            certo = esperado_da_semana(itens, s)
            comparar(f"{s.inicio}", gold, certo)
            comparar(f"{s.inicio} quadro", {(i, m): a for i, m, a in conexao.execute(
                "select item_id, momento, andamento from gold.gld_kickoff_momentos where semana = %s", (s.inicio,))},
                quadro_esperado(itens, s, certo))
            comparar(f"{s.inicio} parada", dict(conexao.execute(
                "select item_id, dias_parada from gold.gld_paradas where semana = %s", (s.inicio,))),
                paradas_esperadas(dados.solicitacoes, s))
            comparar(f"{s.inicio} processo", {(p, m): (passo, fim, dias) for p, m, passo, fim, dias in conexao.execute(
                "select processo_id, momento, passo, concluido, dias_parado from gold.gld_processos_momentos where semana = %s",
                (s.inicio,))}, processos_esperados(dados.processos, s))
            comparar(f"{s.inicio} próxima", dict(conexao.execute(
                "select item_id, prazo from gold.gld_proxima_semana where semana = %s", (s.inicio,))), proxima_esperada(itens, s))
        dias = {(l[0], fato): n for l in conexao.execute(
            "select dia, sum(previstas), sum(entregues), sum(abertas), sum(finalizadas) from gold.gld_dias group by dia")
            for fato, n in zip(("previstas", "entregues", "abertas", "finalizadas"), l[1:]) if n}
        comparar("dia", dias, dias_esperados(dados, cal.agenda()[-1]))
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
