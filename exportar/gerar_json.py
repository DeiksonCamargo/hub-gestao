"""Lê a gold e grava site/dados.json, sempre na mesma ordem para o arquivo ser reproduzível."""
import json
from pathlib import Path

from psycopg.rows import dict_row

from exportar.relatorio import montar, periodo
from ingestao.banco import conectar

DESTINO = Path(__file__).resolve().parents[1] / "site" / "dados.json"


def _texto(valor):
    return valor.isoformat(timespec="minutes") if hasattr(valor, "hour") else valor.isoformat()


def main():
    with conectar() as conexao:
        cursor = conexao.cursor(row_factory=dict_row)

        def ler(sql, *params):
            return cursor.execute(sql, params).fetchall()

        semanas = []
        for s in ler("select * from gold.gld_semanas order by semana"):
            itens = ler("""select item_id as id, tipo, titulo, empresa, squad, responsavel, prazo, origem, entrou_em,
                                  concluido, situacao, veio_da_anterior
                           from gold.gld_kickoff_itens where semana = %s
                           order by squad, responsavel nulls first, prazo nulls last, item_id""", s["semana"])
            squads = ler("""select squad, planejado, planejado_concluido, depois, depois_concluido, veio_da_anterior
                            from gold.gld_semana_squad where semana = %s order by squad""", s["semana"])
            semanas.append({"id": s["semana"], "rotulo": periodo(s["semana"]), "corte": s["corte"],
                            "fechamento": s["fechamento"], "squads": squads,
                            "relatorio": montar(s["semana"], itens), "itens": itens})
        sla = ler("""select tipo, squad, semana, hora, minutos::float as minutos, meta, resultado from gold.gld_sla
                     where semana >= (select min(semana) from gold.gld_semanas) order by tipo, item_id""")

    DESTINO.write_text(json.dumps({"semanas": semanas, "sla": sla}, ensure_ascii=False, default=_texto,
                                  separators=(",", ":")).replace('{"id":', '\n{"id":') + "\n",
                       encoding="utf-8", newline="\n")
    print(f"{DESTINO.name}: {DESTINO.stat().st_size / 1024:.0f} kB, {sum(len(s['itens']) for s in semanas)} itens")


if __name__ == "__main__":
    main()
