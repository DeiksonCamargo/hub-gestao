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
        if not i["comite"]:
            del i["comite"]


def main():
    with conectar() as conexao:
        cursor = conexao.cursor(row_factory=dict_row)

        def ler(sql, *params):
            return cursor.execute(sql, params).fetchall()

        semanas = []
        for s in ler("select * from gold.gld_semanas order by semana"):
            itens = ler("""select item_id as id, tipo, titulo, empresa, squad, responsavel, prazo, origem, entrou_em, comite,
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
                            "paradas": paradas, "sentimentos": sentimentos})
        sla = ler("""select tipo, squad, semana, hora, minutos::float as minutos, meta, resultado from gold.gld_sla
                     where semana >= (select min(semana) from gold.gld_semanas) order by tipo, item_id""")

        comites = ler("select comite as id, nome, objetivo, membros from silver.slv_comites order by nome")
        acoes = ler("""select item_id as id, comite, titulo, responsavel, squad, prazo, criada_em as criada,
                              iniciada_em as iniciada, concluida_em as concluida from gold.gld_acoes order by prazo, item_id""")

    DESTINO.write_text(json.dumps({"semanas": semanas, "comites": comites, "acoes": acoes, "sla": sla}, ensure_ascii=False, default=_texto,
                                  separators=(",", ":")).replace('{"id":', '\n{"id":') + "\n",
                       encoding="utf-8", newline="\n")
    print(f"{DESTINO.name}: {DESTINO.stat().st_size / 1024:.0f} kB, {sum(len(s['itens']) for s in semanas)} itens")


if __name__ == "__main__":
    main()
