import json
import re
import unittest
from pathlib import Path

SITE = Path(__file__).resolve().parents[2] / "site"


class Site(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.html = (SITE / "index.html").read_text(encoding="utf-8")
        cls.js = "".join((SITE / f).read_text(encoding="utf-8") for f in ("graficos.js", "app.js"))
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

    def test_nada_privado_nos_dados(self):
        self.assertNotRegex(json.dumps(self.dados), r"@|token|\d{2}\.\d{3}\.\d{3}/")


if __name__ == "__main__":
    unittest.main()
