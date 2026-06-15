import unittest
from pathlib import Path

from parsers.layout import build_hotel_do_semantic_dom
from parsers.hotel_do_parser import (
    apply_hotel_do_logical_validations,
    detect_hotel_do_source_type,
    empty_hotel_do_data,
    parse_hotel_do_multisource,
    parse_hotel_do_total_price,
    parse_hotel_do_total_price_with_debug,
    parse_hotel_do_text,
    parse_flight_with_airline_parser,
    segment_hotel_do_blocks,
    split_mixed_single_image_blocks,
    split_ticketed_single_image_blocks,
    sync_aliases,
)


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


HOTEL_DO_LODGING_TEXT = """rs 3.270

TOTAL

Tarifa Pública

Colina Lagos Hotel

Você pode cancelar grátis até 10/09/2026 às 18h00

Rua Borges Medelro, 511

Check in

Check out

Qui. 24 set. 2026

Ter. 29 set. 2026

14:00

12:00

5 noites, 2 adultos

Do Aeroporto Salgado Filho ao

Colina Lagos Hotel

IDA

VOLTA

Qui, 24 set. 2026

Ter. 29 set. 2026

12:30

4:00

Traslado Compartilhado em Gramado: Minivan Standard"""


HOTEL_DO_FLIGHT_TEXT = """Belo Horizonte

Florianópolis

qui. 24 set - ter. 29 set

2 Passageiros

Economy

Belo Horizonte a Florianópolis qui., 24 de set.

1 parada

7:10 CNF

11:05 FLN

Operado pela LATAM Airlines Brasil

8.232 milhas + BRL 33,56

Florianópolis a Belo Horizonte ter., 29 de set.

1 parada

11:45 FLN

17:20 CNF

Operado pela LATAM Airlines Brasil

9.147 milhas + BRL 53,96"""

HOTEL_DO_MIXED_SINGLE_IMAGE_TEXT = """Pacote para 1 pessoa
R$ 3.422

Impostos, taxas e encargos
R$ 987

TOTAL
R$ 4.409
Tarifa Líquida

Taxas adicionais
Tarifas do destino
R$ 8,50

Detalhe da compra

Belo Horizonte - São Paulo
Ida e volta, 1 adulto

IDA
Qui. 28 mai. 2026

Gol

CNF
07:15

Direto

CGH
08:35

Duração
1h 20m

VOLTA
Sex. 29 mai. 2026

Gol

CGH
14:40

Direto

CNF
16:05

Duração
1h 25m

Canopy by Hilton São Paulo
Jardins

Você pode cancelar grátis até 27/05/2026 às 15h00

Rua Saint Hilaire, 40 - Jardim Paulista, São Paulo

Check in
Qui. 28 mai. 2026
15:00

Check out
Sex. 29 mai. 2026
12:00

1 noite, 1 adulto

Quarto Standard
1 casal extra-grande(s)

Café da manna"""

HOTEL_DO_MIXED_GROUPED_VERTICAL_TEXT = """Pacote para 1 pessoa

RS 3.422

RS 987

Impostos, taxas e encargos

rs 4.409

TOTAL

Tarifa Líquida

Detalhe da compra

Belo Horizonte - São Paulo

Ida e volta, 1 adulto

IDA

Qui. 28 mai. 2026

Got Gol

CNF

Direto

CGH

Duração

07:15

08:35

1h 20m

VOLTA

Sex. 29 mai. 2026

Got Gol

CGH

CNF

Duração

Direto

14:40

16:05

1h 25m

Canopy by Hilton São Paulo

Jardins

Você pode cancelar grátis até 27/05/2026 às 15h00

Rua Saint Hilaire, 40 - Jardim Paulista, São Paulo

Check in

Check out

Qui. 28 mai. 2026

Sex. 29 mai. 2026

15:00

12:00

1 noite, 1 adulto

Quarto Standard

1 casal extra-grande(s)

Café da manhã"""


HOTEL_DO_RECIFE_MIXED_NO_DETAIL_TEXT = """TOTAL
R$ 3.791
Tarifa Publica

Belo Horizonte - Recife
Ida e volta, 2 adultos

IDA
Dom. 02 aga. 2026
LATAM Airlines Group
CNF
REC
1 escala
Duracao
07:10
12:40
5h30m

VOLTA
Qui. 06 ago. 2026
LATAM Airlines Group
REC
CNF
1 escala
Duracao
13:35
19:20
5h45m

Pousada Porto de Galinhas
Voce pode cancelar gratis ate 01/08/2026 as 14h00

Loteamento Merepe III, Quadra 8C, Lotes 4 e 5
Ver mapa

Check in
Check out

Dom. 02 ago. 2026
Qui. 06 ago. 2026

14:00
11:00

4 noites, 2 adultos

Do Aeroporto Guararapes Intl ao
Pousada Porto de Galinhas

IDA
VOLTA

Dom. 02 ago. 2026
Qui. 06 ago. 2026

13:15
10:00

Traslado Compartilhado em Porto de Galinhas: Minivan Premium"""


HOTEL_DO_RECIFE_MIXED_NOISY_RAW_TEXT = """TOTAL R$ 3.791
Tarifa Publica
Detalhe da compra
Belo Horizonte - Recife
Ida e volta, 2 adultos

IDA
Dom. 02 ago. 2026
3 LATAM Airlines Group ®
CNF 4 la REC Duracao
07:10 Se 12:40 sh30m

VOLTA
Qui. 06 ago. 2026
3 LATAM Airlines Group ®
REC CNF Duracao
13:35 ego 19:20 snasm

Pousada Porto de Galinhas
Voce pode cancelar gratis ate 01/08/2026 as 14h00
Check in Check out
Dom. 02 ago. 2026 Qui. 06 ago. 2026
14:00 11:00
4 noites, 2 adultos
Quarto Standard
SI Buffet de cafe da manha

Do Aeroporto Guararapes Intl ao
Pousada Porto de Galinhas
IDA VOLTA
Dom. 02 ago. 2026 Qui. 06 ago. 2026
13:15 10:00
Traslado Compartilhado em Porto de Galinhas: Minivan
Premium
Ver detalhes"""


HOTEL_DO_TICKETED_SINGLE_IMAGE_TEXT = (
    Path(__file__).parent
    / "fixtures"
    / "hotel_do"
    / "ticketed_single_image_real_ocr.txt"
).read_text(encoding="utf-8")


HOTEL_DO_LODGING_ONLY_SIMPLE_TEXT = """Ver detalhes v
TOTAL R$ 1.702
Tarifa Publica
Seu ganho pela venda
Comissao R$ 204,13
Detalhe da compra

Quality Suites Alphaville

KKK

Alameda Mamore 333

Check in Check out

Sex. 24 abr. 2026 Seg. 27 abr. 2026

14:00 12:00

3 noites, 1 adulto

Suite SUPERIOR

Caf\u00e9 da manh\u00e3"""


