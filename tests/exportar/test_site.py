import json
import re
import unittest
from pathlib import Path

SITE = Path(__file__).resolve().parents[2] / "site"


class Site(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.html = (SITE / "index.html").read_text(encoding="utf-8")
        cls.js = "".join((SITE / f).read_text(encoding="utf-8") for f in ("graficos.js", "wiki.js", "paginas.js", "app.js"))
        cls.dados = json.loads((SITE / "dados.json").read_text(encoding="utf-8"))

    def test_avisa_que_e_ficticio(self):
        self.assertIn("Escritório e dados fictícios", self.html)
        self.assertIn("sem vínculo com as empresas", self.html)

    def test_sem_travessao(self):
        texto = re.sub(r"<(script|style)[^>]*>.*?</\1>|<!--.*?-->|<[^>]+>", " ", self.html, flags=re.S)
        for nome, t in (("html", texto), ("js", self.js), ("dados", json.dumps(self.dados, ensure_ascii=False))):
            self.assertNotRegex(t, "[\u2013\u2014]", nome)

    def test_nada_de_fora_nem_rastreio(self):
        self.assertNotRegex(self.html, r'<(script|img|iframe)[^>]+src="https?:|<link[^>]+href="https?:|<form')
        self.assertNotRegex(self.js, r"https?://(?!www\.w3\.org/2000/svg)")

    def test_resumo_bate_com_os_itens(self):
        self.assertEqual(len(self.dados["semanas"]), 8)
        for s in self.dados["semanas"]:
            for r in s["squads"]:
                itens = [i for i in s["itens"] if i["squad"] == r["squad"]]
                conta = lambda origem, so_prontos: sum(
                    i["origem"] == origem and (i["concluido"] or not so_prontos) for i in itens)
                self.assertEqual(
                    (r["planejado"], r["planejado_concluido"], r["depois"], r["depois_concluido"]),
                    (conta("planejado", False), conta("planejado", True),
                     conta("entrou depois", False), conta("entrou depois", True)), (s["id"], r["squad"]))

    def test_quadro_termina_como_o_fechamento(self):
        for s in self.dados["semanas"]:
            self.assertEqual((s["momentos"][0], s["momentos"][-1]), (s["corte"], s["fechamento"]))
            for i in s["itens"]:
                self.assertEqual(len(i["andamento"]), len(s["momentos"]), i["id"])
                self.assertEqual(i["andamento"][-1] == "k", i["concluido"], i["id"])
                self.assertEqual(i["andamento"][0] != "-", i["origem"] == "planejado", i["id"])

    def test_acoes_apontam_para_comite_e_membro_que_existem(self):
        membros = {c["id"]: c["membros"] for c in self.dados["comites"]}
        for a in self.dados["acoes"]:
            self.assertIn(a["responsavel"], membros[a["comite"]])

    def test_processos_andam_para_a_frente_em_cada_semana(self):
        etapas = {str(p["id"]): len(p["passos"]) for p in self.dados["processos"]}
        for s in self.dados["semanas"]:
            for processo, momentos in s["processos"].items():
                self.assertEqual(len(momentos), len(s["momentos"]))
                vistos = [m[0] or etapas[processo] + 1 for m in momentos if m]
                self.assertEqual(vistos, sorted(vistos), processo)

    def test_proxima_semana_vira_o_planejado_se_nada_mudar(self):
        # o que já se sabia na sexta e seguia aberto na segunda tem que estar no planejado da semana seguinte
        for s, seguinte in zip(self.dados["semanas"], self.dados["semanas"][1:]):
            planejado = {i["id"] for i in seguinte["itens"] if i["origem"] == "planejado"}
            sabido = {i["id"] for i in s["proxima"]}
            self.assertGreater(len(planejado & sabido) / len(planejado), .8, s["id"])
            abertos = {i["id"] for i in s["itens"] if not i["concluido"] and i["situacao"] != "reprogramado"}
            self.assertLessEqual(abertos, sabido, s["id"])

    def test_atas_comentarios_e_wiki_apontam_para_o_que_existe(self):
        grupos = {c["id"] for c in self.dados["comites"]} | {r["squad"] for r in self.dados["semanas"][0]["squads"]}
        self.assertLessEqual({a["grupo"] for a in self.dados["atas"]}, grupos)
        for a in self.dados["atas"]:
            self.assertEqual(bool(a["duracao"]), bool(a["pautas"]), a["id"])
        itens = {i["id"] for s in self.dados["semanas"] for i in s["itens"]} | {a["id"] for a in self.dados["acoes"]}
        self.assertLessEqual(set(self.dados["comentarios"]), itens)
        wiki = (SITE / "wiki.js").read_text(encoding="utf-8")
        for destino in re.findall(r'href=\\"#/([a-z]+)', wiki):
            self.assertIn(destino, {"meu", "dashboards", "planejamento", "processos"})

    def test_nada_privado_nos_dados(self):
        self.assertNotRegex(json.dumps(self.dados), r"@|token|\d{2}\.\d{3}\.\d{3}/")


if __name__ == "__main__":
    unittest.main()
