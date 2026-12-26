import unittest
from datetime import date

from exportar.relatorio import montar, periodo


def item(origem="planejado", concluido=True, squad="Squad 1", situacao="concluído", titulo="Relatório mensal", responsavel="Ana"):
    return {"origem": origem, "concluido": concluido, "squad": squad, "situacao": situacao,
            "titulo": titulo, "empresa": "Padaria Exemplo 01", "responsavel": responsavel}


class Relatorio(unittest.TestCase):
    def test_periodo(self):
        self.assertEqual(periodo(date(2026, 11, 23)), "23 a 27/11")
        self.assertEqual(periodo(date(2026, 9, 28)), "28/09 a 02/10")

    def test_numeros_e_squads(self):
        itens = [item(), item(), item(concluido=False, situacao="em aberto"),
                 item("entrou depois", squad="Squad 3")]
        texto = montar(date(2026, 11, 23), itens)
        self.assertIn("Planejado: 2 de 3 saíram (67%)", texto)
        self.assertIn("Entrou depois: 1 de 1 saiu (100%)", texto)
        self.assertIn("25% dos itens da semana entraram depois do corte", texto)
        self.assertIn("Squad 1: planejado 2 de 3\n", texto)
        self.assertIn("Squad 3: entrou depois 1 de 1", texto)
        self.assertIn("Em aberto: 1", texto)

    def test_semana_toda_concluida_e_semana_vazia(self):
        self.assertIn("Nada ficou para trás", montar(date(2026, 11, 23), [item()]))
        self.assertNotIn("entraram depois do corte", montar(date(2026, 11, 23), [item()]))
        self.assertIn("Nenhum item", montar(date(2026, 11, 23), []))

    def test_sem_travessao(self):
        self.assertNotRegex(montar(date(2026, 11, 23), [item(), item("entrou depois", False, situacao="em aberto")]), "[\u2013\u2014]")


if __name__ == "__main__":
    unittest.main()
