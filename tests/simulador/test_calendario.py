import unittest
from datetime import date, datetime

from simulador import calendario as cal


class Calendario(unittest.TestCase):
    def test_fim_de_semana_e_feriado_nao_sao_uteis(self):
        self.assertTrue(cal.dia_util(date(2026, 10, 5)))
        self.assertFalse(cal.dia_util(date(2026, 10, 10)))
        self.assertFalse(cal.dia_util(date(2026, 10, 12)))

    def test_somar_dias_uteis_pula_feriado(self):
        self.assertEqual(cal.somar_dias_uteis(date(2026, 10, 9), 1), date(2026, 10, 13))
        self.assertEqual(cal.somar_dias_uteis(date(2026, 10, 13), -1), date(2026, 10, 9))

    def test_somar_horas_uteis_atravessa_a_noite_e_o_feriado(self):
        self.assertEqual(cal.somar_horas_uteis(datetime(2026, 10, 9, 17), 2), datetime(2026, 10, 13, 9))
        self.assertEqual(cal.somar_horas_uteis(datetime(2026, 10, 10, 11), 1), datetime(2026, 10, 13, 9))

    def test_semana_com_feriado_na_segunda_corta_na_terca(self):
        s = cal.semana(date(2026, 10, 12))
        self.assertEqual(s.corte, datetime(2026, 10, 13, 9))
        self.assertEqual(s.fechamento, datetime(2026, 10, 16, 16))

    def test_semana_com_feriado_na_sexta_fecha_na_quinta(self):
        self.assertEqual(cal.semana(date(2026, 11, 16)).fechamento, datetime(2026, 11, 19, 16))

    def test_agenda_tem_corte_fechamento_e_carga_diaria_em_ordem(self):
        agenda = cal.agenda()
        self.assertEqual(agenda[0], datetime(2026, 10, 4, 18))
        self.assertEqual(agenda, sorted(set(agenda)))
        for s in cal.semanas():
            self.assertIn(s.corte, agenda)
            self.assertIn(s.fechamento, agenda)
        self.assertEqual(len(cal.semanas()), 8)


if __name__ == "__main__":
    unittest.main()
