import unittest

from parsers.layout import build_azul_viagens_semantic_dom
from parsers.budget_parser import (
    detect_source_type,
    parse_azul_viagens_pre_coupon,
    parse_budget_multisource,
    parse_budget_text,
)
from schemas.budget import BudgetData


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


AZUL_COUPON_SUMMARY_INVALID_DATE_TEXT = """Pacote Voo + Hotel 06/09/2026 - 12/09/2026 R$ 4.099,83
Adulto 1: MICHAEL SOUSA CPF: 09250918631 Data de aniversario: 10/05/1901
Adulto 2: GABRIEL MENDES CPF: 15738672682 Data de aniversario: 15/03/2005
Hotel Golden Park Salvador - 06/09/2026 - 12/09/2026
Tipo de acomodacao: Cafe da manha
Quarto: Quarto Duplo Standard
ida
CNF 06/09/2026 17:55 - SSA 06/09/2026 19:40 - Sem escalas
Partida 06/09/2026 - 17:55 Chegada 06/09/2026 - 19:40
Azul Linhas Aereas Brasileiras:, Confins Aeroporto Internacional(CNF) - Salvador Aeroporto Internacional(SSA)
Voo: 2484, Aviao: Airbus A320
Volta
SSA 12/00/2026 10:30 - CNF 12/09/2026 12:15 - Sem escalas
Partida 12/09/2026 - 10:30 Chegada 12/09/2026 - 12:15
Azul Linhas Aereas Brasileiras:, Salvador Aeroporto Internacional(SSA) - Confins Aeroporto Internacional(CNF)
Voo: 2448, Aviao: Embraer E195-E2
DESCONTACO30 R$ -1.229,95
Encargos R$ 83,96
Taxa de embarque e/ou imposto R$ 1 75,74
Prego total da reserva R$ 3.1 29,58
Comissao R$ 143,50
Preco final R$ 2.986,08"""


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


AZUL_REAL_PROMO_TEXT = """Pacote Voo + Hotel 22/08/2026 - 26/08/2026
Adulto 1: MICHAEL SOUSA CPF: 09250918631
Adulto 2: GABRIEL MENDES CPF: 15738672682
Atlântida Park Hotel - 22/08/2026 - 26/08/2026
Tipo de acomodacao: Cafe da manha
Quarto: LUXO Cafe da Manha
Ida
CNF 22/08/2026 6:05 - BPS 22/08/2026 7:30 - Sem escalas
Volta
BPS 26/08/2026 8:05 - CNF 26/08/2026 9:25 - Sem escalas
OFERTA10
R$ -417,98
Preco total da reserva
R$ 4.007,66
PRECO TOTAL DA RESERVA
R$ 4.425,64
PRECO DE RESERVA COM CODIGOS PROMOCIONAIS APLICADA
R$ 4.007,66"""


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