class HotelDoParserTest(unittest.TestCase):
    def test_lodging_only_simple_card_overrides_supplied_mixed_source(self):
        data = parse_hotel_do_multisource(
            [
                {
                    "filename": "quality-suites.png",
                    "raw_text": HOTEL_DO_LODGING_ONLY_SIMPLE_TEXT,
                    "source_type": "hotel_do_mixed",
                }
            ]
        )

        self.assertEqual(data["_debug"]["source_type"], "hotel_do_lodging_only")
        self.assertEqual(data["totalPrice"], "1702.00")
        self.assertEqual(data["valor_total"], "R$ 1.702,00")
        self.assertEqual(data["hotel"], "Quality Suites Alphaville")
        self.assertEqual(data["checkInDate"], "24/04/2026")
        self.assertEqual(data["checkOutDate"], "27/04/2026")
        self.assertEqual(data["checkInTime"], "14:00")
        self.assertEqual(data["checkOutTime"], "12:00")
        self.assertEqual(data["periodo"], "24/04/2026 a 27/04/2026")
        self.assertEqual(data["period"], "24/04/2026 a 27/04/2026")
        self.assertEqual(data["nights"], 3)
        self.assertEqual(data["adultsCount"], 1)
        self.assertEqual(data["childrenCount"], 0)
        self.assertEqual(data["infantsCount"], 0)
        self.assertEqual(data["passengersTotal"], 1)
        self.assertEqual(data["quantidade_passageiros"], 1)
        self.assertEqual(data["passengersLabel"], "1 adulto")
        self.assertEqual(data["passengers"], "1 adulto")
        self.assertEqual(data["carryOnBags"], "1")
        self.assertEqual(data["personalItems"], "1")
        self.assertEqual(data["quarto"], "Suite SUPERIOR")
        self.assertEqual(data["room"], "Suite SUPERIOR")
        self.assertEqual(data["alimentacao"], "Caf\u00e9 da manh\u00e3")
        self.assertEqual(data["mealPlan"], "Caf\u00e9 da manh\u00e3")
        self.assertFalse(data["transferIncluded"])
        self.assertFalse(data["translado_incluso"])
        self.assertEqual(data["outboundFlight"], empty_hotel_do_data()["outboundFlight"])
        self.assertEqual(data["returnFlight"], empty_hotel_do_data()["returnFlight"])

        blocks = data["_debug"]["semantic_blocks"]
        self.assertTrue(blocks["price_block"])
        self.assertTrue(blocks["lodging_block"])
        self.assertFalse(blocks["combined_flight_block"])
        self.assertFalse(blocks["transfer_block"])
        self.assertEqual(
            data["_debug"]["field_sources"]["hotel"]["source_block"],
            "raw_text_original",
        )
        self.assertEqual(
            data["_debug"]["field_trace"]["outboundFlight"]["status"],
            "not_applicable",
        )
        self.assertEqual(
            data["_debug"]["field_trace"]["transferDescription"]["status"],
            "not_applicable",
        )

    def test_lodging_extracts_adults_children_and_eligible_bags(self):
        text = """TOTAL
R$ 2.900,00
Colina Lagos Hotel
Check in
Qua. 05 ago. 2026
Check out
Dom. 09 ago. 2026
3 noites, 2 adultos, 1 criança"""

        data = parse_hotel_do_text(text)

        self.assertEqual(data["nights"], 3)
        self.assertEqual(data["adultsCount"], 2)
        self.assertEqual(data["childrenCount"], 1)
        self.assertEqual(data["infantsCount"], 0)
        self.assertEqual(data["passengersTotal"], 3)
        self.assertEqual(data["quantidade_passageiros"], 3)
        self.assertEqual(data["passengersLabel"], "2 adultos e 1 criança")
        self.assertEqual(data["passengers"], "2 adultos e 1 criança")
        self.assertEqual(data["carryOnBags"], "3")
        self.assertEqual(data["personalItems"], "3")

    def test_lodging_counts_two_children_and_ignores_existing_bed_infant(self):
        data = parse_hotel_do_text(
            """Hotel Rosenbrock
Check in
Ter. 22 dez. 2026
Check out
Ter. 29 dez. 2026
7 noites, 2 adultos, 2 crianças
1 bebê(s) em camas existentes"""
        )

        self.assertEqual(data["adultsCount"], 2)
        self.assertEqual(data["childrenCount"], 2)
        self.assertEqual(data["infantsCount"], 0)
        self.assertEqual(data["passengersTotal"], 4)
        self.assertEqual(data["passengersLabel"], "2 adultos e 2 crianças")
        self.assertEqual(data["carryOnBags"], "4")
        self.assertEqual(data["personalItems"], "4")

    def test_lodging_counts_explicit_infant_when_in_passenger_summary(self):
        data = parse_hotel_do_text("2 adultos, 1 criança, 1 bebê")

        self.assertEqual(data["adultsCount"], 2)
        self.assertEqual(data["childrenCount"], 1)
        self.assertEqual(data["infantsCount"], 1)
        self.assertEqual(data["passengersTotal"], 4)
        self.assertEqual(data["passengersLabel"], "2 adultos, 1 criança e 1 bebê")
        self.assertEqual(data["carryOnBags"], "3")
        self.assertEqual(data["personalItems"], "3")

    def test_lodging_counts_adult_with_ocr_noise(self):
        data = parse_hotel_do_text("4 noites, 1 aculto")

        self.assertEqual(data["adultsCount"], 1)
        self.assertEqual(data["childrenCount"], 0)
        self.assertEqual(data["infantsCount"], 0)
        self.assertEqual(data["passengersCount"], 1)
        self.assertEqual(data["passengersLabel"], "1 adulto")
        self.assertEqual(data["carryOnBags"], "1")
        self.assertEqual(data["personalItems"], "1")

    def test_hotel_name_discards_policy_line_before_cancellation(self):
        data = parse_hotel_do_text(
            """Ver política de alterações e cancelamentos
Hotel Rosenbrock
Você pode cancelar grátis até 20/12/2026 às 14h00
Checkin Check out
Ter. 22 dez. 2026
Ter. 29 dez. 2026
14:00
12:00
7 noites, 2 adultos, 2 crianças
QUARTO TRIPLO STANDARD
Buffet de café da manhã"""
        )

        self.assertEqual(data["hotel"], "Hotel Rosenbrock")
        self.assertEqual(data["period"], "22/12/2026 a 29/12/2026")
        self.assertEqual(data["adultsCount"], 2)
        self.assertEqual(data["childrenCount"], 2)
        self.assertEqual(data["infantsCount"], 0)
        self.assertEqual(data["passengersLabel"], "2 adultos e 2 crianças")
        self.assertEqual(data["room"], "QUARTO TRIPLO STANDARD")
        self.assertEqual(data["mealPlan"], "Buffet de café da manhã")

    def test_total_near_total_label_wins_over_partial_amounts(self):
        data = parse_hotel_do_text(
            """Pacote para 1 pessoa
R$ 4.291
RS 1917
Impostos, taxas e encargos
Desconto do pacote
-R$59
TOTAL
rs 6.149
Tarifa Pública"""
        )

        self.assertEqual(data["totalPrice"], "6149.00")
        self.assertEqual(data["valor_total"], "R$ 6.149,00")

    def test_mixed_combined_latam_direct_case_preserves_all_blocks(self):
        data = parse_hotel_do_multisource(
            [
                {
                    "filename": "hotel_do_mixed.txt",
                    "raw_text": """Pacote para 1 pessoa
R$ 4.291
RS 1917
Impostos, taxas e encargos
Desconto do pacote
-R$59
TOTAL
rs 6.149
Tarifa Pública
Detalhe da compra
Belo Horizonte - Porto Alegre
Ida e volta, 1 adutto
IDA
Seg. 27 jul. 2026
LATAM Airlines Group
CNF
Direto
Duração
07:55
10:10
2h15m
VOLTA
Sex. 31 jul. 2026
LATAM Airlines Group
POA
Direto
Duração
17:35
19:45
2h10m
Política de alterações e cancelamentos
Ver política de alterações e cancelamentos
Hotel Monte Felice Bosque
Rua Gil 140
Checkin
Check out
Seg. 27 jul. 2026
Sex. 31 jul. 2026
14:00
12:00
4 noites, 1 aculto
Ocultar detalhes
Quarto casal ou duplo econômico
2 individual(is)
Café da manhã
Do Aeroporto Salgado Filho ao
Hotel Monte Felice Bosque
IDA
VOLTA
Seg. 27 jul. 2026
Sex. 31 jul. 2026
11:15
11:15
Traslado Compartilhado em Gramado: Minivan Standard""",
                }
            ]
        )

        self.assertEqual(data["destination"], "Porto Alegre")
        self.assertEqual(data["period"], "27/07/2026 a 31/07/2026")
        self.assertEqual(data["totalPrice"], "6149.00")
        self.assertEqual(data["adultsCount"], 1)
        self.assertEqual(data["childrenCount"], 0)
        self.assertEqual(data["infantsCount"], 0)
        self.assertEqual(data["passengersCount"], 1)
        self.assertEqual(data["passengersLabel"], "1 adulto")
        self.assertEqual(data["mainAirline"], "LATAM")
        self.assertEqual(data["airline"], "LATAM")
        self.assertEqual(data["outboundFlight"]["airline"], "LATAM")
        self.assertEqual(data["outboundFlight"]["date"], "27/07/2026")
        self.assertEqual(data["outboundFlight"]["origin"], "CNF")
        self.assertEqual(data["outboundFlight"]["originTime"], "07:55")
        self.assertEqual(data["outboundFlight"]["destination"], "POA")
        self.assertEqual(data["outboundFlight"]["destinationTime"], "10:10")
        self.assertEqual(data["outboundFlight"]["stops"], "DIRETO")
        self.assertEqual(data["returnFlight"]["airline"], "LATAM")
        self.assertEqual(data["returnFlight"]["date"], "31/07/2026")
        self.assertEqual(data["returnFlight"]["origin"], "POA")
        self.assertEqual(data["returnFlight"]["originTime"], "17:35")
        self.assertEqual(data["returnFlight"]["destination"], "CNF")
        self.assertEqual(data["returnFlight"]["destinationTime"], "19:45")
        self.assertEqual(data["returnFlight"]["stops"], "DIRETO")
        self.assertEqual(data["hotel"], "Hotel Monte Felice Bosque")
        self.assertEqual(data["room"], "Quarto casal ou duplo econômico")
        self.assertEqual(data["mealPlan"], "Café da manhã")
        self.assertTrue(data["transferDetected"])
        self.assertFalse(data["transferIncluded"])
        self.assertFalse(data["translado_incluso"])
        self.assertEqual(data["transferIncludedSource"], "default")
        self.assertEqual(
            data["transferDescription"],
            "Traslado Compartilhado em Gramado: Minivan Standard",
        )
        self.assertEqual(
            data["transferDescriptionCandidate"],
            "Traslado Compartilhado em Gramado: Minivan Standard",
        )
        self.assertEqual(data["transferOutboundDate"], "27/07/2026")
        self.assertEqual(data["transferOutboundTime"], "11:15")
        self.assertEqual(data["transferReturnDate"], "31/07/2026")
        self.assertEqual(data["transferReturnTime"], "11:15")

    def test_transfer_reconstructs_single_digit_1115_when_pair_confirms(self):
        data = parse_hotel_do_text(
            """Do Aeroporto Salgado Filho ao
Hotel Monte Felice Bosque
IDA
Seg. 27 jul. 2026
1:15
VOLTA
Sex. 31 jul. 2026
11:15
Traslado Compartilhado em Gramado: Minivan Standard"""
        )

        self.assertTrue(data["transferDetected"])
        self.assertFalse(data["transferIncluded"])
        self.assertEqual(data["transferIncludedSource"], "default")
        self.assertEqual(data["transferOutboundTime"], "11:15")
        self.assertEqual(data["transferReturnTime"], "11:15")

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

    def test_hotel_do_multisource_lodging_transfer_and_flights(self):
        data = parse_hotel_do_multisource(
            [
                {
                    "filename": "clipboard-20260514-150051.png",
                    "raw_text": HOTEL_DO_LODGING_TEXT,
                },
                {
                    "filename": "clipboard-20260514-150206.png",
                    "raw_text": HOTEL_DO_FLIGHT_TEXT,
                },
            ]
        )

        self.assertEqual(
            detect_hotel_do_source_type(HOTEL_DO_LODGING_TEXT),
            "hotel_do_mixed",
        )
        self.assertIn(
            detect_hotel_do_source_type(HOTEL_DO_FLIGHT_TEXT),
            ("hotel_do_flight_latam", "hotel_do_flight"),
        )
        self.assertEqual(data["hotel"], "Colina Lagos Hotel")
        self.assertEqual(data["valor_total"], "R$ 3.270,00")
        self.assertEqual(data["totalPrice"], "3270.00")
        self.assertEqual(data["quantidade_passageiros"], 2)
        self.assertEqual(data["passengers"], "2 adultos")
        self.assertEqual(data["nights"], 5)
        self.assertTrue(data["transferDetected"])
        self.assertFalse(data["translado_incluso"])
        self.assertFalse(data["transferIncluded"])
        self.assertEqual(data["transferIncludedSource"], "default")
        self.assertIn("Minivan Standard", data["transferDescription"])
        self.assertIn("Minivan Standard", data["transferDescriptionCandidate"])
        self.assertEqual(data["transferOutboundDate"], "24/09/2026")
        self.assertEqual(data["transferOutboundTime"], "12:30")
        self.assertEqual(data["transferReturnDate"], "29/09/2026")
        self.assertEqual(data["transferReturnTime"], "04:00")

        self.assertEqual(data["destino"], "Florianópolis")
        self.assertEqual(data["periodo"], "24/09/2026 a 29/09/2026")
        self.assertEqual(data["alimentacao"], "")
        self.assertEqual(data["quarto"], "")

        self.assertEqual(data["outboundFlight"]["date"], "24/09/2026")
        self.assertEqual(data["outboundFlight"]["origin"], "CNF")
        self.assertEqual(data["outboundFlight"]["originTime"], "07:10")
        self.assertEqual(data["outboundFlight"]["destination"], "FLN")
        self.assertEqual(data["outboundFlight"]["destinationTime"], "11:05")
        self.assertEqual(data["outboundFlight"]["stops"], "1 PARADA")
        self.assertEqual(data["outboundFlight"]["airline"], "LATAM")

        self.assertEqual(data["returnFlight"]["date"], "29/09/2026")
        self.assertEqual(data["returnFlight"]["origin"], "FLN")
        self.assertEqual(data["returnFlight"]["originTime"], "11:45")
        self.assertEqual(data["returnFlight"]["destination"], "CNF")
        self.assertEqual(data["returnFlight"]["destinationTime"], "17:20")
        self.assertEqual(data["returnFlight"]["stops"], "1 PARADA")
        self.assertEqual(data["returnFlight"]["airline"], "LATAM")

        debug = data["_debug"]
        self.assertEqual(
            debug["field_sources"]["hotel"]["filename"],
            "clipboard-20260514-150051.png",
        )
        self.assertEqual(
            debug["field_sources"]["horario_saida_ida"]["filename"],
            "clipboard-20260514-150206.png",
        )
        self.assertEqual(
            debug["field_sources"]["transferDetected"]["filename"],
            "clipboard-20260514-150051.png",
        )

    def test_hotel_do_regions_merge_lodging_transfer_value_and_flight(self):
        data = parse_hotel_do_multisource(
            [
                {
                    "filename": "hotel-region.png",
                    "raw_text": "",
                    "layout": "hotel_do",
                    "regions": {
                        "lodging_region": (
                            "TOTAL\n"
                            "R$ 3.270\n"
                            "Tarifa Publica\n"
                            "Colina Lagos Hotel\n"
                            "Check in\n"
                            "Qui. 24 set. 2026\n"
                            "Check out\n"
                            "Ter. 29 set. 2026\n"
                            "5 noites, 2 adultos"
                        ),
                        "transfer_region": (
                            "Do Aeroporto Salgado Filho ao Colina Lagos Hotel\n"
                            "IDA Qui, 24 set. 2026 12:30\n"
                            "VOLTA Ter, 29 set. 2026 4:00\n"
                            "Traslado Compartilhado em Gramado: Minivan Standard"
                        ),
                        "flight_region": (
                            "Belo Horizonte a Florianopolis qui., 24 de set.\n"
                            "1 parada\n"
                            "7:10 CNF\n"
                            "11:05 FLN\n"
                            "Operado pela LATAM Airlines Brasil\n\n"
                            "Florianopolis a Belo Horizonte ter., 29 de set.\n"
                            "1 parada\n"
                            "11:45 FLN\n"
                            "17:20 CNF\n"
                            "Operado pela LATAM Airlines Brasil"
                        ),
                    },
                }
            ]
        )

        self.assertEqual(data["hotel"], "Colina Lagos Hotel")
        self.assertEqual(data["valor_total"], "R$ 3.270,00")
        self.assertTrue(data["transferDetected"])
        self.assertFalse(data["transferIncluded"])
        self.assertEqual(data["transferIncludedSource"], "default")
        self.assertIn("Minivan Standard", data["transferDescription"])
        self.assertIn("Minivan Standard", data["transferDescriptionCandidate"])
        self.assertEqual(data["transferOutboundDate"], "24/09/2026")
        self.assertEqual(data["transferReturnTime"], "04:00")
        self.assertEqual(data["outboundFlight"]["origin"], "CNF")
        self.assertEqual(data["outboundFlight"]["destination"], "FLN")
        self.assertEqual(data["returnFlight"]["origin"], "FLN")
        self.assertEqual(data["returnFlight"]["destination"], "CNF")


