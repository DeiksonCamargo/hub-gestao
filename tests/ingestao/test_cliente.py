import json
import unittest

from ingestao import cliente


class Resposta:
    def __init__(self, status, corpo):
        self.status_code = status
        self.text = corpo if isinstance(corpo, str) else json.dumps(corpo)


class Sessao:
    """Devolve (ou levanta) os itens da fila, um por chamada."""

    def __init__(self, *itens):
        self.itens, self.urls = list(itens), []

    def get(self, url, timeout):
        self.urls.append(url)
        item = self.itens.pop(0)
        if isinstance(item, Exception):
            raise item
        return item


class Buscar(unittest.TestCase):
    def setUp(self):
        self.esperas = []

    def test_repete_apos_429_com_espera_que_cobre_a_janela(self):
        sessao = Sessao(*[Resposta(429, "")] * 4, Resposta(200, []))
        self.assertEqual(cliente.buscar(sessao, "u", esperar=self.esperas.append), (200, "[]"))
        self.assertGreaterEqual(sum(self.esperas), 60)

    def test_repete_em_rede_5xx_e_html(self):
        sessao = Sessao(OSError("caiu"), Resposta(503, ""), Resposta(200, "<html>"), Resposta(200, [1]))
        self.assertEqual(cliente.buscar(sessao, "u", esperar=self.esperas.append), (200, "[1]"))

    def test_401_nao_repete(self):
        sessao = Sessao(Resposta(401, {"Erro": "x"}))
        self.assertEqual(cliente.buscar(sessao, "u", esperar=self.esperas.append)[0], 401)
        self.assertEqual(self.esperas, [])

    def test_erro_de_negocio_com_200_nao_e_sucesso(self):
        self.assertFalse(cliente.sucesso(200, '{"Erro": "Empresa não encontrada."}'))
        self.assertTrue(cliente.sucesso(200, "[]"))
        self.assertFalse(cliente.sucesso(500, "[]"))
        self.assertFalse(cliente.sucesso(None, None))


class Paginar(unittest.TestCase):
    def test_vai_ate_a_lista_vazia(self):
        sessao = Sessao(Resposta(200, [1]), Resposta(200, [2]), Resposta(200, []))
        paginas = list(cliente.paginar(sessao, "http://x/y", {"a": "1"}, "Pagina", 1))
        self.assertEqual([p.numero for p in paginas], [1, 2, 3])
        self.assertTrue(all(p.ok for p in paginas))
        self.assertEqual(sessao.urls[0], "http://x/y?a=1&Pagina=1")

    def test_para_na_falha_e_a_devolve(self):
        sessao = Sessao(Resposta(200, [1]), Resposta(200, {"Erro": "x"}))
        paginas = list(cliente.paginar(sessao, "http://x/y", {}, "page", 0))
        self.assertEqual([p.ok for p in paginas], [True, False])


if __name__ == "__main__":
    unittest.main()
