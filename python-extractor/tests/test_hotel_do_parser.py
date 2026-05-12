import unittest

from parsers.hotel_do_parser import parse_hotel_do_text


SAMPLE_TEXT = """Pacote Voo + Hotel 24/08/2026 - 28/08/2026
Adulto 1: MICHAEL SOUSA CPF: 09250918631 Data de aniversário: 10/05/1991
Adulto 2: GABRIEL MENDES CPF: 15738672682 Data de aniversário: 15/03/2005
Atlântida Park Hotel - 24/08/2026 - 28/08/2026
Rua do Telegrafo, 1023, Praia de Taperapuã, Porto Seguro, CEP 45810-000, Brasil, Taperapuan
Tipo de acomodação: Café da manhã
Quarto: LUXO Café da Manhã
Ida
CNF 24/08/2026 6:05 - BPS 24/08/2026 7:30 - Sem escalas
Volta
BPS 28/08/2026 8:05 - CNF 28/08/2026 9:25 - Sem escalas"""


class HotelDoParserTest(unittest.TestCase):
    def test_hotel_do_mapping(self):
        data = parse_hotel_do_text(SAMPLE_TEXT)

        self.assertEqual(data["destino"], "Porto Seguro")
        self.assertEqual(data["periodo"], "24/08/2026 a 28/08/2026")
        self.assertEqual(data["quantidade_passageiros"], 2)
        self.assertEqual(data["data_ida"], "24/08/2026")
        self.assertEqual(data["origem_ida"], "CNF")
        self.assertEqual(data["horario_saida_ida"], "06:05")
        self.assertEqual(data["destino_ida"], "BPS")
        self.assertEqual(data["horario_chegada_ida"], "07:30")
        self.assertEqual(data["tipo_voo_ida"], "DIRETO")
        self.assertEqual(data["data_volta"], "28/08/2026")
        self.assertEqual(data["origem_volta"], "BPS")
        self.assertEqual(data["horario_saida_volta"], "08:05")
        self.assertEqual(data["destino_volta"], "CNF")
        self.assertEqual(data["horario_chegada_volta"], "09:25")
        self.assertEqual(data["tipo_voo_volta"], "DIRETO")
        self.assertEqual(data["hotel"], "Atlântida Park Hotel")
        self.assertEqual(data["alimentacao"], "Café da manhã")
        self.assertEqual(data["quarto"], "LUXO Café da Manhã")
        self.assertFalse(data["translado_incluso"])
        self.assertEqual(data["valor_total"], "")
        self.assertEqual(data["parcelas"], 10)


if __name__ == "__main__":
    unittest.main()