class HotelDoMixedSingleImageTest(unittest.TestCase):
    def test_classifies_single_image_with_flight_lodging_and_total(self):
        self.assertEqual(
            detect_hotel_do_source_type(HOTEL_DO_MIXED_SINGLE_IMAGE_TEXT),
            "hotel_do_mixed_single_image",
        )

    def test_total_price_comes_from_explicit_total(self):
        data = parse_hotel_do_text(HOTEL_DO_MIXED_SINGLE_IMAGE_TEXT)

        self.assertEqual(data["valor_total"], "R$ 4.409,00")
        self.assertEqual(data["totalPrice"], 4409.0)

    def test_total_price_accepts_amount_before_total_label(self):
        data = parse_hotel_do_text(HOTEL_DO_MIXED_GROUPED_VERTICAL_TEXT)

        self.assertEqual(data["valor_total"], "R$ 4.409,00")
        self.assertEqual(data["totalPrice"], 4409.0)

    def test_route_after_purchase_detail_never_wins_as_hotel(self):
        text = """TOTAL rs 6.304
Tarifa Pública
Detalhe da compra
Belo Horizonte - São Paulo
Ida e volta, 1 adulto
IDA
Seg. 28 dez. 2026
Gol
CNF Diet CGH Duração
08:50 E. 10:20
VOLTA
Sex. 08 jan. 2027
Gol
GRU Direto CNF Duração
17:15 18:30
Hotel Nacional Inn Guarujá
xk
Rua Luis Bianceni 159
Check in Check out
Seg. 28 dez. 2026 Sex. 08 jan. 2027
15:00 12:00
APARTAMENTO SUPERIOR
Café da manhã"""

        data = parse_hotel_do_text(text)
        dom = build_hotel_do_semantic_dom(text)
        price_block = dom.get_block("price_block")
        lodging_block = dom.get_block("lodging_block")

        self.assertEqual(data["hotel"], "Hotel Nacional Inn Guarujá")
        self.assertNotEqual(data["hotel"], "Belo Horizonte - São Paulo")
        self.assertNotEqual(data["hotel"], "Belo Horizonte - Sao Paulo Ida")
        self.assertEqual(lodging_block.fields["hotel"], "Hotel Nacional Inn Guarujá")
        self.assertAlmostEqual(price_block.fields["totalPrice"], 6304.0)
        self.assertEqual(float(data["totalPrice"]), 6304.0)
        self.assertEqual(data["valor_total"], "R$ 6.304,00")
        self.assertEqual(data["originCommercial"], "Belo Horizonte")
        self.assertEqual(data["destinationCommercial"], "São Paulo")
        self.assertEqual(data["outboundFlight"]["origin"], "CNF")
        self.assertEqual(data["outboundFlight"]["originTime"], "08:50")
        self.assertEqual(data["outboundFlight"]["destination"], "CGH")
        self.assertEqual(data["outboundFlight"]["destinationTime"], "10:20")
        self.assertEqual(data["outboundFlight"]["stops"], "DIRETO")
        self.assertEqual(data["returnFlight"]["origin"], "GRU")
        self.assertEqual(data["returnFlight"]["originTime"], "17:15")
        self.assertEqual(data["returnFlight"]["destination"], "CNF")
        self.assertEqual(data["returnFlight"]["destinationTime"], "18:30")
        self.assertEqual(data["returnFlight"]["stops"], "DIRETO")
        self.assertEqual(data["periodo"], "28/12/2026 a 08/01/2027")
        self.assertEqual(data["passengersLabel"], "1 adulto")
        self.assertEqual(data["quarto"], "APARTAMENTO SUPERIOR")
        self.assertEqual(data["alimentacao"], "Café da manhã")

        summary = data["_debug"]["semantic_block_summary"]
        self.assertEqual(summary["hotelWinner"]["value"], "Hotel Nacional Inn Guarujá")
        self.assertIn("rota comercial", summary["hotelCandidateRejected"]["rejectionReason"])

    def test_extracts_vertical_outbound_and_return_flights(self):
        data = parse_hotel_do_text(HOTEL_DO_MIXED_SINGLE_IMAGE_TEXT)

        self.assertEqual(
            data["outboundFlight"],
            {
                "airline": "GOL",
                "date": "28/05/2026",
                "origin": "CNF",
                "originTime": "07:15",
                "destination": "CGH",
                "destinationTime": "08:35",
                "stops": "DIRETO",
            },
        )
        self.assertEqual(
            data["returnFlight"],
            {
                "airline": "GOL",
                "date": "29/05/2026",
                "origin": "CGH",
                "originTime": "14:40",
                "destination": "CNF",
                "destinationTime": "16:05",
                "stops": "DIRETO",
            },
        )

    def test_extracts_multiline_hotel_and_lodging_details(self):
        data = parse_hotel_do_text(HOTEL_DO_MIXED_SINGLE_IMAGE_TEXT)

        self.assertEqual(data["hotel"], "Canopy by Hilton São Paulo Jardins")
        self.assertEqual(data["checkInDate"], "28/05/2026")
        self.assertEqual(data["checkInTime"], "15:00")
        self.assertEqual(data["checkOutDate"], "29/05/2026")
        self.assertEqual(data["checkOutTime"], "12:00")
        self.assertEqual(data["nights"], 1)
        self.assertEqual(data["passengersLabel"], "1 adulto")
        self.assertEqual(data["quarto"], "Quarto Standard")
        self.assertEqual(data["alimentacao"], "Café da manhã")

    def test_extracts_grouped_vertical_embedded_flights_without_duration_as_time(self):
        data = parse_hotel_do_text(HOTEL_DO_MIXED_GROUPED_VERTICAL_TEXT)

        self.assertEqual(
            data["outboundFlight"],
            {
                "airline": "GOL",
                "date": "28/05/2026",
                "origin": "CNF",
                "originTime": "07:15",
                "destination": "CGH",
                "destinationTime": "08:35",
                "stops": "DIRETO",
            },
        )
        self.assertEqual(
            data["returnFlight"],
            {
                "airline": "GOL",
                "date": "29/05/2026",
                "origin": "CGH",
                "originTime": "14:40",
                "destination": "CNF",
                "destinationTime": "16:05",
                "stops": "DIRETO",
            },
        )
        self.assertNotEqual(data["horario_saida_ida"], "1h 20m")
        self.assertNotEqual(data["horario_saida_volta"], "1h 25m")

    def test_grouped_vertical_embedded_flights_populate_form_aliases(self):
        data = parse_hotel_do_text(HOTEL_DO_MIXED_GROUPED_VERTICAL_TEXT)

        self.assertEqual(data["airline_ida"], "GOL")
        self.assertEqual(data["data_ida"], "28/05/2026")
        self.assertEqual(data["origem_ida"], "CNF")
        self.assertEqual(data["horario_saida_ida"], "07:15")
        self.assertEqual(data["destino_ida"], "CGH")
        self.assertEqual(data["horario_chegada_ida"], "08:35")
        self.assertEqual(data["tipo_voo_ida"], "DIRETO")
        self.assertEqual(data["airline_volta"], "GOL")
        self.assertEqual(data["data_volta"], "29/05/2026")
        self.assertEqual(data["origem_volta"], "CGH")
        self.assertEqual(data["horario_saida_volta"], "14:40")
        self.assertEqual(data["destino_volta"], "CNF")
        self.assertEqual(data["horario_chegada_volta"], "16:05")
        self.assertEqual(data["tipo_voo_volta"], "DIRETO")

    def test_mixed_without_detail_marker_starts_flight_block_at_route(self):
        blocks = split_mixed_single_image_blocks(HOTEL_DO_RECIFE_MIXED_NO_DETAIL_TEXT)

        self.assertTrue(blocks["flight_block"].startswith("Belo Horizonte - Recife"))
        self.assertIn("Ida e volta, 2 adultos", blocks["flight_block"])
        self.assertIn("Pousada Porto de Galinhas", blocks["lodging_block"])

    def test_recife_mixed_without_detail_marker_extracts_all_semantic_blocks(self):
        data = parse_hotel_do_multisource(
            [
                {
                    "filename": "recife-mixed.png",
                    "raw_text": HOTEL_DO_RECIFE_MIXED_NO_DETAIL_TEXT,
                    "source_type": "hotel_do_mixed_single_image",
                }
            ]
        )

        self.assertEqual(data["destino"], "Recife")
        self.assertEqual(data["destination"], "Recife")
        self.assertEqual(data["originCommercial"], "Belo Horizonte")
        self.assertEqual(data["destinationCommercial"], "Recife")
        self.assertEqual(data["periodo"], "02/08/2026 a 06/08/2026")
        self.assertEqual(data["period"], "02/08/2026 a 06/08/2026")
        self.assertEqual(data["valor_total"], "R$ 3.791,00")
        self.assertAlmostEqual(float(data["totalPrice"]), 3791.00)

        self.assertEqual(data["adultsCount"], 2)
        self.assertEqual(data["childrenCount"], 0)
        self.assertEqual(data["infantsCount"], 0)
        self.assertEqual(data["passengersTotal"], 2)
        self.assertEqual(data["passengersCount"], 2)
        self.assertEqual(data["passengersLabel"], "2 adultos")
        self.assertEqual(str(data["carryOnBags"]), "2")
        self.assertEqual(str(data["personalItems"]), "2")

        self.assertEqual(data["mainAirline"], "LATAM")
        self.assertEqual(
            data["outboundFlight"],
            {
                "airline": "LATAM",
                "date": "02/08/2026",
                "origin": "CNF",
                "originTime": "07:10",
                "destination": "REC",
                "destinationTime": "12:40",
                "stops": "1 ESCALA",
            },
        )
        self.assertEqual(
            data["returnFlight"],
            {
                "airline": "LATAM",
                "date": "06/08/2026",
                "origin": "REC",
                "originTime": "13:35",
                "destination": "CNF",
                "destinationTime": "19:20",
                "stops": "1 ESCALA",
            },
        )
        self.assertEqual(data["airline_ida"], "LATAM")
        self.assertEqual(data["data_ida"], "02/08/2026")
        self.assertEqual(data["origem_ida"], "CNF")
        self.assertEqual(data["horario_saida_ida"], "07:10")
        self.assertEqual(data["destino_ida"], "REC")
        self.assertEqual(data["horario_chegada_ida"], "12:40")
        self.assertEqual(data["tipo_voo_ida"], "1 ESCALA")
        self.assertEqual(data["airline_volta"], "LATAM")
        self.assertEqual(data["data_volta"], "06/08/2026")
        self.assertEqual(data["origem_volta"], "REC")
        self.assertEqual(data["horario_saida_volta"], "13:35")
        self.assertEqual(data["destino_volta"], "CNF")
        self.assertEqual(data["horario_chegada_volta"], "19:20")
        self.assertEqual(data["tipo_voo_volta"], "1 ESCALA")

        self.assertEqual(data["hotel"], "Pousada Porto de Galinhas")
        self.assertEqual(data["checkInDate"], "02/08/2026")
        self.assertEqual(data["checkOutDate"], "06/08/2026")
        self.assertEqual(data["checkInTime"], "14:00")
        self.assertEqual(data["checkOutTime"], "11:00")
        self.assertEqual(data["nights"], 4)

        self.assertTrue(data["transferDetected"])
        self.assertFalse(data["transferIncluded"])
        self.assertFalse(data["translado_incluso"])
        self.assertEqual(data["transferIncludedSource"], "default")
        self.assertEqual(
            data["transferDescription"],
            "Traslado Compartilhado em Porto de Galinhas: Minivan Premium",
        )
        self.assertEqual(
            data["transferDescriptionCandidate"],
            "Traslado Compartilhado em Porto de Galinhas: Minivan Premium",
        )
        self.assertEqual(data["transferOutboundDate"], "02/08/2026")
        self.assertEqual(data["transferOutboundTime"], "13:15")
        self.assertEqual(data["transferReturnDate"], "06/08/2026")
        self.assertEqual(data["transferReturnTime"], "10:00")

        summary = data["_debug"]["semantic_block_summary"]
        self.assertTrue(summary["priceBlockFound"])
        self.assertTrue(summary["flightCombinedBlockFound"])
        self.assertTrue(summary["outboundBlockFound"])
        self.assertTrue(summary["returnBlockFound"])
        self.assertTrue(summary["lodgingBlockFound"])
        self.assertTrue(summary["transferBlockFound"])
        self.assertTrue(summary["totalCandidates"])
        self.assertTrue(summary["chosenTotalCandidate"])
        self.assertTrue(summary["passengerSummaryCandidates"])
        self.assertTrue(summary["hotelCandidate"])
        self.assertTrue(summary["checkInCandidate"])
        self.assertTrue(summary["checkOutCandidate"])
        self.assertTrue(summary["transferCandidates"])

    def test_hotel_do_semantic_dom_builds_pilot_blocks(self):
        dom = build_hotel_do_semantic_dom(HOTEL_DO_RECIFE_MIXED_NOISY_RAW_TEXT)
        debug = dom.to_dict()

        self.assertTrue(debug["enabled"])
        self.assertEqual(debug["sourceType"], "hotel_do")
        self.assertIn("price_block", debug["blocksBuilt"])
        self.assertIn("flight_block", debug["blocksBuilt"])
        self.assertIn("lodging_block", debug["blocksBuilt"])
        self.assertIn("transfer_block", debug["blocksBuilt"])

        price_block = dom.get_block("price_block")
        self.assertAlmostEqual(price_block.fields["totalPrice"], 3791.00)

        flight_block = dom.get_block("flight_block")
        route = flight_block.get_child("route")
        outbound = flight_block.get_child("outboundFlight")
        inbound = flight_block.get_child("returnFlight")
        self.assertEqual(route.fields["originCommercial"], "Belo Horizonte")
        self.assertEqual(route.fields["destinationCommercial"], "Recife")
        self.assertEqual(outbound.fields["date"], "02/08/2026")
        self.assertEqual(outbound.fields["airline"], "LATAM")
        self.assertEqual(outbound.fields["origin"], "CNF")
        self.assertEqual(outbound.fields["departureTime"], "07:10")
        self.assertEqual(outbound.fields["destination"], "REC")
        self.assertEqual(outbound.fields["arrivalTime"], "12:40")
        self.assertEqual(outbound.fields["stops"], "1 ESCALA")
        self.assertEqual(inbound.fields["date"], "06/08/2026")
        self.assertEqual(inbound.fields["origin"], "REC")
        self.assertEqual(inbound.fields["departureTime"], "13:35")
        self.assertEqual(inbound.fields["destination"], "CNF")
        self.assertEqual(inbound.fields["arrivalTime"], "19:20")
        self.assertEqual(inbound.fields["stops"], "1 ESCALA")

        lodging_block = dom.get_block("lodging_block")
        self.assertEqual(lodging_block.fields["hotel"], "Pousada Porto de Galinhas")
        self.assertEqual(lodging_block.fields["checkIn"], "02/08/2026")
        self.assertEqual(lodging_block.fields["checkOut"], "06/08/2026")
        self.assertEqual(lodging_block.fields["room"], "Quarto Standard")
        self.assertEqual(lodging_block.fields["mealPlan"], "Buffet de café da manhã")

        transfer_block = dom.get_block("transfer_block")
        self.assertEqual(transfer_block.fields["returnDate"], "06/08/2026")
        self.assertEqual(transfer_block.fields["returnTime"], "10:00")
        self.assertEqual(
            transfer_block.fields["description"],
            "Traslado Compartilhado em Porto de Galinhas: Minivan Premium",
        )

    def test_recife_noisy_raw_text_wins_over_degraded_regions(self):
        data = parse_hotel_do_multisource(
            [
                {
                    "filename": "recife-noisy.png",
                    "raw_text": HOTEL_DO_RECIFE_MIXED_NOISY_RAW_TEXT,
                    "source_type": "hotel_do_mixed",
                    "regions": {
                        "flight_region": "DA\nent teseala REC Duracao\nCNt\nshasm",
                        "transfer_region": (
                            "Do Aeroporto Guararapes Intl ao\n"
                            "Pousada Porto de Galinhas\n"
                            "IDA VOLTA\n"
                            "Dom. 02 ago. 2026 Qui. 06 ago. 2026\n"
                            "13:15 10:00\n"
                            "Traslado Compartilhado em Porto de Galinhas: Minivan\n"
                            "Premium\n"
                            "Ver detalhes"
                        ),
                    },
                }
            ]
        )

        self.assertEqual(data["destino"], "Recife")
        self.assertEqual(data["destination"], "Recife")
        self.assertEqual(data["originCommercial"], "Belo Horizonte")
        self.assertEqual(data["destinationCommercial"], "Recife")
        self.assertEqual(data["airline"], "LATAM")
        self.assertEqual(data["mainAirline"], "LATAM")

        self.assertEqual(data["data_ida"], "02/08/2026")
        self.assertEqual(data["origem_ida"], "CNF")
        self.assertEqual(data["horario_saida_ida"], "07:10")
        self.assertEqual(data["destino_ida"], "REC")
        self.assertEqual(data["horario_chegada_ida"], "12:40")
        self.assertEqual(data["tipo_voo_ida"], "1 ESCALA")
        self.assertEqual(data["airline_ida"], "LATAM")

        self.assertEqual(data["data_volta"], "06/08/2026")
        self.assertEqual(data["origem_volta"], "REC")
        self.assertEqual(data["horario_saida_volta"], "13:35")
        self.assertEqual(data["destino_volta"], "CNF")
        self.assertEqual(data["horario_chegada_volta"], "19:20")
        self.assertEqual(data["tipo_voo_volta"], "1 ESCALA")
        self.assertEqual(data["airline_volta"], "LATAM")

        self.assertEqual(data["transferOutboundDate"], "02/08/2026")
        self.assertEqual(data["transferOutboundTime"], "13:15")
        self.assertEqual(data["transferReturnDate"], "06/08/2026")
        self.assertEqual(data["transferReturnTime"], "10:00")
        self.assertEqual(
            data["transferDescription"],
            "Traslado Compartilhado em Porto de Galinhas: Minivan Premium",
        )

        self.assertAlmostEqual(float(data["totalPrice"]), 3791.00)
        self.assertEqual(data["periodo"], "02/08/2026 a 06/08/2026")
        self.assertEqual(data["adultsCount"], 2)
        self.assertEqual(data["hotel"], "Pousada Porto de Galinhas")
        self.assertEqual(data["room"], "Quarto Standard")
        self.assertEqual(data["mealPlan"], "Buffet de café da manhã")

        flight_debug = data["_debug"]["flightParsing"]
        self.assertTrue(flight_debug["rawMainTextUsed"])
        self.assertEqual(flight_debug["routeCommercialFound"], "Belo Horizonte - Recife")
        self.assertEqual(flight_debug["outboundIatas"], ["CNF", "REC"])
        self.assertEqual(flight_debug["returnIatas"], ["REC", "CNF"])
        self.assertEqual(flight_debug["outboundTimes"], ["07:10", "12:40"])
        self.assertEqual(flight_debug["returnTimes"], ["13:35", "19:20"])
        self.assertEqual(flight_debug["chosenAirline"], "LATAM")
        self.assertEqual(flight_debug["chosenOutboundStops"], "1 ESCALA")
        self.assertEqual(flight_debug["chosenReturnStops"], "1 ESCALA")

        transfer_debug = data["_debug"]["transferParsing"]
        self.assertTrue(transfer_debug["scheduleBlockFound"])
        self.assertEqual(transfer_debug["transferDates"], ["02/08/2026", "06/08/2026"])
        self.assertEqual(transfer_debug["transferTimes"], ["13:15", "10:00"])
        self.assertEqual(
            transfer_debug["descriptionLines"],
            [
                "Traslado Compartilhado em Porto de Galinhas: Minivan",
                "Premium",
            ],
        )
        self.assertEqual(
            transfer_debug["chosenDescription"],
            "Traslado Compartilhado em Porto de Galinhas: Minivan Premium",
        )
        semantic_debug = data["_debug"]["semanticDom"]
        self.assertTrue(semantic_debug["enabled"])
        self.assertEqual(semantic_debug["sourceType"], "hotel_do")
        self.assertIn("flight_block", semantic_debug["blocksBuilt"])
        self.assertIn("lodging_block", semantic_debug["blocksBuilt"])
        self.assertIn("transfer_block", semantic_debug["blocksBuilt"])
        self.assertEqual(semantic_debug["fallbackUsed"], [])
        self.assertIn("data_ida", semantic_debug["fieldsFromSemanticDom"])
        self.assertIn("origem_ida", semantic_debug["fieldsFromSemanticDom"])
        self.assertIn("destino_ida", semantic_debug["fieldsFromSemanticDom"])
        self.assertIn("hotel", semantic_debug["fieldsFromSemanticDom"])
        self.assertIn("transferReturnDate", semantic_debug["fieldsFromSemanticDom"])

    def test_consolidates_single_image_payload(self):
        data = parse_hotel_do_text(HOTEL_DO_MIXED_SINGLE_IMAGE_TEXT)

        self.assertEqual(data["destino"], "São Paulo")
        self.assertEqual(data["destination"], "São Paulo")
        self.assertEqual(data["originCommercial"], "Belo Horizonte")
        self.assertEqual(data["destinationCommercial"], "São Paulo")
        self.assertEqual(data["periodo"], "28/05/2026 a 29/05/2026")
        self.assertEqual(data["period"], "28/05/2026 a 29/05/2026")
        self.assertEqual(data["adultsCount"], 1)
        self.assertEqual(data["childrenCount"], 0)
        self.assertEqual(data["passengersTotal"], 1)
        self.assertEqual(data["airline"], "GOL")
        self.assertEqual(data["airline_ida"], "GOL")
        self.assertEqual(data["data_ida"], "28/05/2026")
        self.assertEqual(data["origem_ida"], "CNF")
        self.assertEqual(data["horario_saida_ida"], "07:15")
        self.assertEqual(data["destino_ida"], "CGH")
        self.assertEqual(data["horario_chegada_ida"], "08:35")
        self.assertEqual(data["tipo_voo_ida"], "DIRETO")
        self.assertEqual(data["airline_volta"], "GOL")
        self.assertEqual(data["data_volta"], "29/05/2026")
        self.assertEqual(data["origem_volta"], "CGH")
        self.assertEqual(data["horario_saida_volta"], "14:40")
        self.assertEqual(data["destino_volta"], "CNF")
        self.assertEqual(data["horario_chegada_volta"], "16:05")
        self.assertEqual(data["tipo_voo_volta"], "DIRETO")
        self.assertTrue(data["hotel"])
        self.assertTrue(data["outboundFlight"]["origin"])
        self.assertTrue(data["returnFlight"]["origin"])

    def test_mixed_region_payload_sanitizes_headers_and_maps_flat_flights(self):
        regional_text = HOTEL_DO_MIXED_SINGLE_IMAGE_TEXT.replace(
            "Canopy by Hilton",
            "SOURCE: hotel_do_mixed_single_image REGION: value_region Canopy by Hilton",
        )
        data = parse_hotel_do_multisource(
            [
                {
                    "filename": "mixed-region.png",
                    "raw_text": "",
                    "source_type": "hotel_do_lodging",
                    "regions": {"lodging_region": regional_text},
                }
            ]
        )
        plain_data = parse_hotel_do_text(HOTEL_DO_MIXED_SINGLE_IMAGE_TEXT)

        self.assertEqual(data["_debug"]["source_type"], "hotel_do_mixed_single_image")
        self.assertEqual(data["hotel"], plain_data["hotel"])
        self.assertNotIn("REGION", data["hotel"])
        self.assertNotIn("value_region", data["hotel"])
        self.assertEqual(data["origem_ida"], "CNF")
        self.assertEqual(data["horario_saida_ida"], "07:15")
        self.assertEqual(data["destino_ida"], "CGH")
        self.assertEqual(data["horario_chegada_ida"], "08:35")
        self.assertEqual(data["origem_volta"], "CGH")
        self.assertEqual(data["horario_saida_volta"], "14:40")
        self.assertEqual(data["destino_volta"], "CNF")
        self.assertEqual(data["horario_chegada_volta"], "16:05")

    def test_corrects_inverted_column_dates_without_swapping_hotel_times(self):
        inverted_text = HOTEL_DO_MIXED_SINGLE_IMAGE_TEXT.replace(
            """Check in
Qui. 28 mai. 2026
15:00

Check out
Sex. 29 mai. 2026
12:00""",
            """Check in
Check out

Sex. 29 mai. 2026
Qui. 28 mai. 2026

15:00
12:00""",
        )
        data = parse_hotel_do_text(inverted_text)

        self.assertEqual(data["checkInDate"], "28/05/2026")
        self.assertEqual(data["checkOutDate"], "29/05/2026")
        self.assertEqual(data["checkInTime"], "15:00")
        self.assertEqual(data["checkOutTime"], "12:00")
        self.assertEqual(data["period"], "28/05/2026 a 29/05/2026")

    def test_reports_mixed_internal_blocks_in_debug(self):
        data = parse_hotel_do_text(HOTEL_DO_MIXED_SINGLE_IMAGE_TEXT)
        debug = data["_debug"]

        self.assertEqual(debug["source_type"], "hotel_do_mixed_single_image")
        self.assertEqual(
            debug["blocks_detected"],
            ["price_block", "combined_flight_block", "lodging_block", "policy_block"],
        )
        self.assertEqual(
            set(debug["semantic_blocks"]),
            {
                "price_block",
                "outbound_ticket_block",
                "return_ticket_block",
                "combined_flight_block",
                "lodging_block",
                "transfer_block",
                "policy_block",
            },
        )
        self.assertEqual(
            debug["source_files"][0]["flight_parser_strategy"],
            "hotel_do_mixed_single_image_parser",
        )
        self.assertIn("TOTAL explícito", debug["field_trace"]["totalPrice"]["attempted_strategy"])
        self.assertIn("check-in/check-out", debug["field_trace"]["period"]["attempted_strategy"])
        self.assertEqual(debug["field_trace"]["origem_ida"]["status"], "found")
        self.assertEqual(debug["field_trace"]["horario_chegada_volta"]["status"], "found")
        self.assertIn("manna", debug["field_trace"]["mealPlan"]["attempted_strategy"])

    def test_reports_embedded_field_evidence_for_grouped_vertical_ocr(self):
        data = parse_hotel_do_text(HOTEL_DO_MIXED_GROUPED_VERTICAL_TEXT)
        trace = data["_debug"]["field_trace"]

        self.assertEqual(trace["data_ida"]["matched_text"], "Qui. 28 mai. 2026")
        self.assertEqual(trace["origem_ida"]["matched_text"], "CNF")
        self.assertEqual(trace["horario_saida_ida"]["matched_text"], "07:15")
        self.assertEqual(trace["destino_ida"]["matched_text"], "CGH")
        self.assertEqual(trace["horario_chegada_ida"]["matched_text"], "08:35")
        self.assertEqual(trace["tipo_voo_ida"]["matched_text"], "Direto")
        self.assertIn(
            "Bloco embedded HOTEL DO",
            trace["horario_chegada_volta"]["attempted_strategy"],
        )

    def test_combined_ida_volta_block_maps_missing_outbound_destination_from_route(self):
        text = """Pacote para 1 pessoa
TOTAL
R$ 6.149
Tarifa Pública
Detalhe da compra

Belo Horizonte - Porto Alegre
Ida e volta, 1 adulto

IDA
Seg. 27 jul. 2026
LATAM Airlines Group
CNF
07:55
Direto
10:10
Duração 2h15m

VOLTA
Sex. 31 jul. 2026
LATAM Airlines Group
POA
17:35
Direto
CNE
19:45
Duração 2h10m

Hotel Monte Felice Bosque
Você pode cancelar grátis até 20/07/2026 às 14h00
Check in
Seg. 27 jul. 2026
Check out
Sex. 31 jul. 2026
4 noites, 1 adulto
Quarto Standard
Café da manhã"""

        data = parse_hotel_do_text(text)

        self.assertEqual(data["adultsCount"], 1)
        self.assertEqual(data["passengersLabel"], "1 adulto")
        self.assertEqual(data["outboundFlight"]["origin"], "CNF")
        self.assertEqual(data["outboundFlight"]["originTime"], "07:55")
        self.assertEqual(data["outboundFlight"]["destination"], "POA")
        self.assertEqual(data["outboundFlight"]["destinationTime"], "10:10")
        self.assertEqual(data["outboundFlight"]["stops"], "DIRETO")
        self.assertEqual(data["returnFlight"]["origin"], "POA")
        self.assertEqual(data["returnFlight"]["originTime"], "17:35")
        self.assertEqual(data["returnFlight"]["destination"], "CNF")
        self.assertEqual(data["returnFlight"]["destinationTime"], "19:45")
        self.assertEqual(data["returnFlight"]["stops"], "DIRETO")


