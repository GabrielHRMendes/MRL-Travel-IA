import unittest

from parsers.budget_parser import parse_budget_multisource, parse_budget_text


GRAMADO_TEXT = """Pacote Voo + Hotel 11/10/2026 - 16/10/2026
Adulto 1: MICHAEL SOUSA CPF: 09250918631
Adulto 2: GABRIEL MENDES CPF: 15738672682
Hotel Fioreze Origem - 11/10/2026 - 16/10/2026
Av. das Hortênsias, 1207 - Centro - Gramado - RS
Tipo de acomodação: Café da manhã
Quarto: Quarto Casal Econômico
Ida
CNF 11/10/2026 15:10 - POA 11/10/2026 17:30 - Sem escalas
Volta
POA 16/10/2026 11:25 - CNF 16/10/2026 13:45 - Sem escalas
R$ 3.770,69"""


PORTO_SEGURO_TEXT = """Pacote Voo + Hotel 24/08/2026 - 28/08/2026
Adulto 1: MICHAEL SOUSA CPF: 09250918631 Data de aniversário: 10/05/1991
Adulto 2: GABRIEL MENDES CPF: 15738672682 Data de aniversário: 15/03/2005
Atlântida Park Hotel - 24/08/2026 - 28/08/2026
Rua do Telegrafo, 1023, Praia de Taperapuã, Porto Seguro, CEP 45810-000
Tipo de acomodação: Café da manhã
Quarto: LUXO Café da Manhã
Descrição: No Atlântida Park Hotel você se sente em casa
Ida
CNF 24/08/2026 6:05 - BPS 24/08/2026 7:30 - Sem escalas
Volta
BPS 28/08/2026 8:05 - CNF 28/08/2026 9:25 - Sem escalas
Preço total da reserva R$ 3.286,82
Preço final R$ 2.549,48
Código promocional FESTA R$ -614,45
Taxa de embarque e/ou imposto R$ 122,89
PREÇO DE RESERVA COM CÓDIGOS PROMOCIONAIS APLICADA R$2.672,37"""


NATAL_TEXT = """Pacote Voo + Hotel 17/08/2026 - 21/08/2026
Adulto 1: MICHAEL SOUSA CPF: 09250918631
Adulto 2: GABRIEL MENDES CPF: 15738672682
Yax Beach Hotel Ponta Negra - 17/08/2026 - 21/08/2026
Av. Engenheiro Roberto Freire, 9048 - Ponta Negra, Natal - RN
Tipo de acomodação: Cafe da manha
Quarto: Standard Sem Vista
Ida
CNF 17/08/2026 7:55 - NAT 17/08/2026 10:40 - Sem escala
Volta
NAT 21/08/2026 11:20 - CNF 21/08/2026 14:05 - Sem escalas
Preço total da reserva R$ 3.601,92
Preço final R$ 2.795,90
Código promocional ESQUENTA R$ -671,69
PREÇO DE RESERVA COM CÓDIGOS PROMOCIONAIS APLICADA R$ 2.930,23"""


JOAO_PESSOA_TEXT = """Pacote Voo + Hotel 05/04/2026 - 09/04/2026
Titular: João Cunha CPF: 11122233344
Adulto 1: João Cunha CPF: 11122233344
Adulto 2: Amanda Silveira CPF: 55566677788
El Aram Beach & Convention - 05/04/2026 - 09/04/2026
Avenida Nossa Senhora dos Navegantes, João Pessoa - PB
Tipo de acomodação: Café da manhã
Quarto: Standard
Ida
CNF 05/04/2026 13:50 - REC 05/04/2026 16:20 - Sem escalas
Volta
REC 09/04/2026 16:10 - CNF 09/04/2026 18:40 - Sem escalas
Valor Total da Reserva: R$3.710,39"""


