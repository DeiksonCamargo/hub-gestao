import json
import unittest
from datetime import datetime
from urllib.parse import parse_qs, urlsplit

import requests

from ingestao import extrair
from simulador.api import TOKEN, Simulador, servir
from simulador.gerador import gerar


class BronzeFalsa:
    """Guarda em memória o que iria para o banco."""

    def __init__(self):
        self.respostas, self.cargas = [], {}

    def gravar(self, **linha):
        self.respostas.append(linha)

    def ultima_carga(self, fonte, recurso):
        return self.cargas.get((fonte, recurso))

    def concluir(self, _id_execucao, fonte, recurso, referencia_em):
        self.cargas[(fonte, recurso)] = referencia_em


class Extrair(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.api = Simulador(gerar(), limite_por_minuto=0)
        cls.servidor, url = servir(cls.api)
        cls.config = extrair.Config(f"{url}/acessorias", TOKEN, f"{url}/huggy/v3", TOKEN, f"{url}/interno/v1", TOKEN)

    @classmethod
    def tearDownClass(cls):
        cls.servidor.shutdown()
        cls.servidor.server_close()

    def carregar(self, bronze, quando, config=None):
        self.api.agora = quando
        return extrair.executar(bronze, requests.Session, quando, config or self.config)

    def urls(self, bronze, recurso, quando):
        return [r["url_requisicao"] for r in bronze.respostas if r["recurso"] == recurso and r["referencia_em"] == quando]

    def test_primeira_carga_de_entregas_e_por_empresa_e_depois_incremental(self):
        bronze, domingo, segunda = BronzeFalsa(), datetime(2026, 10, 4, 18), datetime(2026, 10, 5, 9)
        self.assertEqual(self.carregar(bronze, domingo), 0)
        self.assertEqual(self.carregar(bronze, segunda), 0)
        primeira = self.urls(bronze, "deliveries", domingo)
        self.assertGreaterEqual(len({urlsplit(u).path for u in primeira}), 40)
        self.assertFalse(any("ListAll" in u for u in primeira))
        seguinte = self.urls(bronze, "deliveries", segunda)
        self.assertTrue(all("ListAll" in u for u in seguinte))
        self.assertEqual(parse_qs(urlsplit(seguinte[0]).query)["DtLastDH"], ["2026-10-04 00:00:00"])

    def test_dia_perdido_volta_a_carregar_por_empresa(self):
        bronze, quarta = BronzeFalsa(), datetime(2026, 10, 7, 9)
        self.carregar(bronze, datetime(2026, 10, 5, 18))
        self.assertEqual(self.carregar(bronze, quarta), 0)
        self.assertFalse(any("ListAll" in u for u in self.urls(bronze, "deliveries", quarta)))

    def test_solicitacoes_partem_da_ultima_carga(self):
        bronze, sexta = BronzeFalsa(), datetime(2026, 10, 9, 18)
        self.carregar(bronze, datetime(2026, 10, 6, 18))
        self.carregar(bronze, sexta)
        q = parse_qs(urlsplit(self.urls(bronze, "requests", sexta)[0]).query)
        self.assertEqual((q["SolUltAtIni"], q["SolUltAtFim"]), (["2026-10-06"], ["2026-10-09"]))

    def test_fonte_interna_e_incremental_menos_os_comites(self):
        bronze, terca = BronzeFalsa(), datetime(2026, 11, 10, 18)
        self.carregar(bronze, datetime(2026, 11, 9, 18))
        self.carregar(bronze, terca)
        for recurso in ("acoes", "sentimentos", "processos", "atas", "comentarios"):
            q = parse_qs(urlsplit(self.urls(bronze, recurso, terca)[0]).query)
            self.assertEqual(q["desde"], ["2026-11-09T18:00:00"])
        self.assertNotIn("desde", self.urls(bronze, "comites", terca)[0])

    def test_falha_e_gravada_e_nao_avanca_a_carga(self):
        bronze = BronzeFalsa()
        ruim = extrair.Config(self.config.acessorias_url, "errado", self.config.huggy_url, TOKEN, self.config.interno_url, TOKEN)
        self.assertGreater(self.carregar(bronze, datetime(2026, 10, 5, 9), ruim), 0)
        self.assertIsNone(bronze.ultima_carga("acessorias", "deliveries"))
        self.assertIsNotNone(bronze.ultima_carga("huggy", "chats"))
        self.assertIn(401, {r["status_http"] for r in bronze.respostas})

    def test_token_nunca_vai_para_a_bronze(self):
        bronze = BronzeFalsa()
        self.carregar(bronze, datetime(2026, 10, 5, 9))
        self.assertNotIn(TOKEN, json.dumps(bronze.respostas, default=str))


if __name__ == "__main__":
    unittest.main()