class HotelDoTicketedSingleImageRegressionTest(unittest.TestCase):
    def setUp(self):
        self.data = parse_hotel_do_text(HOTEL_DO_TICKETED_SINGLE_IMAGE_TEXT)

    def test_classifies_ticketed_single_image_layout(self):
        self.assertEqual(
            detect_hotel_do_source_type(HOTEL_DO_TICKETED_SINGLE_IMAGE_TEXT),
            "hotel_do_ticketed_single_image",
        )
        self.assertEqual(self.data["_debug"]["source_type"], "hotel_do_ticketed_single_image")
        self.assertEqual(
            self.data["_debug"]["source_files"][0]["flight_parser_strategy"],
            "ticket_blocks",
        )
        blocks = split_ticketed_single_image_blocks(HOTEL_DO_TICKETED_SINGLE_IMAGE_TEXT)
        expected_blocks = [
            "price_block",
            "outbound_ticket_block",
            "return_ticket_block",
            "lodging_block",
            "transfer_block",
        ]
        self.assertTrue(all(blocks[name].strip() for name in expected_blocks))
        self.assertEqual(self.data["_debug"]["blocks_detected"], expected_blocks)
        self.assertEqual(
            list(self.data["_debug"]["semantic_blocks"]),
            [
                "price_block",
                "outbound_ticket_block",
                "return_ticket_block",
                "combined_flight_block",
                "lodging_block",
                "transfer_block",
                "policy_block",
            ],
        )

    def test_ticketed_udi_nvt_roundtrip_preserves_children_and_compact_airlines(self):
        text = """Bilhete 1 (Ida)
Uberlândia - Navegantes
Somente Ida, 2 adultos, 2 crianças
IDA
Ter. 22 dez. 2026
LATAM Airlines Group
UDI
10:05
1 escala
NVT
13:45
Duração 3h40

Bilhete 2 (Volta)
Navegantes - Uberlândia
Somente Ida, 2 adultos, 2 crianças
VOLTA
Ter. 29 dez. 2026
Gol
NVT
19:00
1 escala
UDI
23:35
Duração 4h35

Hotel Rosenbrock
Você pode cancelar grátis até 20/12/2026 às 14h00
Checkin Check out
Ter. 22 dez. 2026
Ter. 29 dez. 2026
14:00
12:00
7 noites, 2 adultos, 2 crianças
QUARTO TRIPLO STANDARD
Buffet de café da manhã"""

        data = parse_hotel_do_text(text)

        self.assertEqual(data["outboundFlight"]["airline"], "LATAM")
        self.assertEqual(data["outboundFlight"]["date"], "22/12/2026")
        self.assertEqual(data["outboundFlight"]["origin"], "UDI")
        self.assertEqual(data["outboundFlight"]["originTime"], "10:05")
        self.assertEqual(data["outboundFlight"]["destination"], "NVT")
        self.assertEqual(data["outboundFlight"]["destinationTime"], "13:45")
        self.assertEqual(data["outboundFlight"]["stops"], "1 ESCALA")
        self.assertEqual(data["returnFlight"]["airline"], "GOL")
        self.assertEqual(data["returnFlight"]["date"], "29/12/2026")
        self.assertEqual(data["returnFlight"]["origin"], "NVT")
        self.assertEqual(data["returnFlight"]["originTime"], "19:00")
        self.assertEqual(data["returnFlight"]["destination"], "UDI")
        self.assertEqual(data["returnFlight"]["destinationTime"], "23:35")
        self.assertEqual(data["returnFlight"]["stops"], "1 ESCALA")
        self.assertEqual(data["adultsCount"], 2)
        self.assertEqual(data["childrenCount"], 2)
        self.assertEqual(data["infantsCount"], 0)
        self.assertEqual(data["passengersLabel"], "2 adultos e 2 crianças")

    def test_ticketed_layout_without_transfer_keeps_semantic_boundaries(self):
        text = HOTEL_DO_TICKETED_SINGLE_IMAGE_TEXT.split("Do Aeroporto", 1)[0]
        data = parse_hotel_do_text(text)
        blocks = segment_hotel_do_blocks(text, "hotel_do_ticketed_single_image")

        self.assertTrue(blocks["outbound_ticket_block"])
        self.assertTrue(blocks["return_ticket_block"])
        self.assertTrue(blocks["lodging_block"])
        self.assertFalse(blocks["transfer_block"])
        self.assertEqual(data["outboundFlight"]["originTime"], "09:30")
        self.assertEqual(data["returnFlight"]["originTime"], "16:40")
        self.assertFalse(data["transferIncluded"])

    def test_ticketed_transfer_block_stops_before_footer_noise(self):
        text = (
            HOTEL_DO_TICKETED_SINGLE_IMAGE_TEXT.replace("16:45", "1645")
            .replace("10:45", "1045")
            + "\nOcultar detalhes\nSEGUNDA-FEIRA\nDuração 4:45"
        )
        data = parse_hotel_do_text(text)
        blocks = segment_hotel_do_blocks(text, "hotel_do_ticketed_single_image")

        self.assertNotIn("Ocultar detalhes", blocks["transfer_block"])
        self.assertNotIn("Duração 4:45", blocks["transfer_block"])
        self.assertEqual(data["transferOutboundTime"], "16:45")
        self.assertEqual(data["transferReturnTime"], "10:45")

    def test_extracts_bilhete_1_outbound_flight(self):
        self.assertEqual(
            self.data["outboundFlight"],
            {
                "airline": "GOL",
                "date": "11/01/2027",
                "origin": "CNF",
                "originTime": "09:30",
                "destination": "POA",
                "destinationTime": "15:45",
                "stops": "1 ESCALA",
            },
        )

    def test_extracts_bilhete_2_return_flight(self):
        self.assertEqual(
            self.data["returnFlight"],
            {
                "airline": "LATAM",
                "date": "16/01/2027",
                "origin": "POA",
                "originTime": "16:40",
                "destination": "CNF",
                "destinationTime": "20:55",
                "stops": "1 ESCALA",
            },
        )

    def test_extracts_noisy_total_near_total_label(self):
        self.assertEqual(self.data["valor_total"], "R$ 4.246,00")
        self.assertEqual(float(self.data["totalPrice"]), 4246.00)
        _label, value = parse_hotel_do_total_price(
            "n54.246\nTOTAL\nTarifa Pública"
        )
        self.assertEqual(float(value), 4246.00)
        for raw_text, expected in [
            ("ns4.409\nTOTAL\nTarifa Líquida", 4409.00),
            ("TOTAL 254.246\nTarifa Publica", 4246.00),
            ("TOTAL 2s 4.246\nTarifa Publica", 4246.00),
            ("TOTAL 255.317\nTarifa Publica", 5317.00),
        ]:
            with self.subTest(raw_text=raw_text):
                _label, generic_value, debug = parse_hotel_do_total_price_with_debug(raw_text)
                self.assertEqual(float(generic_value), expected)
                self.assertTrue(debug["winner"]["normalizationApplied"])
        price_decision = self.data["_debug"]["candidate_decisions"]["totalPrice"]
        self.assertEqual(price_decision["winner"]["raw"], "n54.246")
        self.assertEqual(price_decision["winner"]["normalized"], "4246.00")
        self.assertTrue(price_decision["winner"]["normalizationApplied"])
        glued_image = HOTEL_DO_TICKETED_SINGLE_IMAGE_TEXT.replace("n54.246", "").replace(
            "TOTAL",
            "TOTAL 254.246",
            1,
        )
        self.assertEqual(parse_hotel_do_text(glued_image)["totalPrice"], "4246.00")

    def test_price_outlier_is_discarded_for_plausible_total_candidate(self):
        label, value, debug = parse_hotel_do_total_price_with_debug(
            "R$ 250.000\nR$ 4.246\nTOTAL\nTarifa Pública"
        )

        self.assertEqual(label, "R$ 4.246,00")
        self.assertEqual(value, "4246.00")
        self.assertEqual(debug["winner"]["value"], "4246.00")
        self.assertTrue(
            any(candidate["value"] == "250000.00" for candidate in debug["discarded"])
        )

    def test_extracts_multiline_hotel_without_cancellation_anchor(self):
        self.assertEqual(self.data["hotel"], "Pousada Monte Felice Recanto da Lua")
        self.assertEqual(
            self.data["_debug"]["source_files"][0]["lodging_debug"]["hotel_strategy"],
            "multiline_lodging_before_checkin",
        )

    def test_normalizes_room_and_meal_ocr_only_in_lodging(self):
        self.assertEqual(self.data["quarto"], "Quarto Triplo de Luxo")
        self.assertEqual(self.data["room"], "Quarto Triplo de Luxo")
        self.assertEqual(self.data["alimentacao"], "Buffet de café da manhã")
        self.assertEqual(self.data["mealPlan"], "Buffet de café da manhã")
        noisy_lodging = HOTEL_DO_TICKETED_SINGLE_IMAGE_TEXT.replace(
            "Quarto Triplo de Luxo",
            "Quarto Triplo de Luso",
        ).replace(
            "Buffet de café da manhã",
            "4 Duffet de café da manna",
        )
        noisy_data = parse_hotel_do_text(noisy_lodging)
        self.assertEqual(noisy_data["room"], "Quarto Triplo de Luxo")
        self.assertEqual(noisy_data["mealPlan"], "Buffet de café da manhã")

    def test_ticket_airlines_remain_independent(self):
        self.assertNotEqual(
            self.data["outboundFlight"]["airline"],
            self.data["returnFlight"]["airline"],
        )
        self.assertEqual(self.data["outboundFlight"]["airline"], "GOL")
        self.assertEqual(self.data["returnFlight"]["airline"], "LATAM")

    def test_ticket_passengers_are_fallback_when_lodging_summary_is_missing(self):
        no_lodging_passengers = HOTEL_DO_TICKETED_SINGLE_IMAGE_TEXT.replace(
            "5 noites. 2 adultos, 1 criança",
            "5 noites",
        )
        data = parse_hotel_do_text(no_lodging_passengers)

        self.assertEqual(data["adultsCount"], 2)
        self.assertEqual(data["childrenCount"], 1)
        self.assertEqual(data["passengersTotal"], 3)
        self.assertEqual(data["carryOnBags"], "3")
        self.assertEqual(
            data["_debug"]["field_sources"]["adultsCount"]["source_block"],
            "outbound_ticket_block",
        )

    def test_lodging_passenger_ocr_normalization_wins_over_ticket_fallback(self):
        noisy_passengers = HOTEL_DO_TICKETED_SINGLE_IMAGE_TEXT.replace(
            "5 noites. 2 adultos, 1 criança",
            "5 noites. 2 adultos, I crianca",
        )
        data = parse_hotel_do_text(noisy_passengers)
        decision = data["_debug"]["candidate_decisions"]["childrenCount"]

        self.assertEqual(data["adultsCount"], 2)
        self.assertEqual(data["childrenCount"], 1)
        self.assertEqual(data["passengersLabel"], "2 adultos e 1 criança")
        self.assertEqual(data["carryOnBags"], "3")
        self.assertEqual(data["personalItems"], "3")
        self.assertEqual(decision["winner"]["sourceBlock"], "lodging_block")
        self.assertTrue(decision["winner"]["normalizationApplied"])
        self.assertTrue(
            any(
                candidate["sourceBlock"] == "outbound_ticket_block"
                for candidate in decision["discarded"]
            )
        )

    def test_final_validation_restores_candidates_and_rebuilds_passengers(self):
        data = empty_hotel_do_data()
        data["tipo_voo_ida"] = "COM PARADA"
        sources = {}
        candidates = {
            "adultsCount": [
                {"value": 2, "sourceBlock": "lodging_block", "confidence": 0.98, "strategy": "summary"}
            ],
            "childrenCount": [
                {"value": 1, "sourceBlock": "lodging_block", "confidence": 0.98, "strategy": "summary"}
            ],
            "airline_ida": [
                {"value": "GOL", "sourceBlock": "outbound_ticket_block", "confidence": 0.99, "strategy": "ticket"}
            ],
            "airline_volta": [
                {"value": "LATAM", "sourceBlock": "return_ticket_block", "confidence": 0.99, "strategy": "ticket"}
            ],
            "tipo_voo_ida": [
                {"value": "1 ESCALA", "sourceBlock": "outbound_ticket_block", "confidence": 0.99, "strategy": "ticket"}
            ],
            "quarto": [
                {"value": "Quarto Triplo de Luxo", "sourceBlock": "lodging_block", "confidence": 0.96, "strategy": "room"}
            ],
            "alimentacao": [
                {"value": "Buffet de café da manhã", "sourceBlock": "lodging_block", "confidence": 0.96, "strategy": "meal"}
            ],
            "transferOutboundTime": [
                {"value": "16:45", "sourceBlock": "transfer_block", "confidence": 0.99, "strategy": "transfer"}
            ],
            "totalPrice": [
                {
                    "value": "4246.00",
                    "displayValue": "R$ 4.246,00",
                    "sourceBlock": "price_block",
                    "confidence": 0.99,
                    "score": 1.15,
                    "strategy": "corrected total",
                    "normalizationApplied": True,
                    "plausible": True,
                }
            ],
        }
        data["totalPrice"] = "25246.00"

        apply_hotel_do_logical_validations(data, sources, candidates)
        sync_aliases(data, sources)

        self.assertEqual(data["passengersLabel"], "2 adultos e 1 criança")
        self.assertEqual(data["passengersTotal"], 3)
        self.assertEqual(data["carryOnBags"], "3")
        self.assertEqual(data["personalItems"], "3")
        self.assertEqual(data["airline_ida"], "GOL")
        self.assertEqual(data["airline_volta"], "LATAM")
        self.assertEqual(data["tipo_voo_ida"], "1 ESCALA")
        self.assertEqual(data["room"], "Quarto Triplo de Luxo")
        self.assertEqual(data["mealPlan"], "Buffet de café da manhã")
        self.assertEqual(data["transferOutboundTime"], "16:45")
        self.assertEqual(data["totalPrice"], "4246.00")

    def test_city_to_iata_fallback_does_not_guess_ambiguous_city(self):
        ambiguous_text = HOTEL_DO_TICKETED_SINGLE_IMAGE_TEXT.replace(
            "Belo Horizonte - Porto Alegre",
            "Belo Horizonte - São Paulo",
        ).replace(
            "Porto Alegre - Belo Horizonte",
            "São Paulo - Belo Horizonte",
        )
        data = parse_hotel_do_text(ambiguous_text)

        self.assertEqual(data["outboundFlight"]["origin"], "CNF")
        self.assertEqual(data["outboundFlight"]["destination"], "")
        self.assertEqual(data["returnFlight"]["origin"], "")
        self.assertEqual(data["returnFlight"]["destination"], "CNF")

    def test_transfer_block_does_not_override_ticket_flight_times(self):
        self.assertTrue(self.data["transferDetected"])
        self.assertFalse(self.data["transferIncluded"])
        self.assertFalse(self.data["translado_incluso"])
        self.assertEqual(self.data["transferOutboundDate"], "11/01/2027")
        self.assertEqual(self.data["transferOutboundTime"], "16:45")
        self.assertEqual(self.data["transferReturnDate"], "16/01/2027")
        self.assertEqual(self.data["transferReturnTime"], "10:45")
        self.assertEqual(
            self.data["transferDescription"],
            "Traslado Compartilhado em Gramado: Minivan Standard",
        )
        self.assertEqual(self.data["outboundFlight"]["originTime"], "09:30")
        self.assertEqual(self.data["returnFlight"]["originTime"], "16:40")

    def test_populates_form_aliases_and_ticket_diagnostics(self):
        expected_aliases = {
            "destino": "Porto Alegre",
            "destination": "Porto Alegre",
            "airline_ida": "GOL",
            "data_ida": "11/01/2027",
            "origem_ida": "CNF",
            "horario_saida_ida": "09:30",
            "destino_ida": "POA",
            "horario_chegada_ida": "15:45",
            "tipo_voo_ida": "1 ESCALA",
            "airline_volta": "LATAM",
            "data_volta": "16/01/2027",
            "origem_volta": "POA",
            "horario_saida_volta": "16:40",
            "destino_volta": "CNF",
            "horario_chegada_volta": "20:55",
            "tipo_voo_volta": "1 ESCALA",
            "periodo": "11/01/2027 a 16/01/2027",
            "period": "11/01/2027 a 16/01/2027",
            "hotel": "Pousada Monte Felice Recanto da Lua",
            "quarto": "Quarto Triplo de Luxo",
            "alimentacao": "Buffet de café da manhã",
            "passengers": "2 adultos e 1 criança",
            "passengersLabel": "2 adultos e 1 criança",
            "carryOnBags": "3",
            "personalItems": "3",
        }
        for field, expected in expected_aliases.items():
            with self.subTest(field=field):
                self.assertEqual(self.data[field], expected)

        self.assertEqual(self.data["adultsCount"], 2)
        self.assertEqual(self.data["childrenCount"], 1)
        self.assertEqual(self.data["passengersTotal"], 3)
        self.assertEqual(self.data["quantidade_passageiros"], 3)
        self.assertTrue(self.data["transferDetected"])
        self.assertFalse(self.data["translado_incluso"])
        self.assertFalse(self.data["transferIncluded"])

        trace = self.data["_debug"]["field_trace"]
        self.assertEqual(trace["data_ida"]["attempted_strategy"], "Data extraída do Bilhete 1.")
        self.assertEqual(trace["totalPrice"]["source_block"], "price_block")
        self.assertEqual(trace["airline_ida"]["source_block"], "outbound_ticket_block")
        self.assertEqual(trace["airline_volta"]["source_block"], "return_ticket_block")
        self.assertEqual(trace["origem_ida"]["source_block"], "outbound_ticket_block")
        self.assertEqual(trace["origem_ida"]["matched_text"], "Belo Horizonte - Porto Alegre")
        self.assertIn("city_to_iata fallback", trace["origem_ida"]["attempted_strategy"])
        self.assertIn("city_to_iata fallback", trace["destino_ida"]["attempted_strategy"])
        self.assertEqual(trace["horario_chegada_ida"]["attempted_strategy"], "Segundo horário do Bilhete 1.")
        self.assertEqual(trace["data_volta"]["attempted_strategy"], "Data extraída do Bilhete 2.")
        self.assertIn("city_to_iata fallback", trace["destino_volta"]["attempted_strategy"])
        self.assertEqual(trace["tipo_voo_volta"]["attempted_strategy"], "Tipo extraído do Bilhete 2.")
        self.assertEqual(trace["hotel"]["source_block"], "lodging_block")
        self.assertEqual(trace["transferOutboundTime"]["source_block"], "transfer_block")


