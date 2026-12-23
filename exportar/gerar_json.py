"""Lê a gold e grava site/dados.json, sempre na mesma ordem para o arquivo ser reproduzível."""
import json
from pathlib import Path

from psycopg.rows import dict_row

from exportar.relatorio import montar, periodo
from ingestao.banco import conectar

# uma letra por momento do quadro; "-" é quando o item ainda não estava na semana
LETRAS = {"a fazer": "n", "em andamento": "f", "aguardando cliente": "c", "concluído": "k"}
DESTINO = Path(__file__).resolve().parents[1] / "site" / "dados.json"


def _texto(valor):
    return valor.isoformat(timespec="minutes") if hasattr(valor, "hour") else valor.isoformat()


def _sem_vazios(item, *campos):
    for campo in campos:
        if not item[campo]:
            del item[campo]


def _no_tempo(itens, momentos, estados):
    """Junta ao item o estado em cada momento. Prazo e responsável só entram se mudaram na semana."""
    por_item = {}
    for e in estados:
        por_item.setdefault(e["item_id"], {})[e["ordem"]] = e
    for i in itens:
        vistos = [por_item[i["id"]].get(n) for n in range(1, len(momentos) + 1)]
        i["andamento"] = "".join(LETRAS[v["andamento"]] if v else "-" for v in vistos)
        for campo, nome in (("prazo", "prazos"), ("responsavel", "donos")):
            valores = [v[campo] if v else None for v in vistos]
            if any(v and v[campo] != i[campo] for v in vistos):
                i[nome] = valores
        _sem_vazios(i, "comite", "prioridade")


def _processos(linhas, quantos):
    """{processo: [[etapa, dias parado] ou nulo em cada momento]}. Etapa 0 é processo concluído."""
    saida = {}
    for l in linhas:
        saida.setdefault(l["processo_id"], [None] * quantos)[l["ordem"] - 1] = [
            0 if l["concluido"] else l["passo"], l["dias_parado"]]
    return saida


def _proxima(itens):
    for i in itens:
        i["andamento"] = LETRAS[i["andamento"]]
        _sem_vazios(i, "comite", "prioridade")
    return itens


def main():
    with conectar() as conexao:
        cursor = conexao.cursor(row_factory=dict_row)

        def ler(sql, *params):
            return cursor.execute(sql, params).fetchall()

        semanas = []
        for s in ler("select * from gold.gld_semanas order by semana"):
            itens = ler("""select item_id as id, tipo, titulo, empresa, squad, responsavel, prazo, origem, entrou_em, comite, prioridade,
                                  concluido, situacao, veio_da_anterior
                           from gold.gld_kickoff_itens where semana = %s
                           order by squad, responsavel nulls first, prazo nulls last, item_id""", s["semana"])
            squads = ler("""select squad, planejado, planejado_concluido, depois, depois_concluido, veio_da_anterior
                            from gold.gld_semana_squad where semana = %s order by squad""", s["semana"])
            momentos = [m["momento"] for m in ler(
                "select momento from gold.gld_momentos where semana = %s order by ordem", s["semana"])]
            _no_tempo(itens, momentos, ler("""select item_id, ordem, andamento, prazo, responsavel
                                             from gold.gld_kickoff_momentos where semana = %s""", s["semana"]))
            paradas = ler("""select item_id as id, titulo, empresa, squad, responsavel, status, aberta_em::date as aberta,
                                    dias_parada as dias, esquecida from gold.gld_paradas where semana = %s
                             order by dias_parada desc, item_id""", s["semana"])
            sentimentos = ler("""select squad, sentimento, conversas from gold.gld_sentimentos where semana = %s
                                 order by squad, sentimento""", s["semana"])
            semanas.append({"id": s["semana"], "rotulo": periodo(s["semana"]), "corte": s["corte"],
                            "fechamento": s["fechamento"], "momentos": momentos, "squads": squads,
                            "relatorio": montar(s["semana"], itens), "itens": itens,
                            "paradas": paradas, "sentimentos": sentimentos,
                            "processos": _processos(ler("""select processo_id, ordem, passo, concluido, dias_parado
                                from gold.gld_processos_momentos where semana = %s
                                order by processo_id, ordem""", s["semana"]), len(momentos)),
                            "proxima": _proxima(ler("""select item_id as id, tipo, titulo, empresa, squad, responsavel, prazo,
                                andamento, comite, prioridade from gold.gld_proxima_semana where semana = %s
                                order by squad, prazo nulls last, item_id""", s["semana"]))})
        sla = ler("""select tipo, squad, semana, hora, minutos::float as minutos, meta, resultado from gold.gld_sla
                     where semana >= (select min(semana) from gold.gld_semanas) order by tipo, item_id""")

        comites = ler("select comite as id, nome, objetivo, membros from silver.slv_comites order by nome")
        acoes = ler("""select item_id as id, comite, titulo, responsavel, squad, prazo, criada_em as criada,
                              iniciada_em as iniciada, concluida_em as concluida from gold.gld_acoes order by prazo, item_id""")
        processos = ler("""select p.processo_id as id, p.tipo, e.empresa, d.squad, p.responsavel, p.iniciado_em as inicio, p.passos
                           from silver.slv_processos_versoes p join silver.slv_empresas e using (empresa_id)
                           join silver.slv_departamentos d on d.fonte = 'acessorias' and d.departamento_id = p.departamento_id
                           where p.valido_ate is null order by p.processo_id""")
        for p in processos:
            p["passos"] = [[passo["nome"], passo["espera"]] for passo in p["passos"]]
        atas = ler("""select ata_id as id, tipo, grupo, titulo, inicio, duracao_min as duracao, participantes, pautas
                      from silver.slv_atas order by inicio, ata_id""")
        no_site = {i["id"] for s in semanas for i in s["itens"]} | {a["id"] for a in acoes}
        comentarios = {}
        for c in ler("select item_id, autor, texto, comentado_em from silver.slv_comentarios order by comentado_em, comentario_id"):
            if c["item_id"] in no_site:
                comentarios.setdefault(c["item_id"], []).append([c["autor"], c["texto"], c["comentado_em"]])
        dias = [list(d.values()) for d in ler("""select dia, squad, previstas, entregues, abertas, finalizadas
                                                from gold.gld_dias order by dia, squad""")]

    DESTINO.write_text(json.dumps({"semanas": semanas, "comites": comites, "acoes": acoes, "processos": processos, "atas": atas,
                                   "comentarios": comentarios, "dias": dias, "sla": sla}, ensure_ascii=False, default=_texto,
                                  separators=(",", ":")).replace('{"id":', '\n{"id":') + "\n",
                       encoding="utf-8", newline="\n")
    print(f"{DESTINO.name}: {DESTINO.stat().st_size / 1024:.0f} kB, {sum(len(s['itens']) for s in semanas)} itens")


if __name__ == "__main__":
    main()
