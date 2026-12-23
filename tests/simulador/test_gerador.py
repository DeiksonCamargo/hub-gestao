import json
import re
import unittest
from datetime import datetime

from simulador import calendario as cal
from simulador.gerador import cnpj_valido, gerar


class Gerador(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.dados = gerar()

    def test_mesma_semente_mesmos_dados(self):
        def texto(d):
            return json.dumps(d, default=lambda o: getattr(o, "__dict__", str(o)), sort_keys=True)
        self.assertEqual(texto(self.dados), texto(gerar()))
        self.assertNotEqual(texto(self.dados), texto(gerar(semente=1)))

    def test_verificador_de_cnpj(self):
        # exemplo clássico de cálculo do dígito verificador
        self.assertTrue(cnpj_valido("11222333000181"))
        self.assertFalse(cnpj_valido("11222333000180"))

    def test_nenhum_cnpj_e_valido_e_nenhum_se_repete(self):
        cnpjs = [re.sub(r"\D", "", e["cnpj"]) for e in self.dados.empresas]
        self.assertEqual(len(set(cnpjs)), 40)
        for c in cnpjs:
            self.assertEqual(len(c), 14)
            self.assertFalse(cnpj_valido(c), c)

    def test_emails_so_em_dominio_reservado(self):
        for p in self.dados.pessoas:
            self.assertTrue(p["email"].endswith("@example.com"))

    def test_eventos_em_ordem_e_ids_unicos(self):
        for grupo in (self.dados.entregas, self.dados.solicitacoes, self.dados.atendimentos,
                      self.dados.acoes, self.dados.sentimentos, self.dados.processos, self.dados.atas,
                      self.dados.comentarios):
            self.assertEqual(len({i.id for i in grupo}), len(grupo))
            for item in grupo:
                horas = [h for h, _ in item.eventos]
                self.assertEqual(horas, sorted(horas), item.id)

    def test_estado_muda_com_o_relogio(self):
        item = next(e for e in self.dados.entregas if len(e.eventos) > 1 and "entregue_em" in e.eventos[-1][1])
        antes = item.estado(item.eventos[0][0])
        depois = item.estado(datetime(2027, 1, 1))
        self.assertIsNone(item.estado(datetime(2020, 1, 1)))
        self.assertIsNone(antes["entregue_em"])
        self.assertIsNotNone(depois["entregue_em"])

    def test_prazos_em_dia_util(self):
        for e in self.dados.entregas:
            for _, mudanca in e.eventos:
                if "prazo" in mudanca:
                    self.assertTrue(cal.dia_util(mudanca["prazo"]), mudanca)

    def test_acoes_sao_de_quem_participa_do_comite(self):
        membros = {c["id"]: c["membros"] for c in self.dados.comites}
        nomes = {p["nome"] for p in self.dados.pessoas}
        self.assertTrue(all(set(m) <= nomes for m in membros.values()))
        for a in self.dados.acoes:
            inicio = a.eventos[0][1]
            self.assertIn(inicio["responsavel"], membros[inicio["comite"]])
            self.assertTrue(cal.dia_util(inicio["prazo"]))

    def test_toda_conversa_encerrada_tem_uma_leitura(self):
        self.assertEqual([s.id for s in self.dados.sentimentos], [a.id for a in self.dados.atendimentos])

    def test_processo_anda_uma_etapa_por_vez_ate_concluir(self):
        for p in self.dados.processos:
            etapas = [m["passo"] for _, m in p.eventos if "passo" in m]
            self.assertEqual(etapas, list(range(1, len(p.eventos[0][1]["passos"]) + 1)))
            self.assertIsNotNone(p.estado(datetime(2028, 1, 1))["concluido_em"])

    def test_ata_so_tem_pauta_depois_da_reuniao_e_dono_presente(self):
        for a in self.dados.atas:
            antes, depois = a.estado(a.eventos[0][0]), a.estado(a.eventos[1][0])
            self.assertEqual((antes["situacao"], antes["pautas"]), ("agendada", []))
            self.assertTrue(cal.dia_util(depois["inicio"].date()))
            self.assertLessEqual({p["responsavel"] for p in depois["pautas"]}, set(depois["participantes"]))

    def test_comentario_e_de_um_item_que_ja_existia(self):
        itens = {f"{letra}-{i.id}": i for letra, g in (("E", self.dados.entregas), ("S", self.dados.solicitacoes),
                                                       ("C", self.dados.acoes)) for i in g}
        self.assertGreater(len(self.dados.comentarios), 300)
        for c in self.dados.comentarios:
            em, dado = c.eventos[0]
            self.assertIsNotNone(itens[dado["item"]].estado(em))

    def test_volume_de_cada_fonte(self):
        self.assertGreater(len(self.dados.entregas), 500)
        self.assertGreater(len(self.dados.solicitacoes), 200)
        self.assertGreater(len(self.dados.atendimentos), 600)


if __name__ == "__main__":
    unittest.main()