# ========================================================
# Real-world test data: HOTEL DO + Smiles/GOL multi-image
# ========================================================

REAL_LODGING_TEXT = """TOTAL R$ 1.806
Tarifa Pública
Taxas adicionais
Somente residentes e cidadãos locais
Deverão pagar o imposto IVA

Detalhe da compra

Believe Madero Hotel
Chile 80

Check in
Sex. 04 set. 2026
15:00

Check out
Seg. 07 set. 2026
11:00

3 noites, 2 adultos

Quarto Duplo Standard
2 individual(s)

Buffet de café da manhã"""


REAL_SMILES_GOL_FLIGHT_TEXT = """Passagem de ida
Sexta, 4 de Setembro

GOL Linhas Aéreas - Econômica
1 parada 06h10min

CNF 11h10 > AEP 17h20

Belo Horizonte
Buenos Aires

Passagem de volta
Segunda, 7 de Setembro

GOL Linhas Aéreas - Econômica
1 parada 05h40min

AEP 14h30 > CNF 20h10

Buenos Aires
Belo Horizonte"""


class HotelDoMultiImageTest(unittest.TestCase):
    """Tests for the real-world multi-image HOTEL DO flow."""

    def test_lodging_extraction(self):
        """TESTE 1: Extract hotel/lodging data from the lodging print."""
        data = parse_hotel_do_multisource(
            [
                {
                    "filename": "hotel_lodging.png",
                    "raw_text": REAL_LODGING_TEXT,
                }
            ]
        )

        self.assertEqual(data["hotel"], "Believe Madero Hotel")
        self.assertEqual(data["totalPrice"], "1806.00")
        self.assertIn("04/09/2026", data["periodo"])
        self.assertIn("07/09/2026", data["periodo"])
        self.assertEqual(data["nights"], 3)
        self.assertIn("2 adultos", data["passengers"])
        self.assertTrue(data["_debug"]["semantic_blocks"]["price_block"])
        self.assertTrue(data["_debug"]["semantic_blocks"]["lodging_block"])
        self.assertFalse(data["_debug"]["semantic_blocks"]["combined_flight_block"])
        self.assertEqual(
            data["_debug"]["field_sources"]["hotel"]["source_block"],
            "lodging_block",
        )
        self.assertIn("Quarto Duplo Standard", data.get("quarto", ""))
        self.assertIn("café da manhã", data.get("alimentacao", "").lower())

    def test_smiles_gol_flight_extraction(self):
        """TESTE 2: Extract flight data from the Smiles/GOL print."""
        data = parse_hotel_do_multisource(
            [
                {
                    "filename": "flight_smiles.png",
                    "raw_text": REAL_SMILES_GOL_FLIGHT_TEXT,
                }
            ]
        )

        # Check source type detection
        source_type = detect_hotel_do_source_type(REAL_SMILES_GOL_FLIGHT_TEXT)
        self.assertEqual(source_type, "hotel_do_flight_smiles_gol")

        # Outbound flight
        self.assertEqual(data["outboundFlight"]["origin"], "CNF")
        self.assertEqual(data["outboundFlight"]["originTime"], "11:10")
        self.assertEqual(data["outboundFlight"]["destination"], "AEP")
        self.assertEqual(data["outboundFlight"]["destinationTime"], "17:20")
        self.assertEqual(data["outboundFlight"]["stops"], "1 PARADA")
        self.assertEqual(data["outboundFlight"]["airline"], "GOL")

        # Return flight
        self.assertEqual(data["returnFlight"]["origin"], "AEP")
        self.assertEqual(data["returnFlight"]["originTime"], "14:30")
        self.assertEqual(data["returnFlight"]["destination"], "CNF")
        self.assertEqual(data["returnFlight"]["destinationTime"], "20:10")
        self.assertEqual(data["returnFlight"]["stops"], "1 PARADA")
        self.assertEqual(data["returnFlight"]["airline"], "GOL")

    def test_consolidation_hotel_and_smiles_gol(self):
        """TESTE 3: Consolidate hotel + Smiles/GOL flight in a single HOTEL DO."""
        data = parse_hotel_do_multisource(
            [
                {
                    "filename": "hotel_lodging.png",
                    "raw_text": REAL_LODGING_TEXT,
                },
                {
                    "filename": "flight_smiles.png",
                    "raw_text": REAL_SMILES_GOL_FLIGHT_TEXT,
                },
            ]
        )

        # Destination from flight
        self.assertEqual(data["destination"], "Buenos Aires")

        # Period from hotel
        self.assertEqual(data["period"], "04/09/2026 a 07/09/2026")

        # Hotel info from lodging print
        self.assertEqual(data["hotel"], "Believe Madero Hotel")
        self.assertEqual(data["totalPrice"], "1806.00")

        # Flight info from flight print
        self.assertEqual(data["outboundFlight"]["origin"], "CNF")
        self.assertEqual(data["outboundFlight"]["destination"], "AEP")
        self.assertEqual(data["outboundFlight"]["originTime"], "11:10")
        self.assertEqual(data["outboundFlight"]["destinationTime"], "17:20")
        self.assertEqual(data["outboundFlight"]["airline"], "GOL")

        self.assertEqual(data["returnFlight"]["origin"], "AEP")
        self.assertEqual(data["returnFlight"]["destination"], "CNF")
        self.assertEqual(data["returnFlight"]["originTime"], "14:30")
        self.assertEqual(data["returnFlight"]["destinationTime"], "20:10")
        self.assertEqual(data["returnFlight"]["airline"], "GOL")

        # Transfer not included (no transfer info)
        self.assertFalse(data["transferIncluded"])

        # Debug should indicate which file contributed what
        debug = data["_debug"]
        self.assertEqual(
            debug["field_sources"]["hotel"]["filename"],
            "hotel_lodging.png",
        )

    def test_year_completion_from_hotel(self):
        """Flight dates without year should be completed from hotel dates."""
        data = parse_hotel_do_multisource(
            [
                {
                    "filename": "hotel.png",
                    "raw_text": REAL_LODGING_TEXT,
                },
                {
                    "filename": "flight.png",
                    "raw_text": REAL_SMILES_GOL_FLIGHT_TEXT,
                },
            ]
        )

        # The flight text has no year, but hotel has 2026
        # Outbound flight date should be completed to 04/09/2026
        self.assertIn("2026", data["outboundFlight"]["date"])
        self.assertIn("2026", data["returnFlight"]["date"])

    def test_source_type_detection_lodging(self):
        """Lodging print should be classified as hotel_do_lodging."""
        source_type = detect_hotel_do_source_type(REAL_LODGING_TEXT)
        self.assertEqual(source_type, "hotel_do_lodging")

    def test_source_type_detection_smiles_gol(self):
        """Smiles/GOL flight print should be classified as hotel_do_flight_smiles_gol."""
        source_type = detect_hotel_do_source_type(REAL_SMILES_GOL_FLIGHT_TEXT)
        self.assertEqual(source_type, "hotel_do_flight_smiles_gol")

    def test_flight_only_no_hotel(self):
        """When only flight is sent, hotel fields should be empty."""
        data = parse_hotel_do_multisource(
            [
                {
                    "filename": "flight.png",
                    "raw_text": REAL_SMILES_GOL_FLIGHT_TEXT,
                }
            ]
        )

        self.assertEqual(data["outboundFlight"]["origin"], "CNF")
        self.assertEqual(data["returnFlight"]["origin"], "AEP")
        self.assertEqual(data["hotel"], "")
        self.assertEqual(data["totalPrice"], "")

    def test_hotel_only_no_flight(self):
        """When only hotel is sent, flight fields should be empty."""
        data = parse_hotel_do_multisource(
            [
                {
                    "filename": "hotel.png",
                    "raw_text": REAL_LODGING_TEXT,
                }
            ]
        )

        self.assertEqual(data["hotel"], "Believe Madero Hotel")
        self.assertIn("2026", data["periodo"])
        self.assertEqual(data["outboundFlight"]["origin"], "")
        self.assertEqual(data["returnFlight"]["origin"], "")

    def test_debug_output_structure(self):
        """Debug output should include per-file classification and field sources."""
        data = parse_hotel_do_multisource(
            [
                {
                    "filename": "hotel.png",
                    "raw_text": REAL_LODGING_TEXT,
                },
                {
                    "filename": "flight.png",
                    "raw_text": REAL_SMILES_GOL_FLIGHT_TEXT,
                },
            ]
        )

        debug = data["_debug"]
        self.assertIn("source_files", debug)
        self.assertIn("field_sources", debug)
        self.assertEqual(len(debug["source_files"]), 2)

        # Check that each source file has classification
        hotel_file = debug["source_files"][0]
        flight_file = debug["source_files"][1]
        self.assertIn("source_type", hotel_file)
        self.assertIn("source_type", flight_file)
        self.assertIn("flight_parser_strategy", flight_file)

    def test_azul_source_detection(self):
        """Azul-specific text should be classified as hotel_do_flight_azul."""
        azul_text = """Azul Fidelidade
Trocar esse voo
Informar viajantes
CNF 08:00 > VCP 09:30
1 parada
VCP 10:30 > MCZ 13:00"""
        source_type = detect_hotel_do_source_type(azul_text)
        self.assertEqual(source_type, "hotel_do_flight_azul")

    def test_latam_source_detection(self):
        """LATAM-specific text should be classified as hotel_do_flight_latam."""
        latam_text = """LATAM Airlines Brasil
Operado pela LATAM Airlines Brasil
Belo Horizonte (CNF) -> Salvador (SSA) - QUI 24/09
1 parada
07:10 CNF
11:05 SSA"""
        source_type = detect_hotel_do_source_type(latam_text)
        self.assertEqual(source_type, "hotel_do_flight_latam")