AZUL_PRE_COUPON_TEXT = """Voo + Hotel

CNF 14:30 - POA 16:50 14/09/2026 - 14/09/2026
POA 11:25 - CNF 13:45 18/09/2026 - 18/09/2026

Hotel Fioreze Primo 14/09/2026 - 18/09/2026 Cafe da manha

Promocional | Traslado regular Ida e Volta do Aeroporto de Porto Alegre para os Hoteis em Gramado ou Canela
14/09/2026 - 16:50:00
2 adulto(s)

Data de entrada 14/09/2026 - Data de saida 18/09/2026 R$ 3.050,07

Encargos R$ 83,96

Taxa de embarque e/ou imposto R$ 189,22

Preco total da reserva R$ 3.323,25
"""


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

    def test_azul_package_counts_adulto_lines_as_passengers(self):
        text = """Pacote Voo + Hotel 22/08/2026 - 26/08/2026
Adulto 1: MICHAEL SOUSA
Adulto 2: GABRIEL MENDES"""

        data = parse_budget_text(text, "ORÇAMENTO")

        self.assertEqual(data["passengersCount"], 2)
        self.assertEqual(data["passengersLabel"], "2 adultos")
        self.assertEqual(data["passengers"], "2 adultos")

    def test_azul_package_counts_three_adults(self):
        text = """Pacote Voo + Hotel 22/08/2026 - 26/08/2026
Adulto 1
Adulto 2
Adulto 3"""

        data = parse_budget_text(text, "ORÇAMENTO")

        self.assertEqual(data["passengersCount"], 3)
        self.assertEqual(data["passengers"], "3 adultos")
        self.assertEqual(data["adultsCount"], 3)
        self.assertEqual(data["childrenCount"], 0)

    def test_azul_package_counts_adults_and_child_structurally(self):
        text = """Pacote Voo + Hotel 22/08/2026 - 26/08/2026
Adulto 1: MICHAEL SOUSA
Aduto 2: GABRIEL MENDES
Criança1: JOAO MENDES"""

        data = parse_budget_text(text, "ORÇAMENTO")

        self.assertEqual(data["adultsCount"], 2)
        self.assertEqual(data["childrenCount"], 1)
        self.assertEqual(data["infantsCount"], 0)
        self.assertEqual(data["passengersTotal"], 3)
        self.assertEqual(data["passengersCount"], 3)
        self.assertEqual(data["passengersLabel"], "2 adultos e 1 criança")
        self.assertEqual(data["passengers"], "2 adultos e 1 criança")
        self.assertEqual(data["carryOnBags"], "3")
        self.assertEqual(data["personalItems"], "3")

    def test_infant_is_labeled_but_not_automatically_counted_for_bags(self):
        text = """Pacote Voo + Hotel 22/08/2026 - 26/08/2026
Adulto 1
Criança 1
Bebê 1"""

        data = parse_budget_text(text, "ORÇAMENTO")

        self.assertEqual(data["passengersLabel"], "1 adulto, 1 criança e 1 bebê")
        self.assertEqual(data["passengersTotal"], 3)
        self.assertEqual(data["carryOnBags"], "2")
        self.assertEqual(data["personalItems"], "2")

    def test_azul_package_counts_numbered_passenger_lines_without_header(self):
        text = """Adulto 1
Adulto 2
Criança 1
Bebê 1"""

        data = parse_budget_text(text, "ORÇAMENTO")

        self.assertEqual(data["adultsCount"], 2)
        self.assertEqual(data["childrenCount"], 1)
        self.assertEqual(data["infantsCount"], 1)
        self.assertEqual(data["passengersCount"], 4)
        self.assertEqual(data["passengersLabel"], "2 adultos, 1 criança e 1 bebê")
        self.assertEqual(data["carryOnBags"], "3")
        self.assertEqual(data["personalItems"], "3")

    def test_bags_follow_passenger_count(self):
        data = parse_budget_text(AZUL_REAL_PROMO_TEXT, "ORÇAMENTO")

        self.assertEqual(data["passengersCount"], 2)
        self.assertEqual(data["carryOnBags"], "2")
        self.assertEqual(data["personalItems"], "2")

    def test_de_price_from_total_reservation_block(self):
        text = """PRECO TOTAL DA RESERVA
R$ 4.425,64"""

        data = parse_budget_text(text, "ORÇAMENTO")

        self.assertAlmostEqual(data["dePrice"], 4425.64)

    def test_por_price_from_promotional_reservation_block(self):
        text = """PRECO DE RESERVA COM CODIGOS PROMOCIONAIS APLICADA
R$ 4.007,66"""

        data = parse_budget_text(text, "ORÇAMENTO")

        self.assertAlmostEqual(data["porPrice"], 4007.66)

    def test_de_price_from_real_promotional_total_block(self):
        text = """PREÇO TOTAL DA RESERVA
R$ 4.494,03"""

        data = parse_budget_text(text, "ORÇAMENTO")

        self.assertAlmostEqual(data["dePrice"], 4494.03)

    def test_por_price_from_real_promotional_applied_block(self):
        text = """PREÇO DE RESERVA COM CÓDIGOS PROMOCIONAIS APLICADA
R$ 4.116,96"""

        data = parse_budget_text(text, "ORÇAMENTO")

        self.assertAlmostEqual(data["porPrice"], 4116.96)

    def test_de_price_ignores_previous_financial_summary_total(self):
        text = """Preço total da reserva
R$ 4.116,96

PREÇO TOTAL DA RESERVA
R$ 4.494,03

PREÇO DE RESERVA COM CÓDIGOS PROMOCIONAIS APLICADA
R$ 4.116,96"""

        data = parse_budget_text(text, "ORÇAMENTO")

        self.assertAlmostEqual(data["dePrice"], 4494.03)
        self.assertAlmostEqual(data["porPrice"], 4116.96)

    def test_promotional_prices_accept_glued_ocr_money(self):
        text = """PREÇO TOTAL DA RESERVA RS4.494.03
PREÇO DE RESERVA COM CODIGOS PROMOCIONAIS APLICADA R$ 4.116,96"""

        data = parse_budget_text(text, "ORÇAMENTO")

        self.assertAlmostEqual(data["dePrice"], 4494.03)
        self.assertAlmostEqual(data["porPrice"], 4116.96)

    def test_promo_summary_region_wins_over_previous_financial_summary_for_de(self):
        data = parse_budget_multisource(
            [
                {
                    "filename": "azul.png",
                    "raw_text": "",
                    "parser_source_type": "azul_viagens_package",
                    "regions": {
                        "financial_summary_region": (
                            "Preço total da reserva\n"
                            "R$ 4.116,96\n"
                            "Comissão R$ 193,39"
                        ),
                        "promo_summary_region": (
                            "PREÇO TOTAL DA RESERVA RS4.494.03\n"
                            "PREÇO DE RESERVA COM CODIGOS PROMOCIONAIS APLICADA R$ 4.116,96"
                        ),
                    },
                }
            ]
        )

        self.assertAlmostEqual(data["dePrice"], 4494.03)
        self.assertAlmostEqual(data["porPrice"], 4116.96)
        self.assertEqual(
            data["_debug"]["parser_debug"]["commercial_price_scope"],
            "promo_summary_region",
        )

    def test_promotional_price_chain_preserves_generic_de_por_values(self):
        examples = [
            ("A", "R$ 7.475,48", "R$ 6.809,55", 7475.48, 6809.55),
            ("B", "R$ 4.494,03", "R$ 4.116,96", 4494.03, 4116.96),
            ("C", "R$ 3.296,82", "R$ 2.672,37", 3296.82, 2672.37),
        ]

        for label, de_text, por_text, expected_de, expected_por in examples:
            with self.subTest(label=label):
                data = parse_budget_multisource(
                    [
                        {
                            "filename": f"financeiro-{label}.png",
                            "raw_text": (
                                "Preco total da reserva\n"
                                f"{por_text}\n"
                                "Comissao R$ 193,39"
                            ),
                            "parser_source_type": "azul_viagens_package",
                        },
                        {
                            "filename": f"promo-{label}.png",
                            "raw_text": "",
                            "parser_source_type": "azul_viagens_package",
                            "regions": {
                                "promo_summary_region": (
                                    f"PRECO TOTAL DA RESERVA {de_text}\n"
                                    "PRECO DE RESERVA COM CODIGOS PROMOCIONAIS "
                                    f"APLICADA {por_text}"
                                )
                            },
                        },
                    ]
                )
                payload = (
                    BudgetData(**data).model_dump()
                    if hasattr(BudgetData, "model_dump")
                    else BudgetData(**data).dict()
                )
                form_state = {
                    "dePrice": "",
                    "porPrice": "",
                    "totalPrice": "",
                    **payload,
                }
                parser_debug = data["_debug"]["parser_debug"]
                winner = parser_debug["commercial_price_winner"]

                self.assertAlmostEqual(data["dePrice"], expected_de)
                self.assertAlmostEqual(data["porPrice"], expected_por)
                self.assertNotEqual(data["dePrice"], data["porPrice"])
                self.assertAlmostEqual(payload["dePrice"], expected_de)
                self.assertAlmostEqual(payload["porPrice"], expected_por)
                self.assertAlmostEqual(form_state["dePrice"], expected_de)
                self.assertAlmostEqual(form_state["porPrice"], expected_por)
                self.assertEqual(
                    parser_debug["commercial_price_scope"],
                    "promo_summary_region",
                )
                self.assertIn("PRECO TOTAL DA RESERVA", winner["deMatchedText"])
                self.assertIn(
                    "PRECO DE RESERVA COM CODIGOS PROMOCIONAIS APLICADA",
                    winner["porMatchedText"],
                )
                self.assertTrue(
                    any(
                        event["field"] == "dePrice"
                        and event["action"] == "overwritten_by_promotional_block"
                        for event in parser_debug[
                            "commercial_price_reconciliation_events"
                        ]
                    )
                )

    def test_azul_complete_promotional_case_extracts_passengers_bags_and_prices(self):
        data = parse_budget_text(AZUL_REAL_PROMO_TEXT, "ORÇAMENTO")

        self.assertEqual(data["passengersCount"], 2)
        self.assertEqual(data["carryOnBags"], "2")
        self.assertEqual(data["personalItems"], "2")
        self.assertAlmostEqual(data["dePrice"], 4425.64)
        self.assertAlmostEqual(data["porPrice"], 4007.66)
        self.assertAlmostEqual(data["discountAmount"], 417.98)
        self.assertTrue(data["usedDiscountCoupon"])

    def test_detects_discount_coupon_and_code_from_separate_line(self):
        text = """Código promocional
OFERTA10
R$ -665,93"""

        data = parse_budget_text(text, "ORÇAMENTO")

        self.assertTrue(data["usedDiscountCoupon"])
        self.assertTrue(data["usedCouponDiscount"])
        self.assertEqual(data["couponCode"], "OFERTA10")

    def test_marks_coupon_when_promotional_de_por_block_exists(self):
        text = """Código promocional
PREÇO TOTAL DA RESERVA
R$ 7.475,48
PREÇO DE RESERVA COM CÓDIGOS PROMOCIONAIS APLICADA
R$ 6.809,55"""

        data = parse_budget_text(text, "ORÇAMENTO")

        self.assertTrue(data["usedDiscountCoupon"])
        self.assertTrue(data["usedCouponDiscount"])
        self.assertAlmostEqual(data["dePrice"], 7475.48)
        self.assertAlmostEqual(data["porPrice"], 6809.55)

    def test_azul_coupon_summary_reconciles_invalid_return_date_and_rejects_flight_transfer(self):
        self.assertEqual(
            detect_source_type(AZUL_COUPON_SUMMARY_INVALID_DATE_TEXT),
            "azul_viagens_coupon_summary",
        )

        data = parse_budget_multisource(
            [
                {
                    "filename": "azul_coupon_summary.txt",
                    "raw_text": AZUL_COUPON_SUMMARY_INVALID_DATE_TEXT,
                }
            ]
        )

        self.assertEqual(data["period"], "06/09/2026 a 12/09/2026")
        self.assertEqual(data["destination"], "Salvador")
        self.assertEqual(data["hotel"], "Hotel Golden Park Salvador")
        self.assertIn("Caf", data["mealPlan"])
        self.assertIn("manh", data["mealPlan"])
        self.assertEqual(data["room"], "Quarto Duplo Standard")
        self.assertEqual(data["adultsCount"], 2)
        self.assertEqual(data["passengersLabel"], "2 adultos")

        self.assertEqual(data["outboundFlight"]["date"], "06/09/2026")
        self.assertEqual(data["outboundFlight"]["origin"], "CNF")
        self.assertEqual(data["outboundFlight"]["originTime"], "17:55")
        self.assertEqual(data["outboundFlight"]["destination"], "SSA")
        self.assertEqual(data["outboundFlight"]["destinationTime"], "19:40")
        self.assertEqual(data["outboundFlight"]["stops"], "DIRETO")
        self.assertEqual(data["outboundFlight"]["flightNumber"], "2484")

        self.assertEqual(data["returnFlight"]["date"], "12/09/2026")
        self.assertNotEqual(data["returnFlight"]["date"], "12/00/2026")
        self.assertEqual(data["returnFlight"]["origin"], "SSA")
        self.assertEqual(data["returnFlight"]["originTime"], "10:30")
        self.assertEqual(data["returnFlight"]["destination"], "CNF")
        self.assertEqual(data["returnFlight"]["destinationTime"], "12:15")
        self.assertEqual(data["returnFlight"]["stops"], "DIRETO")
        self.assertEqual(data["returnFlight"]["flightNumber"], "2448")

        self.assertFalse(data["transferDetected"])
        self.assertFalse(data["transferIncluded"])
        self.assertEqual(data["transferDescription"], "")

        self.assertEqual(data["couponCode"], "DESCONTACO30")
        self.assertTrue(data["usedCouponDiscount"])
        self.assertAlmostEqual(data["discountAmount"], 1229.95)
        self.assertAlmostEqual(data["chargesPrice"], 83.96)
        self.assertAlmostEqual(data["boardingTaxPrice"], 175.74)
        self.assertAlmostEqual(data["originalTotalPrice"], 3129.58)
        self.assertAlmostEqual(data["finalPrice"], 2986.08)
        self.assertAlmostEqual(data["dePrice"], 3129.58)
        self.assertAlmostEqual(data["porPrice"], 2986.08)
        self.assertEqual(data["totalPrice"], "R$ 2.986,08")

        debug = data["_debug"]
        self.assertEqual(debug["financialDebug"]["layout"], "azul_viagens_coupon_summary")
        self.assertTrue(debug["dateReconciliation"]["invalidDatesFound"])
        self.assertEqual(
            debug["dateReconciliation"]["corrections"][0]["to"],
            "12/09/2026",
        )
        rejected_values = [
            item["value"]
            for item in debug["transferDebug"]["rejectedCandidates"]
        ]
        self.assertTrue(any("Azul Linhas Aereas" in value for value in rejected_values))

    def test_azul_budget_diagnostic_shows_passengers_bags_de_and_por(self):
        data = parse_budget_multisource(
            [
                {
                    "filename": "azul.png",
                    "raw_text": AZUL_REAL_PROMO_TEXT,
                    "parser_source_type": "azul_viagens_package",
                }
            ]
        )
        trace = data["_debug"]["field_trace"]

        self.assertEqual(trace["passengers"]["value"], "2 adultos")
        self.assertIn("Adulto", trace["passengers"]["attempted_strategy"])
        self.assertEqual(trace["adultsCount"]["value"], 2)
        self.assertEqual(trace["carryOnBags"]["value"], "2")
        self.assertEqual(trace["personalItems"]["value"], "2")
        self.assertTrue(trace["usedDiscountCoupon"]["value"])
        self.assertEqual(trace["dePrice"]["value"], "R$ 4.425,64")
        self.assertEqual(trace["porPrice"]["value"], "R$ 4.007,66")
        self.assertIn("bloco promocional inferior", trace["dePrice"]["attempted_strategy"])
        self.assertIn("bloco promocional inferior", trace["porPrice"]["attempted_strategy"])
        self.assertIn("PRECO TOTAL DA RESERVA", trace["dePrice"]["matched_text"])
        self.assertIn(
            "PRECO DE RESERVA COM CODIGOS PROMOCIONAIS APLICADA",
            trace["porPrice"]["matched_text"],
        )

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
        self.assertEqual(data["passengers"], "2 adultos")
        self.assertEqual(data["passengersCount"], 2)
        self.assertEqual(data["carryOnBags"], "2")
        self.assertEqual(data["personalItems"], "2")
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
        self.assertTrue(data["transferDetected"])
        self.assertFalse(data["transferIncluded"])
        self.assertEqual(data["transferIncludedSource"], "default")
        self.assertEqual(data["totalPrice"], "R$ 3.264,51")

    def test_azul_viagens_regions_merge_package_financial_and_transfer(self):
        data = parse_budget_multisource(
            [
                {
                    "filename": "gramado.png",
                    "raw_text": "",
                    "layout": "azul_viagens_budget",
                    "regions": {
                        "package_details_region": (
                            "Pacote Voo + Hotel 11/10/2026 - 16/10/2026\n"
                            "Adulto 1: MICHAEL SOUSA\n"
                            "Adulto 2: GABRIEL MENDES\n"
                            "Adulto 3: ANA COSTA\n"
                            "Hotel Fioreze Origem - 11/10/2026 - 16/10/2026\n"
                            "Av. das Hortensias, 1207 - Centro - Gramado - RS\n"
                            "Tipo de acomodacao: Cafe da manha\n"
                            "Quarto: Quarto Casal Economico\n"
                            "Ida\n"
                            "CNF 11/10/2026 15:10 - POA 11/10/2026 17:30 - Sem escalas\n"
                            "Volta\n"
                            "POA 16/10/2026 11:25 - CNF 16/10/2026 13:45 - Sem escalas\n"
                            "Traslado Promocional | Traslado regular Ida e Volta Aeroporto de Porto Alegre para Gramado"
                        ),
                        "financial_summary_region": (
                            "Preco total da reserva R$ 4.100,00\n"
                            "Codigo promocional GRAMADO R$ -800,00\n"
                            "Taxa de embarque e/ou imposto R$ 123,45\n"
                            "Comissao R$ 193,39\n"
                            "Preco final R$ 3.300,00"
                        ),
                        "promo_summary_region": (
                            "PRECO DE RESERVA COM CODIGOS PROMOCIONAIS APLICADA R$ 3.423,45"
                        ),
                    },
                }
            ]
        )

        self.assertEqual(data["destination"], "Gramado")
        self.assertEqual(data["period"], "11/10/2026 a 16/10/2026")
        self.assertEqual(data["passengers"], "3 adultos")
        self.assertEqual(data["hotel"], "Hotel Fioreze Origem")
        self.assertTrue(data["transferDetected"])
        self.assertFalse(data["transferIncluded"])
        self.assertEqual(data["transferIncludedSource"], "default")
        self.assertIn("Traslado", data["transferDescriptionCandidate"])
        self.assertEqual(data["totalPrice"], "R$ 3.423,45")
        self.assertEqual(data["_debug"]["regional_strategy"], "regional_ocr")
        self.assertEqual(len(data["_debug"]["regions"]), 3)
        trace = data["_debug"]["field_trace"]
        self.assertEqual(trace["passengers"]["value"], "3 adultos")
        self.assertIn("Adulto", trace["passengers"]["attempted_strategy"])
        self.assertEqual(trace["carryOnBags"]["value"], "3")
        self.assertEqual(
            trace["carryOnBags"]["attempted_strategy"],
            "Derivado de adultos + crianças.",
        )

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

    def test_azul_viagens_semantic_dom_builds_module_blocks(self):
        text = """Pacote Voo + Hotel 17/08/2026 - 21/08/2026
Adulto 1: Maria Souza
Adulto 2: Joao Souza
Crianca 1: Ana Souza
Bebe 1: Pedro Souza
Yax Beach Hotel Ponta Negra - 17/08/2026 - 21/08/2026
Tipo de acomodacao: Cafe da manha
Quarto: Standard Sem Vista
Ida
CNF 17/08/2026 07:55 - NAT 17/08/2026 10:40 - Sem escala
Volta
NAT 21/08/2026 11:20 - CNF 21/08/2026 14:05 - Sem escalas
Codigo promocional ESQUENTA R$ -671,69
PRECO TOTAL DA RESERVA
R$ 3.601,92
PRECO DE RESERVA COM CODIGOS PROMOCIONAIS APLICADA
R$ 2.930,23"""

        dom = build_azul_viagens_semantic_dom(text)
        blocks = {block.role: block for block in dom.blocks}

        self.assertEqual(dom.source_type, "azul_viagens")
        self.assertIn("package_header_block", blocks)
        self.assertIn("passenger_block", blocks)
        self.assertIn("flight_block", blocks)
        self.assertIn("price_block", blocks)
        self.assertIn("coupon_block", blocks)
        self.assertEqual(blocks["passenger_block"].fields["adultsCount"], 2)
        self.assertEqual(blocks["passenger_block"].fields["childrenCount"], 1)
        self.assertEqual(blocks["passenger_block"].fields["infantsCount"], 1)
        self.assertEqual(blocks["passenger_block"].fields["carryOnBags"], 3)
        self.assertAlmostEqual(blocks["price_block"].fields["dePrice"], 3601.92)
        self.assertAlmostEqual(blocks["price_block"].fields["porPrice"], 2930.23)
        self.assertTrue(blocks["coupon_block"].fields["usedCouponDiscount"])

        data = parse_budget_multisource(
            [{"filename": "azul.txt", "raw_text": text, "layout": "azul_viagens_budget"}]
        )

        semantic_debug = data["_debug"]["semanticDom"]
        self.assertEqual(semantic_debug["sourceType"], "azul_viagens")
        self.assertIn("passenger_block", semantic_debug["blocksBuilt"])
        self.assertIn("price_block", semantic_debug["blocksBuilt"])

    def test_azul_viagens_pre_coupon_parser_extracts_and_calculates_coupon(self):
        self.assertEqual(detect_source_type(AZUL_PRE_COUPON_TEXT), "azul_viagens_pre_coupon")

        data = parse_azul_viagens_pre_coupon(
            AZUL_PRE_COUPON_TEXT,
            coupon_percent=10,
        )["data"]

        self.assertEqual(data["layout"], "azul_viagens_pre_coupon")
        self.assertEqual(data["sourceType"], "azul_viagens_pre_coupon")
        self.assertEqual(data["outboundFlight"]["origin"], "CNF")
        self.assertEqual(data["outboundFlight"]["originTime"], "14:30")
        self.assertEqual(data["outboundFlight"]["destination"], "POA")
        self.assertEqual(data["outboundFlight"]["destinationTime"], "16:50")
        self.assertEqual(data["outboundFlight"]["date"], "14/09/2026")
        self.assertEqual(data["outboundFlight"]["stops"], "DIRETO")
        self.assertEqual(data["returnFlight"]["origin"], "POA")
        self.assertEqual(data["returnFlight"]["originTime"], "11:25")
        self.assertEqual(data["returnFlight"]["destination"], "CNF")
        self.assertEqual(data["returnFlight"]["destinationTime"], "13:45")
        self.assertEqual(data["returnFlight"]["date"], "18/09/2026")
        self.assertEqual(data["returnFlight"]["stops"], "DIRETO")
        self.assertEqual(data["hotel"], "Hotel Fioreze Primo")
        self.assertEqual(data["period"], "14/09/2026 a 18/09/2026")
        self.assertEqual(data["mealPlan"], "Café da manhã")
        self.assertTrue(data["transferDetected"])
        self.assertFalse(data["transferIncluded"])
        self.assertEqual(data["transferIncludedSource"], "default")
        self.assertIn("Traslado", data["transferDescriptionCandidate"])
        self.assertEqual(data["adultsCount"], 2)
        self.assertEqual(data["childrenCount"], 0)
        self.assertEqual(data["infantsCount"], 0)
        self.assertEqual(data["passengersLabel"], "2 adultos")
        self.assertEqual(data["carryOnBags"], "2")
        self.assertEqual(data["personalItems"], "2")
        self.assertAlmostEqual(data["basePackagePrice"], 3050.07)
        self.assertAlmostEqual(data["chargesPrice"], 83.96)
        self.assertAlmostEqual(data["boardingTaxPrice"], 189.22)
        self.assertAlmostEqual(data["originalTotalPrice"], 3323.25)
        self.assertAlmostEqual(data["couponPercent"], 10.0)
        self.assertAlmostEqual(data["couponDiscountValue"], 305.01)
        self.assertAlmostEqual(data["promotionalBasePrice"], 2745.06)
        self.assertAlmostEqual(data["finalPrice"], 3018.24)
        self.assertAlmostEqual(data["dePrice"], 3323.25)
        self.assertAlmostEqual(data["porPrice"], 3018.24)
        self.assertTrue(data["usedCouponDiscount"])

    def test_azul_viagens_pre_coupon_semantic_dom_and_multisource(self):
        dom = build_azul_viagens_semantic_dom(AZUL_PRE_COUPON_TEXT)
        blocks = {block.role: block for block in dom.blocks}

        self.assertEqual(dom.source_type, "azul_viagens_pre_coupon")
        for role in [
            "package_summary_block",
            "flight_summary_block",
            "lodging_summary_block",
            "transfer_summary_block",
            "pre_coupon_price_block",
            "passenger_summary_block",
        ]:
            self.assertIn(role, blocks)

        self.assertAlmostEqual(blocks["pre_coupon_price_block"].fields["basePackagePrice"], 3050.07)
        self.assertAlmostEqual(blocks["pre_coupon_price_block"].fields["chargesPrice"], 83.96)
        self.assertAlmostEqual(blocks["pre_coupon_price_block"].fields["boardingTaxPrice"], 189.22)
        self.assertAlmostEqual(blocks["pre_coupon_price_block"].fields["originalTotalPrice"], 3323.25)

        data = parse_budget_multisource(
            [{"filename": "azul-pre.txt", "raw_text": AZUL_PRE_COUPON_TEXT}],
            message="couponPercent=10",
        )

        self.assertEqual(data["_debug"]["source_type"], "azul_viagens_pre_coupon")
        self.assertEqual(data["_debug"]["semanticDom"]["sourceType"], "azul_viagens_pre_coupon")
        self.assertAlmostEqual(data["dePrice"], 3323.25)
        self.assertAlmostEqual(data["porPrice"], 3018.24)
        self.assertAlmostEqual(data["pricePerPerson"], 1509.12)


if __name__ == "__main__":
    unittest.main()
