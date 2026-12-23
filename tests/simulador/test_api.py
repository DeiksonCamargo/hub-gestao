"""Contrato: o que a documentação pública descreve e a API simulada precisa repetir."""
import re
import unittest
from datetime import datetime

from simulador.api import TOKEN, Simulador
from simulador.gerador import gerar

AUT = {"Authorization": f"Bearer {TOKEN}"}
AC, HG = "/acessorias", "/huggy/v3"
PERIODO = {"DtInitial": "2026-09-01", "DtFinal": "2026-12-31"}


class Base(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.dados = gerar()

    def setUp(self):
        self.api = Simulador(self.dados, limite_por_minuto=0)
        self.api.agora = datetime(2026, 11, 10, 18)

    def get(self, caminho, **params):
        return self.api.responder("GET", caminho, {k: str(v) for k, v in params.items()}, AUT)

    def todas(self, caminho, nome, inicial, **params):
        itens, pagina = [], inicial
        while True:
            status, corpo = self.get(caminho, **params, **{nome: pagina})
            self.assertEqual(status, 200)
            if corpo == []:
                return itens
            itens.append(corpo)
            pagina += 1


class Acessorias(Base):
    def test_sem_token_401(self):
        self.assertEqual(self.api.responder("GET", f"{AC}/companies/ListAll", {}, {})[0], 401)

    def test_empresas(self):
        paginas = self.todas(f"{AC}/companies/ListAll", "Pagina", 1)
        self.assertEqual([len(p) for p in paginas], [40])
        self.assertLessEqual({"ID", "Identificador", "Razao", "Fantasia", "Status", "UF", "Regime",
                              "DtLastDH", "DataDoCadastro"}, set(paginas[0][0]))
        self.assertIsInstance(paginas[0][0]["ID"], str)

    def test_departamentos_com_pai_opcional(self):
        _, corpo = self.get(f"{AC}/departments/ListAll")
        self.assertTrue(any("IDPai" in d for d in corpo))
        self.assertTrue(any("IDPai" not in d for d in corpo))

    def test_entregas_listall_so_aceita_hoje_ou_ontem(self):
        caminho = f"{AC}/deliveries/ListAll/"
        for params in ({}, {"DtLastDH": "2026-11-08 00:00:00"}):
            status, corpo = self.get(caminho, **PERIODO, **params)
            self.assertEqual(status, 200)
            self.assertEqual(list(corpo), ["Erro"])
        status, corpo = self.get(caminho, **PERIODO, DtLastDH="2026-11-09 00:00:00")
        self.assertIsInstance(corpo, list)
        self.assertTrue(corpo)

    def test_entregas_exigem_periodo(self):
        self.assertIn("Erro", self.get(f"{AC}/deliveries/ListAll/", DtLastDH="2026-11-10")[1])

    def test_entregas_por_empresa(self):
        cnpj = re.sub(r"\D", "", self.dados.empresas[0]["cnpj"])
        paginas = self.todas(f"{AC}/deliveries/{cnpj}/", "Pagina", 1, **PERIODO, config="")
        self.assertEqual({e["Identificador"] for p in paginas for e in p}, {self.dados.empresas[0]["cnpj"]})
        entrega = paginas[0][0]["Entregas"][0]
        self.assertLessEqual({"Nome", "EntCompetencia", "EntDtPrazo", "EntDtAtraso", "EntDtEntrega",
                              "EntMulta", "Status", "EntGuiaLida", "EntLastDH", "RespEntrega"}, set(entrega))
        self.assertEqual(set(entrega["Config"]), {
            "EntID", "Tipo", "ID", "DptoID", "DptoNome", "RespPrazo", "RespPrazoID", "RespEntrega",
            "RespEntregaID", "RespPrazoEmail", "RespEntregaEmail"})
        self.assertRegex(entrega["EntLastDH"], r"^\d{4}-\d\d-\d\d \d\d:\d\d:\d\d$")

    def test_entregas_sem_config_nao_trazem_id(self):
        _, corpo = self.get(f"{AC}/deliveries/ListAll/", **PERIODO, DtLastDH="2026-11-10")
        self.assertNotIn("Config", corpo[0]["Entregas"][0])

    def test_entregas_no_maximo_50_por_pagina_e_pendente_com_data_zerada(self):
        paginas = self.todas(f"{AC}/deliveries/ListAll/", "Pagina", 1, **PERIODO, DtLastDH="2026-11-09")
        for p in paginas:
            self.assertLessEqual(sum(len(e["Entregas"]) for e in p), 50)
        cnpj = re.sub(r"\D", "", self.dados.empresas[1]["cnpj"])
        _, corpo = self.get(f"{AC}/deliveries/{cnpj}/", **PERIODO, situation="pending")
        self.assertEqual({x["EntDtEntrega"] for e in corpo for x in e["Entregas"]}, {"0000-00-00"})

    def test_solicitacoes(self):
        paginas = self.todas(f"{AC}/requests/ListAll", "Pagina", 1, SolUltAtIni="2026-11-09", SolUltAtFim="2026-11-10")
        self.assertTrue(all(len(p) <= 20 for p in paginas))
        s = paginas[0][0]
        self.assertEqual(set(s), {
            "SolID", "SolTipo", "SolAssunto", "SolPrioridade", "SolTipoUsuario", "SolUsuario", "SolUsuarioID",
            "SolUsuarioEmail", "SolStatus", "SolEncerrada", "SolAvaliacao", "SolJust", "SolDHAbertura",
            "SolDTPrazo", "SolDHUAt", "SolDHFinalizacao", "SolUsuarioFinalizador", "SolUsuarioFinalizadorID",
            "SolUsuarioFinalizadorEmail", "SolOfficeResp", "SolOfficeRespID", "SolEmpResp", "SolEmpRespID",
            "DptoID", "DptoNome", "EmpID", "EmpNome", "EmpCNPJ", "SolInteracoes"})
        self.assertRegex(s["SolDHAbertura"], r"^\d\d/\d\d/\d{4} \d\d:\d\d:\d\d$")
        for p in paginas:
            for x in p:
                self.assertIn(x["SolDHUAt"][:10], ("09/11/2026", "10/11/2026"))
                self.assertEqual(x["SolEncerrada"] == "Sim", x["SolStatus"] == "Finalizada")

    def test_limite_por_minuto_429_sem_corpo(self):
        relogio = [0.0]
        api = Simulador(self.dados, limite_por_minuto=100, cronometro=lambda: relogio[0])
        caminho = f"{AC}/departments/ListAll"
        self.assertTrue(all(api.responder("GET", caminho, {}, AUT)[0] == 200 for _ in range(100)))
        self.assertEqual(api.responder("GET", caminho, {}, AUT), (429, None))
        relogio[0] = 60.1
        self.assertEqual(api.responder("GET", caminho, {}, AUT)[0], 200)


class Huggy(Base):
    def test_sem_token_401_com_reason(self):
        status, corpo = self.api.responder("GET", f"{HG}/chats", {}, {})
        self.assertEqual((status, list(corpo)), (401, ["reason"]))

    def test_chats_paginam_de_zero_em_20(self):
        paginas = self.todas(f"{HG}/chats", "page", 0)
        self.assertTrue(all(len(p) == 20 for p in paginas[:-1]))
        self.assertEqual(self.get(f"{HG}/chats")[1], paginas[0])
        c = paginas[0][0]
        self.assertLessEqual({"id", "agentId", "contactId", "departmentId", "tabulationId", "chatTabulation",
                              "queueNumber", "situation", "createdAt", "updatedAt", "attendedAt", "closedAt",
                              "state", "channel", "agents", "chatCustomer"}, set(c))
        self.assertIsInstance(c["id"], int)
        self.assertRegex(c["createdAt"], r"^\d{4}-\d\d-\d\d \d\d:\d\d:\d\d$")
        situacoes = {x["situation"] for p in paginas for x in p}
        self.assertLessEqual(situacoes, {"auto", "wait_for_chat", "in_chat", "finishing"})

    def test_nada_do_futuro(self):
        for p in self.todas(f"{HG}/chats", "page", 0):
            for c in p:
                for campo in ("createdAt", "updatedAt", "attendedAt", "closedAt"):
                    self.assertLessEqual(c[campo] or "", "2026-11-10 18:00:00")

    def test_cadastros(self):
        for recurso, campos in (("agents", {"id", "name", "email", "photo_url", "phone"}),
                                ("departments", {"id", "name", "parentId"}), ("tabulations", {"id", "name"})):
            status, corpo = self.get(f"{HG}/{recurso}", allPages="true")
            self.assertEqual((status, set(corpo[0])), (200, campos))

    def test_rota_inexistente_404(self):
        self.assertEqual(self.get(f"{HG}/nada")[0], 404)


class Interno(Base):
    IN = "/interno/v1"

    def test_sem_token_401_e_rota_errada_404(self):
        self.assertEqual(self.api.responder("GET", f"{self.IN}/acoes", {}, {})[0], 401)
        self.assertEqual(self.get(f"{self.IN}/nada")[0], 404)

    def test_acoes_mudam_com_o_relogio_e_aceitam_desde(self):
        campos = {"id", "comite", "titulo", "responsavel", "departamento_id", "prazo", "situacao", "criada_em", "concluida_em"}
        todas = self.todas(f"{self.IN}/acoes", "pagina", 0)[0]
        self.assertEqual(set(todas[0]), campos)
        recentes = self.get(f"{self.IN}/acoes", desde="2026-11-09T18:00:00")[1]
        self.assertTrue(0 < len(recentes) < len(todas))
        self.api.agora = datetime(2026, 9, 1)
        self.assertEqual(self.get(f"{self.IN}/acoes")[1], [])

    def test_comites_nao_entregam_a_lista_de_acoes(self):
        self.assertEqual({tuple(sorted(c)) for c in self.get(f"{self.IN}/comites")[1]},
                         {("id", "membros", "nome", "objetivo")})

    def test_processos_atas_e_comentarios(self):
        campos = {"processos": {"id", "tipo", "responsavel", "passos", "passo", "departamento_id", "empresa_id", "iniciado_em",
                                "concluido_em", "atualizado_em"},
                  "atas": {"id", "tipo", "grupo", "titulo", "inicio", "situacao", "participantes", "duracao_min", "pautas"},
                  "comentarios": {"id", "item", "autor", "texto", "em"}}
        for recurso, esperado in campos.items():
            status, corpo = self.get(f"{self.IN}/{recurso}")
            self.assertEqual((status, set(corpo[0])), (200, esperado), recurso)

    def test_sentimentos_em_paginas_de_100(self):
        paginas = self.todas(f"{self.IN}/sentimentos", "pagina", 0)
        self.assertEqual(len(paginas[0]), 100)
        self.assertEqual({s["sentimento"] for p in paginas for s in p}, {"positivo", "neutro", "negativo", "crítico"})


if __name__ == "__main__":
    unittest.main()