JERICOACOARA_TEXT = """Pacote Voo + Hotel 06/06/2026 - 10/06/2026
Adulto 1: MICHAEL SOUSA CPF: 09250918631
Adulto 2: GABRIEL MENDES CPF: 15738672682
Mini Hotel Jericoacoara - 06/06/2026 - 10/06/2026
Rua das Dunas, Jericoacoara - CE
Tipo de acomodação: Café da manhã
Quarto: Apto Standard Casal
Ida
CNF 06/06/2026 14:00 - JJD 06/06/2026 16:50 - Sem escalas
Volta
JJD 10/06/2026 17:30 - CNF 10/06/2026 20:20 - Sem escalas
Traslado Traslado Ida e Volta Aeroporto regional de Jericoacoara para Vila de Jericoacoara R$ 600,00
Preço total da reserva R$ 3.871,42
Preço final R$ 3.071,12
Código promocional CONSUMIDOR R$ -606,91
Comissão R$ 193,39
PREÇO DE RESERVA COM CÓDIGOS PROMOCIONAIS APLICADA R$ 3.264,51"""


SMILES_GOL_TEXT = """Passagem de ida
Terça, 1 de Setembro
GOL Linhas Aéreas
Direto 01h20min
CNF 15h00 BPS 16h20
Belo Horizonte
Porto Seguro
27.500 milhas

Passagem de volta
Terça, 8 de Setembro
GOL Linhas Aéreas
1 parada 07h25min
BPS 16h00 CNF 23h25
Porto Seguro
Belo Horizonte
68.800 milhas"""


AZUL_AIRLINE_TEXT = """Total Azul Fidelidade pontos + R$
Belo Horizonte - Confins (CNF) → Porto Alegre (POA) - DOM 11/10
22:00 CNF → 00:20 POA
Voo 2923 Direto
Duração: 2h 20m

Porto Alegre (POA) → Belo Horizonte - Confins (CNF) - QUI 15/10
05:45 POA → 11:15 CNF
1 conexão • Voo 2686
Duração: 5h 30m"""


LATAM_TEXT = """Belo Horizonte a Porto Alegre dom., 12 de jul.
7:55 CNF → 10:10 POA
Direto
Operado pela LATAM Airlines Brasil

Porto Alegre a Belo Horizonte sex., 17 de jul.
17:35 POA → 19:45 CNF
Direto"""


MACEIO_PROMO_TITLE = """Pacote ANIVERSÁRIO AZUL | NACIONAL 25% OFF - MACEIO (5 dias e 4 noites) 18/05/2026 -
22/05/2026
Adulto 1: MICHAEL SOUSA CPF: 09250918631
Adulto 2: GABRIEL MENDES CPF: 15738672682
@ Ritz Suites Grand Hotel Boutique - 18/05/2026 - 22/05/2026
Av. Brigadeiro Eduardo Gomes, 125, Lagoa da Anta
Tipo de acomodação: Cafe da manha
Quarto: HONNEY
>lda
CNF 18/05/2026 15:10 - MCZ 18/05/2026 17:20 - Sem escalas
<Volta
MCZ 22/05/2026 18:05 - CNF 22/05/2026 20:20 - Sem escalas
Prego de reserva com codigos promocionais aplicada R$ 3.188,44
Código promocional OFERTA R$ -1.006,14
Taxa de embarque R$ 83,96
Comissão R$ 193,39
Preço final R$ 2.994,00
R$-41494,58"""


def assert_flight(
    testcase,
    flight,
    date,
    origin,
    origin_time,
    destination,
    destination_time,
    stops="DIRETO",
):
    testcase.assertEqual(flight["date"], date)
    testcase.assertEqual(flight["origin"], origin)
    testcase.assertEqual(flight["originTime"], origin_time)
    testcase.assertEqual(flight["destination"], destination)
    testcase.assertEqual(flight["destinationTime"], destination_time)
    testcase.assertEqual(flight["stops"], stops)