# ========================================================
# Real-world test: HOTEL DO lodging + transfer same print
# (period must not be corrupted by transfer dates)
# ========================================================

REAL_LODGING_TRANSFER_TEXT = """TOTAL
R$ 2.900
Tarifa Pública

Detalhe da compra

Colina Lagos Hotel

Check in
Qua. 05 ago. 2026
14:00

Check out
Dom. 09 ago. 2026
12:00

4 noites, 2 adultos

Do Aeroporto Salgado Filho ao
Colina Lagos Hotel

IDA
VOLTA

11:30
Qua. 05 ago. 2026

9:30
Dom. 09 ago. 2026

Traslado Compartilhado em Gramado: Minivan Standard"""


REAL_LODGING_TRANSFER_MERGED_TEXT = """TOTAL
R$ 2.900
Tarifa Pública

Detalhe da compra

Colina Lagos Hotel

Check in Check out
Qua. 05 ago. 2026 Dom. 09 ago. 2026
14:00 12:00

4 noites, 2 adultos

Do Aeroporto Salgado Filho ao
Colina Lagos Hotel

IDA
VOLTA

11:30
Qua. 05 ago. 2026

9:30
Dom. 09 ago. 2026

Traslado Compartilhado em Gramado: Minivan Standard"""


REAL_LODGING_TRANSFER_ADJACENT_TEXT = """TOTAL
R$ 2.900
Colina Lagos Hotel
Check in
Check out
Qua. 05 ago. 2026
Dom. 09 ago. 2026
14:00
12:00
4 noites, 2 adultos
Do Aeroporto Salgado Filho ao
Colina Lagos Hotel
IDA
VOLTA
11:30
Qua. 05 ago. 2026
9:30
Dom. 09 ago. 2026
Traslado Compartilhado em Gramado: Minivan Standard"""