class BudgetParserTest(unittest.TestCase):
    def test_smiles_gol_outbound_and_return_same_ocr(self):
        data = parse_budget_multisource(
            [{"filename": "smiles.png", "raw_text": SMILES_GOL_TEXT}]
        )

        self.assertEqual(data["destination"], "Porto Seguro")
        assert_flight(self, data["outboundFlight"], "01/09", "CNF", "15:00", "BPS", "16:20")
        assert_flight(self, data["returnFlight"], "08/09", "BPS", "16:00", "CNF", "23:25", "1 escala")

    def test_azul_airline_outbound_and_return(self):
        data = parse_budget_multisource(
            [{"filename": "azul.png", "raw_text": AZUL_AIRLINE_TEXT}]
        )

        self.assertEqual(data["destination"], "Porto Alegre")
        assert_flight(self, data["outboundFlight"], "11/10", "CNF", "22:00", "POA", "00:20")
        assert_flight(self, data["returnFlight"], "15/10", "POA", "05:45", "CNF", "11:15", "1 escala")

    def test_latam_outbound_and_return(self):
        data = parse_budget_multisource(
            [{"filename": "latam.png", "raw_text": LATAM_TEXT}]
        )

        self.assertEqual(data["destination"], "Porto Alegre")
        assert_flight(self, data["outboundFlight"], "12/07", "CNF", "07:55", "POA", "10:10")
        assert_flight(self, data["returnFlight"], "17/07", "POA", "17:35", "CNF", "19:45")

    def test_multiple_files_consolidate_outbound_and_return(self):
        ida = """Passagem de ida
GOL Linhas Aéreas
Direto 01h20min
CNF 15h00 BPS 16h20"""
        volta = """Passagem de volta
GOL Linhas Aéreas
1 parada 07h25min
BPS 16h00 CNF 23h25"""

        data = parse_budget_multisource(
            [
                {"filename": "ida.png", "raw_text": ida},
                {"filename": "volta.png", "raw_text": volta},
            ]
        )

        assert_flight(self, data["outboundFlight"], "", "CNF", "15:00", "BPS", "16:20")
        assert_flight(self, data["returnFlight"], "", "BPS", "16:00", "CNF", "23:25", "1 escala")

    def test_multiple_files_smiles_gol(self):
        self.test_multiple_files_consolidate_outbound_and_return()

    def test_multiple_files_inverted_order_use_content_labels(self):
        ida = """Passagem de ida
GOL Linhas Aéreas
Direto 01h20min
CNF 15h00 BPS 16h20"""
        volta = """Passagem de volta
GOL Linhas Aéreas
1 parada 07h25min
BPS 16h00 CNF 23h25"""

        data = parse_budget_multisource(
            [
                {"filename": "volta.png", "raw_text": volta},
                {"filename": "ida.png", "raw_text": ida},
            ]
        )

        assert_flight(self, data["outboundFlight"], "", "CNF", "15:00", "BPS", "16:20")
        assert_flight(self, data["returnFlight"], "", "BPS", "16:00", "CNF", "23:25", "1 escala")

    def test_unknown_source_generic_arrow_flights(self):
        text = """22:00 CNF → 00:20 POA
Direto

05:45 POA → 11:15 CNF
1 conexão"""

        data = parse_budget_multisource(
            [{"filename": "unknown.png", "raw_text": text, "source_type": "unknown"}]
        )

        assert_flight(self, data["outboundFlight"], "", "CNF", "22:00", "POA", "00:20")
        assert_flight(self, data["returnFlight"], "", "POA", "05:45", "CNF", "11:15", "1 escala")

    def test_message_can_complete_partial_dates(self):
        data = parse_budget_multisource(
            [{"filename": "latam.png", "raw_text": LATAM_TEXT}],
            message="Ano da viagem: 2026",
        )

        self.assertEqual(data["outboundFlight"]["date"], "12/07/2026")
        self.assertEqual(data["returnFlight"]["date"], "17/07/2026")

    def test_corrupted_ida_volta_labels_use_flight_order(self):
        data = parse_budget_text(MACEIO_PROMO_TITLE, "ORÇAMENTO")

        assert_flight(self, data["outboundFlight"], "18/05/2026", "CNF", "15:10", "MCZ", "17:20")
        assert_flight(self, data["returnFlight"], "22/05/2026", "MCZ", "18:05", "CNF", "20:20")

    def test_missing_ida_volta_labels_use_flight_order(self):
        text = """Pacote Voo + Hotel 18/05/2026 - 22/05/2026
Adulto 1: MICHAEL SOUSA CPF: 09250918631
Ritz Suites Grand Hotel Boutique - 18/05/2026 - 22/05/2026
CNF 18/05/2026 15:10 - MCZ 18/05/2026 17:20 - Sem escalas
MCZ 22/05/2026 18:05 - CNF 22/05/2026 20:20 - Sem escalas"""

        data = parse_budget_text(text, "ORÇAMENTO")

        assert_flight(self, data["outboundFlight"], "18/05/2026", "CNF", "15:10", "MCZ", "17:20")
        assert_flight(self, data["returnFlight"], "22/05/2026", "MCZ", "18:05", "CNF", "20:20")

    def test_destination_from_promotional_title_wins(self):
        text = """Pacote ANIVERSÁRIO AZUL | NACIONAL 25% OFF - MACEIÓ (5 dias e 4 noites) 18/05/2026 - 22/05/2026
CNF 18/05/2026 15:10 - SSA 18/05/2026 17:20 - Sem escalas"""

        data = parse_budget_text(text, "ORÇAMENTO")

        self.assertEqual(data["destination"], "Maceió")

    def test_destination_from_airport_when_no_textual_city_exists(self):
        text = """Pacote Voo + Hotel 18/05/2026 - 22/05/2026
Ritz Suites Grand Hotel Boutique - 18/05/2026 - 22/05/2026
CNF 18/05/2026 15:10 - MCZ 18/05/2026 17:20 - Sem escalas
MCZ 22/05/2026 18:05 - CNF 22/05/2026 20:20 - Sem escalas"""

        data = parse_budget_text(text, "ORÇAMENTO")

        self.assertEqual(data["destination"], "Maceió")

    def test_promotional_price_label_accepts_ocr_variations(self):
        data = parse_budget_text(MACEIO_PROMO_TITLE, "ORÇAMENTO")

        self.assertEqual(data["totalPrice"], "R$ 3.188,44")

    def test_total_price_without_promotional_block(self):
        text = """Pacote Voo + Hotel 18/05/2026 - 22/05/2026
R$ 4.000,00
Preço total da reserva R$3.770,69
Preço final R$ 3.500,00
Comissão R$ 193,39"""

        data = parse_budget_text(text, "ORÇAMENTO")

        self.assertEqual(data["totalPrice"], "R$ 3.770,69")

    def test_financial_parser_ignores_negative_tax_commission_and_corrupt_values(self):
        text = """Pacote Voo + Hotel 18/05/2026 - 22/05/2026
Código promocional OFERTA R$ -1.006,14
Taxa de embarque R$ 83,96
Comissão R$ 193,39
Preço final R$ 2.994,00
R$-41494,58"""

        data = parse_budget_text(text, "ORÇAMENTO")

        self.assertEqual(data["totalPrice"], "")

    def test_gramado_top_package_price(self):
        data = parse_budget_text(GRAMADO_TEXT, "ORÇAMENTO")

        self.assertEqual(data["destination"], "Gramado")
        self.assertEqual(data["period"], "11/10/2026 a 16/10/2026")
        self.assertEqual(data["passengers"], "2 adultos")
        self.assertEqual(data["carryOnBags"], "2")
        self.assertEqual(data["personalItems"], "2")
        self.assertEqual(data["hotel"], "Hotel Fioreze Origem")
        self.assertEqual(data["mealPlan"], "Café da manhã")
        self.assertEqual(data["room"], "Quarto Casal Econômico")
        assert_flight(self, data["outboundFlight"], "11/10/2026", "CNF", "15:10", "POA", "17:30")
        assert_flight(self, data["returnFlight"], "16/10/2026", "POA", "11:25", "CNF", "13:45")
        self.assertEqual(data["totalPrice"], "R$ 3.770,69")

    def test_porto_seguro_promotional_total(self):
        data = parse_budget_text(PORTO_SEGURO_TEXT, "ORÇAMENTO")

        self.assertEqual(data["destination"], "Porto Seguro")
        self.assertEqual(data["period"], "24/08/2026 a 28/08/2026")
        self.assertEqual(data["passengers"], "2 adultos")
        self.assertEqual(data["hotel"], "Atlântida Park Hotel")
        self.assertEqual(data["room"], "LUXO Café da Manhã")
        assert_flight(self, data["outboundFlight"], "24/08/2026", "CNF", "06:05", "BPS", "07:30")
        assert_flight(self, data["returnFlight"], "28/08/2026", "BPS", "08:05", "CNF", "09:25")
        self.assertEqual(data["totalPrice"], "R$ 2.672,37")

    def test_natal_promotional_total_and_ocr_variants(self):
        data = parse_budget_text(NATAL_TEXT, "ORÇAMENTO")

        self.assertEqual(data["destination"], "Natal")
        self.assertEqual(data["period"], "17/08/2026 a 21/08/2026")
        self.assertEqual(data["hotel"], "Yax Beach Hotel Ponta Negra")
        self.assertEqual(data["mealPlan"], "Café da manhã")
        self.assertEqual(data["room"], "Standard Sem Vista")
        assert_flight(self, data["outboundFlight"], "17/08/2026", "CNF", "07:55", "NAT", "10:40")
        assert_flight(self, data["returnFlight"], "21/08/2026", "NAT", "11:20", "CNF", "14:05")
        self.assertEqual(data["totalPrice"], "R$ 2.930,23")

    def test_joao_pessoa_with_titular(self):
        data = parse_budget_text(JOAO_PESSOA_TEXT, "ORÇAMENTO")

        self.assertEqual(data["destination"], "João Pessoa")
        self.assertEqual(data["passengers"], "3 adultos")
        self.assertEqual(data["carryOnBags"], "3")
        self.assertEqual(data["personalItems"], "3")
        self.assertEqual(data["hotel"], "El Aram Beach & Convention")
        assert_flight(self, data["outboundFlight"], "05/04/2026", "CNF", "13:50", "REC", "16:20")
        assert_flight(self, data["returnFlight"], "09/04/2026", "REC", "16:10", "CNF", "18:40")
        self.assertEqual(data["totalPrice"], "R$ 3.710,39")

    def test_jericoacoara_with_transfer(self):
        data = parse_budget_text(JERICOACOARA_TEXT, "ORÇAMENTO")

        self.assertEqual(data["destination"], "Jericoacoara")
        self.assertEqual(data["hotel"], "Mini Hotel Jericoacoara")
        self.assertEqual(data["room"], "Apto Standard Casal")
        assert_flight(self, data["outboundFlight"], "06/06/2026", "CNF", "14:00", "JJD", "16:50")
        assert_flight(self, data["returnFlight"], "10/06/2026", "JJD", "17:30", "CNF", "20:20")
        self.assertTrue(data["transferIncluded"])
        self.assertEqual(data["totalPrice"], "R$ 3.264,51")

    def test_cpf_is_fixed_only_in_flight_lines(self):
        text = PORTO_SEGURO_TEXT.replace(
            "CNF 24/08/2026 6:05 - BPS", "CPF 24/08/2026 6:05 - BPS"
        ).replace(
            "BPS 28/08/2026 8:05 - CNF", "BPS 28/08/2026 8:05 - CPF"
        )
        data = parse_budget_text(text, "ORÇAMENTO")

        self.assertIn("MICHAEL SOUSA CPF:", text)
        self.assertEqual(data["outboundFlight"]["origin"], "CNF")
        self.assertEqual(data["returnFlight"]["destination"], "CNF")

    def test_flight_sections_accept_ocr_icons_and_dashes(self):
        text = PORTO_SEGURO_TEXT.replace("Ida", "✈IDA", 1)
        text = text.replace("Volta", "←Volta", 1)
        text = text.replace(
            "CNF 24/08/2026 6:05 - BPS 24/08/2026 7:30 - Sem escalas",
            "CPF 24/08/2026 6:05 — BPS 24/08/2026 7:30 – sem escala",
        )

        data = parse_budget_text(text, "ORÇAMENTO")

        assert_flight(self, data["outboundFlight"], "24/08/2026", "CNF", "06:05", "BPS", "07:30")
        assert_flight(self, data["returnFlight"], "28/08/2026", "BPS", "08:05", "CNF", "09:25")


if __name__ == "__main__":
    unittest.main()