REAL_FREE_CANCELLATION_LODGING_TEXT = """TOTAL
R$ 2.700
Tarifa Pública

Detalhe da compra

Colina Lagos Hotel

Você pode cancelar grátis até 22/07/2026 às 18h00

Rua Borges Medeiro, 5111

Check in
Qua. 24 set. 2026
14:00

Check out
Dom. 28 set. 2026
12:00

4 noites, 2 adultos"""


REAL_MULTILINE_HOTEL_LODGING_TEXT = """TOTAL
R$ 3.100
Tarifa Publica

Detalhe da compra

Wyndham Gramado Termas
Resort & Spa

Voce pode cancelar gratis ate 09/09/2026 as 15h00

Check in
Qui. 24 set. 2026
14:00

Check out
Seg. 28 set. 2026
12:00

4 noites, 2 adultos"""


REAL_AZUL_HOTEL_DO_FLIGHT_TEXT = """Belo Horizonte - Confins (CNF) -> Porto Alegre (POA) - QUI 24/09

Trocar esse voo

08:25

ruído OCR

10:
AS

CONF

Voo 2739 Direto

Duração: 2h 20m

41.800 pontos + ns 33 se

O Desconto aplicado

Porto Alegre (POA) — Belo Horizonte - Confins (CNF) - SEG 28/09

Trocar esse voo

1:
25

ruído OCR

13:
AS

Voo 2740 Direto

CONF

26000-pertes

Duração: 2h 20m

24.700 pontoa + ng 59 46

O Desconto aplicado"""


REAL_AZUL_SEPARATE_FLIGHT_TO_IOS_TEXT = """Belo Horizonte - Confins (CNF) = Ilh\u00e9us (IOS) - QUA 29/07

12:50
14:20

Voo 4912 Direto
Dura\u00e7\u00e3o: 1h 30m

Ilh\u00e9us (IOS) - Belo Horizonte - Confins (CNF) - QUA 05/08

15:00
16:25

Voo 4609 Direto
Dura\u00e7\u00e3o: 1h 25m"""


REAL_OPABA_HOTEL_DO_LODGING_TEXT = """Hospedagem para 3 pessoas R$ 2173
Impostos, taxas e encargos R$ 2.544
Desconto -R$ 234
TOTAL R$ 4.483
Tarifa P\u00fablica

Detalhe da compra

4
Opaba Praia Hotel
Voc\u00ea pode cancelar gr\u00e1tis at\u00e9 26/07/2026 \u00e0s 14h00

Avenida Nes Senhora Aparecida, 1

Check in Check out

Qua. 29 jul. 2026 Qua. 05 ago. 2026
14:00 12:00

7 noites, 2 adultos, 1 crian\u00e7a

Quarto
1 individual(is) e 1 casal

Buffet de caf\u00e9 da manh\u00e3"""


class HotelDoLodgingTransferPeriodTest(unittest.TestCase):
    """Tests for the period extraction when lodging + transfer are in the same print.

    Ensures that transfer IDA/VOLTA dates never corrupt the hotel period.
    """

    def _assert_common(self, data, label=""):
        """Common assertions for all format variants."""
        # Period must be check-in to check-out, NOT check-in to check-in
        self.assertEqual(
            data["periodo"], "05/08/2026 a 09/08/2026",
            f"{label}: periodo wrong"
        )
        self.assertEqual(
            data["period"], "05/08/2026 a 09/08/2026",
            f"{label}: period wrong"
        )
        self.assertNotEqual(
            data["periodo"], "05/08/2026 a 05/08/2026",
            f"{label}: periodo must NOT repeat check-in date"
        )

        # Hotel
        self.assertEqual(data["hotel"], "Colina Lagos Hotel", f"{label}: hotel wrong")

        # Price
        self.assertEqual(data["totalPrice"], "2900.00", f"{label}: totalPrice wrong")

        # Transfer must be detected, but not included automatically.
        self.assertTrue(data["transferDetected"], f"{label}: transferDetected wrong")
        self.assertFalse(data["transferIncluded"], f"{label}: transferIncluded wrong")
        self.assertFalse(data["translado_incluso"], f"{label}: translado_incluso wrong")
        self.assertEqual(data["transferIncludedSource"], "default", f"{label}: transferIncludedSource wrong")

        # Transfer dates should be extracted separately
        self.assertEqual(
            data.get("transferOutboundDate", ""), "05/08/2026",
            f"{label}: transferOutboundDate wrong"
        )
        self.assertEqual(
            data.get("transferOutboundTime", ""), "11:30",
            f"{label}: transferOutboundTime wrong"
        )
        self.assertEqual(
            data.get("transferReturnDate", ""), "09/08/2026",
            f"{label}: transferReturnDate wrong"
        )
        self.assertEqual(
            data.get("transferReturnTime", ""), "09:30",
            f"{label}: transferReturnTime wrong"
        )

        # Nights and passengers
        self.assertEqual(data["nights"], 4, f"{label}: nights wrong")
        self.assertIn("2 adultos", data["passengers"], f"{label}: passengers wrong")

    def test_normal_multiline_format(self):
        """Standard format: Check in / date / Check out / date on separate lines."""
        data = parse_hotel_do_multisource(
            [{"filename": "hotel_transfer.png", "raw_text": REAL_LODGING_TRANSFER_TEXT}]
        )
        self._assert_common(data, "normal_multiline")
        blocks = data["_debug"]["semantic_blocks"]
        self.assertTrue(blocks["price_block"])
        self.assertTrue(blocks["lodging_block"])
        self.assertTrue(blocks["transfer_block"])
        self.assertFalse(blocks["combined_flight_block"])
        self.assertEqual(
            data["_debug"]["field_sources"]["transferOutboundTime"]["source_block"],
            "transfer_block",
        )

    def test_merged_labels_format(self):
        """Merged format: 'Check in Check out' on one line, dates on next line."""
        data = parse_hotel_do_multisource(
            [{"filename": "hotel_transfer.png", "raw_text": REAL_LODGING_TRANSFER_MERGED_TEXT}]
        )
        self._assert_common(data, "merged_labels")

    def test_adjacent_labels_format(self):
        """Adjacent format: 'Check in' / 'Check out' on consecutive lines, dates follow."""
        data = parse_hotel_do_multisource(
            [{"filename": "hotel_transfer.png", "raw_text": REAL_LODGING_TRANSFER_ADJACENT_TEXT}]
        )
        self._assert_common(data, "adjacent_labels")

    def test_transfer_dates_do_not_overwrite_period(self):
        """Transfer IDA/VOLTA dates must NEVER overwrite the hotel period."""
        data = parse_hotel_do_multisource(
            [{"filename": "hotel_transfer.png", "raw_text": REAL_LODGING_TRANSFER_TEXT}]
        )

        # These are the critical assertions from the user's acceptance criteria
        self.assertEqual(data["periodo"], "05/08/2026 a 09/08/2026")
        self.assertEqual(data["period"], "05/08/2026 a 09/08/2026")
        self.assertTrue(data["transferDetected"])
        self.assertFalse(data["transferIncluded"])
        self.assertFalse(data["translado_incluso"])

        # Debug must show the source classification
        debug = data.get("_debug", {})
        source_files = debug.get("source_files", [])
        self.assertEqual(len(source_files), 1)
        self.assertEqual(source_files[0]["source_type"], "hotel_do_mixed")

    def test_compact_transfer_times_are_normalized_only_in_transfer_block(self):
        compact = REAL_LODGING_TRANSFER_ADJACENT_TEXT.replace("11:30", "1645").replace(
            "9:30",
            "1045",
        )
        data = parse_hotel_do_multisource(
            [{"filename": "hotel_transfer_compact.png", "raw_text": compact}]
        )

        self.assertEqual(data["transferOutboundTime"], "16:45")
        self.assertEqual(data["transferReturnTime"], "10:45")
        self.assertEqual(data["checkInTime"], "14:00")
        self.assertEqual(data["checkOutTime"], "12:00")
        decision = data["_debug"]["candidate_decisions"]["transferOutboundTime"]
        self.assertEqual(decision["winner"]["sourceBlock"], "transfer_block")
        self.assertEqual(decision["winner"]["raw"], "1645")
        self.assertEqual(decision["winner"]["normalized"], "16:45")


class HotelDoAzulRegressionTest(unittest.TestCase):
    def test_multi_image_azul_flight_and_hotel_do_lodging_are_merged(self):
        data = parse_hotel_do_multisource(
            [
                {
                    "filename": "azul_flight.png",
                    "raw_text": REAL_AZUL_SEPARATE_FLIGHT_TO_IOS_TEXT,
                    "source_type": "hotel_do_flight",
                },
                {
                    "filename": "opaba_hotel.png",
                    "raw_text": REAL_OPABA_HOTEL_DO_LODGING_TEXT,
                    "source_type": "hotel_do_mixed",
                },
            ]
        )

        self.assertEqual(data["destination"], "Ilh\u00e9us")
        self.assertEqual(data["destino"], "Ilh\u00e9us")
        self.assertEqual(data["mainAirline"], "Azul")
        self.assertEqual(data["airline"], "Azul")

        self.assertEqual(data["data_ida"], "29/07/2026")
        self.assertEqual(data["origem_ida"], "CNF")
        self.assertEqual(data["horario_saida_ida"], "12:50")
        self.assertEqual(data["destino_ida"], "IOS")
        self.assertEqual(data["horario_chegada_ida"], "14:20")
        self.assertEqual(data["tipo_voo_ida"], "DIRETO")
        self.assertEqual(data["flightNumber_ida"], "4912")

        self.assertEqual(data["data_volta"], "05/08/2026")
        self.assertEqual(data["origem_volta"], "IOS")
        self.assertEqual(data["horario_saida_volta"], "15:00")
        self.assertEqual(data["destino_volta"], "CNF")
        self.assertEqual(data["horario_chegada_volta"], "16:25")
        self.assertEqual(data["tipo_voo_volta"], "DIRETO")
        self.assertEqual(data["flightNumber_volta"], "4609")

        self.assertEqual(data["outboundFlight"]["airline"], "Azul")
        self.assertEqual(data["outboundFlight"]["flightNumber"], "4912")
        self.assertEqual(data["returnFlight"]["airline"], "Azul")
        self.assertEqual(data["returnFlight"]["flightNumber"], "4609")

        self.assertEqual(data["hotel"], "Opaba Praia Hotel")
        self.assertEqual(data["periodo"], "29/07/2026 a 05/08/2026")
        self.assertEqual(data["valor_total"], "R$ 4.483,00")
        self.assertEqual(data["totalPrice"], "4483.00")
        self.assertEqual(data["adultsCount"], 2)
        self.assertEqual(data["childrenCount"], 1)
        self.assertEqual(data["infantsCount"], 0)
        self.assertEqual(data["passengersLabel"], "2 adultos e 1 crian\u00e7a")
        self.assertEqual(data["carryOnBags"], "3")
        self.assertEqual(data["personalItems"], "3")
        self.assertEqual(data["alimentacao"], "Buffet de caf\u00e9 da manh\u00e3")
        self.assertEqual(data["quarto"], "Quarto")
        self.assertFalse(data["transferIncluded"])

        debug = data["_debug"]
        self.assertTrue(debug["multiImageMerge"]["enabled"])
        self.assertIn("hotel_do_flight", debug["multiImageMerge"]["sources"])
        self.assertIn(
            debug["multiImageMerge"]["usedForFlights"],
            {"hotel_do_flight", "hotel_do_flight_azul"},
        )
        self.assertIn(
            debug["multiImageMerge"]["usedForLodging"],
            {"hotel_do_mixed", "hotel_do_lodging", "hotel_do_lodging_only"},
        )
        self.assertIn("horario_saida_ida", debug["multiImageMerge"]["fieldsFromFlightImage"])
        self.assertIn("hotel", debug["multiImageMerge"]["fieldsFromLodgingImage"])

        flight_debug = debug["flightImageParsing"]
        self.assertEqual(flight_debug["routeBlocksFound"], 2)
        self.assertEqual(flight_debug["inferredAirline"], "Azul")
        self.assertTrue(flight_debug["yearResolvedFromPeriod"])
        self.assertEqual(flight_debug["outboundTimes"], ["12:50", "14:20"])
        self.assertEqual(flight_debug["returnTimes"], ["15:00", "16:25"])
        self.assertEqual(flight_debug["outboundFlightNumber"], "4912")
        self.assertEqual(flight_debug["returnFlightNumber"], "4609")

        lodging_debug = debug["lodgingImageParsing"]
        self.assertEqual(lodging_debug["hotelCandidate"], "Opaba Praia Hotel")
        self.assertIn("4", lodging_debug["rejectedHotelCandidates"])

    def test_hotel_name_from_multiline_block_before_free_cancellation(self):
        data = parse_hotel_do_multisource(
            [{"filename": "hotel.png", "raw_text": REAL_MULTILINE_HOTEL_LODGING_TEXT}]
        )

        self.assertEqual(data["hotel"], "Wyndham Gramado Termas Resort & Spa")
        lodging_debug = data["_debug"]["source_files"][0]["lodging_debug"]
        self.assertEqual(
            lodging_debug["hotel_strategy"],
            "multiline_block_before_cancellation",
        )
        self.assertGreater(lodging_debug["hotel_confidence"], 0.9)
        discarded = [
            candidate
            for candidate in lodging_debug["hotel_candidates"]
            if candidate["value"] == "Resort & Spa"
        ]
        self.assertTrue(discarded)

    def test_hotel_name_from_line_before_free_cancellation(self):
        data = parse_hotel_do_multisource(
            [{"filename": "hotel.png", "raw_text": REAL_FREE_CANCELLATION_LODGING_TEXT}]
        )

        self.assertEqual(data["hotel"], "Colina Lagos Hotel")
        lodging_debug = data["_debug"]["source_files"][0]["lodging_debug"]
        self.assertEqual(
            lodging_debug["hotel_strategy"],
            "line_before_free_cancellation",
        )

    def test_azul_hotel_do_flight_visual_ocr(self):
        flight, strategy, debug = parse_flight_with_airline_parser(
            REAL_AZUL_HOTEL_DO_FLIGHT_TEXT,
            "hotel_do_flight_azul",
            2026,
        )

        self.assertEqual(strategy, "azul_hotel_do_visual_fallback")
        self.assertEqual(flight["outboundFlight"]["airline"], "Azul")
        self.assertEqual(flight["outboundFlight"]["date"], "24/09/2026")
        self.assertEqual(flight["outboundFlight"]["origin"], "CNF")
        self.assertEqual(flight["outboundFlight"]["destination"], "POA")
        self.assertEqual(flight["outboundFlight"]["originTime"], "08:25")
        self.assertEqual(flight["outboundFlight"]["destinationTime"], "10:45")
        self.assertEqual(flight["outboundFlight"]["stops"], "DIRETO")

        self.assertEqual(flight["returnFlight"]["airline"], "Azul")
        self.assertEqual(flight["returnFlight"]["date"], "28/09/2026")
        self.assertEqual(flight["returnFlight"]["origin"], "POA")
        self.assertEqual(flight["returnFlight"]["destination"], "CNF")
        self.assertEqual(flight["returnFlight"]["originTime"], "11:25")
        self.assertEqual(flight["returnFlight"]["destinationTime"], "13:45")
        self.assertEqual(flight["returnFlight"]["stops"], "DIRETO")

        self.assertTrue(debug["outbound_block_found"])
        self.assertTrue(debug["return_block_found"])
        reconstructed = [
            item
            for segment in debug["segments"]
            for item in segment["reconstructed_times"]
        ]
        self.assertTrue(any(item["time"] == "10:45" for item in reconstructed))
        self.assertTrue(any(item["time"] == "11:25" for item in reconstructed))
        self.assertTrue(any(item["time"] == "13:45" for item in reconstructed))

    def test_consolidates_hotel_and_azul_flight_with_hotel_year(self):
        data = parse_hotel_do_multisource(
            [
                {
                    "filename": "hotel.png",
                    "raw_text": REAL_FREE_CANCELLATION_LODGING_TEXT,
                },
                {
                    "filename": "azul.png",
                    "raw_text": REAL_AZUL_HOTEL_DO_FLIGHT_TEXT,
                },
            ]
        )

        self.assertEqual(data["hotel"], "Colina Lagos Hotel")
        self.assertEqual(data["period"], "24/09/2026 a 28/09/2026")
        self.assertEqual(data["quantidade_passageiros"], 2)
        self.assertEqual(data["airline"], "Azul")
        self.assertEqual(data["outboundFlight"]["date"], "24/09/2026")
        self.assertEqual(data["outboundFlight"]["origin"], "CNF")
        self.assertEqual(data["outboundFlight"]["originTime"], "08:25")
        self.assertEqual(data["outboundFlight"]["destination"], "POA")
        self.assertEqual(data["outboundFlight"]["destinationTime"], "10:45")
        self.assertEqual(data["returnFlight"]["date"], "28/09/2026")
        self.assertEqual(data["returnFlight"]["origin"], "POA")
        self.assertEqual(data["returnFlight"]["originTime"], "11:25")
        self.assertEqual(data["returnFlight"]["destination"], "CNF")
        self.assertEqual(data["returnFlight"]["destinationTime"], "13:45")

        azul_debug = data["_debug"]["source_files"][1]
        self.assertEqual(azul_debug["source_type"], "hotel_do_flight_azul")
        self.assertEqual(
            azul_debug["flight_parser_strategy"],
            "azul_hotel_do_visual_fallback",
        )


if __name__ == "__main__":
    unittest.main()
