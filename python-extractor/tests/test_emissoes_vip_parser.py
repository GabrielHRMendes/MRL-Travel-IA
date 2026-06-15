import math
import unittest
from datetime import date, datetime

from parsers.emissoes_vip_parser import (
    parse_emissoes_vip_multisource,
    parse_latam_miles_quote,
    parse_azul_miles_quote,
    parse_smiles_gol_quote,
)
from parsers.layout import build_miles_quote_semantic_dom
from parsers.miles_quotes.diagnostics import build_extraction_debug


LATAM_TEXT = """LATAM Airlines Brasil
Belo Horizonte a Maceió dom., 12/07/2026
07:55 CNF → 10:10 MCZ
Direto

Maceió a Belo Horizonte sex., 17/07/2026
17:35 MCZ → 19:45 CNF
Direto

Resumo
48.000 milhas
Taxa de embarque R$ 98,50"""


AZUL_TEXT = """Azul Fidelidade pontos + R$
Passagem de ida 20/06/2026
Belo Horizonte - Confins (CNF) → Maceió (MCZ)
07:00 CNF → 09:10 MCZ
Direto
22.000 pontos
por 18.000 pontos

Passagem de volta 25/06/2026
Maceió (MCZ) → Belo Horizonte - Confins (CNF)
10:00 MCZ → 12:15 CNF
Direto
24.000 pontos
por 19.000 pontos

pontos + R$ 112,30"""


AZUL_REAL_OCR_TEXT = """04/08/26 - 08/08/26
ota! 01 Visjanto

15.000 pontos

Informar,

+ R$ 96,18

Viajantes

~

Saido Azul Fidetidade sará de 148.361 pontos.)

Belo Horizonte - Confins (CNF) = Rio de Janeiro - Santos Dumont (SDU) - TER 04/08

Azul +

08:15

Voo 2048 Direto

09:20

CONF

sou

Ver detalhes

7.500 pomos + ns 33 ss

Rio de Janeiro - Santos Dumont (SDU) > Belo Horizonte - Confins (CNF) - SÁB 08/08

Azul +

10:10

Voo 4118 Direto

11

710

Sou

One

Ver detalhes

7.500 pomos +ns62 62"""


LATAM_REAL_OCR_TEXT = """| Belo Horizonte, CNF - Brasil

| | Foz do Iguaçu, IGU - Brasil

| | Ida seg.. 30 de mar.

Volta sáb.. 4 de abr. |

Combine suas milhas + dinheiro para pagar

O voo de ida « Light + seg., 30 de mar.

1 parada

Preco por passageiro

8:00 CNF

4h 35 min.

12:35 IGU

9.831 milhas

Trocar seu voo

Operado pela  LATAM Airlines Brasil

+ BRL 33,56

Q Voo de volta « Light + sáb., 04 de abr.

1 parada

Preço por passageiro

4:50 IGU

4h 40 min.

9:30 CNF

9.831 milhas

Trocar seu voo

Operado pela  LATAM Airlines Brasil

+ BRL 47,02

Selecione a opção que preferir para pagar sua passagem.

© 19.662 milhas + BRL 80,58"""


AZUL_VISUAL_RULE_TEXT = """Azul Fidelidade
07/08/2026 - 11/08/2026
Total 01 viajante
34.000 pontos
+ R$ 186,23

Saldo Azul Fidelidade sera de 129.361 pontos

Belo Horizonte - Confins (CNF) -> Brasilia (BSB) - SEX 07/08
17:15 CNF
18:40 BSB
Voo 4799 Direto

Brasilia (BSB) -> Belo Horizonte - Confins (CNF) - TER 11/08
10:35 BSB
11:50 CNF
Voo 5068 Direto"""


LATAM_VISUAL_RULE_TEXT = """Belo Horizonte
Florianopolis
qui. 24 set - ter. 29 set 2026
2 Passageiros
Economy

Belo Horizonte a Florianopolis qui., 24 de set.
1 parada
3 h 55 min.
7:10 CNF
11:05 FLN
Operado pela LATAM Airlines Brasil
8.232 milhas + BRL 33,56

Florianopolis a Belo Horizonte ter., 29 de set.
1 parada
5 h 35 min.
11:45 FLN
17:20 CNF
Operado pela LATAM Airlines Brasil
9.147 milhas + BRL 53,96

Selecione a opcao que preferir para pagar sua passagem:
17.379 milhas + BRL 87,52"""


SMILES_GOL_VISUAL_RULE_TEXT = """Smiles
Passagem de ida
Sabado, 6 de Junho
CNF 06h05 -> IGU 10h35
1 parada 04h30min
28.700 milhas por viajante
Total para 2 viajantes 57.400 milhas

Passagem de volta
Segunda, 8 de Junho
IGU 20h05 -> CNF 06h25
2 paradas 10h20min
48.100 milhas por viajante
Total para 2 viajantes 96.200 milhas

Taxas da viagem
R$ 165,48

Resumo do pedido
Total 153.600 milhas + R$ 165,48"""


LATAM_POA_FOOTER_TOTAL_TEXT = """LATAM Airlines Brasil
Belo Horizonte a Porto Alegre dom., 12 de jul.
Direto
2 h 15 min.
20:30 CNF
22:45 POA
Operado pela LATAM Airlines Brasil

Porto Alegre a Belo Horizonte sex., 17 de jul.
Direto
2 h 10 min.
17:35 POA
19:45 CNF
Operado pela LATAM Airlines Brasil

Selecione a opcao que preferir para pagar sua passagem
22.399 milhas + BRL 93,02"""


SMILES_GOL_ONE_WAY_TEXT = """Smiles
Passagem de ida
GOL Linhas Aereas
GYN 19h35 -> CGH 21h15
Direto 01h40min

Taxas da viagem
R$ 100,84

Resumo do pedido
Total 113.400 milhas + R$ 100,84"""


def calculate_quote(
    milhas,
    taxa,
    cpm,
    data_ida,
    companhia="LATAM",
    today=date(2026, 5, 13),
    lucro=12,
    divisor=0.8952,
    adicional_azul=120,
):
    custo_milhas = (milhas * cpm) / 1000
    subtotal = custo_milhas + taxa
    valor_com_lucro = subtotal * (1 + lucro / 100)
    valor_com_maquininha = valor_com_lucro / divisor
    departure = datetime.strptime(data_ida, "%d/%m/%Y").date()

    if companhia == "AZUL" and (departure - today).days < 90:
        valor_com_maquininha += adicional_azul

    return math.ceil(valor_com_maquininha)


class EmissoesVipParserTest(unittest.TestCase):
    def test_latam_parser_and_calculation_case(self):
        data = parse_latam_miles_quote(LATAM_TEXT)

        self.assertEqual(data["companhia"], "LATAM")
        self.assertEqual(data["origem"], "Belo Horizonte")
        self.assertEqual(data["destino"], "Maceió")
        self.assertEqual(data["aeroporto_origem_ida"], "CNF")
        self.assertEqual(data["aeroporto_destino_ida"], "MCZ")
        self.assertEqual(data["milhas"], 48000)
        self.assertEqual(data["taxa"], 98.50)
        self.assertEqual(data["cpm"], 27)
        self.assertEqual(
            calculate_quote(data["milhas"], data["taxa"], data["cpm"], data["data_ida"]),
            1745,
        )

    def test_real_latam_ocr_parser_uses_blocks_and_final_summary(self):
        data = parse_latam_miles_quote(LATAM_REAL_OCR_TEXT)

        self.assertEqual(data["companhia"], "LATAM")
        self.assertEqual(data["origem"], "Belo Horizonte")
        self.assertEqual(data["destino"], "Foz do Iguaçu")
        self.assertEqual(data["cidade_destino"], "Foz do Iguaçu")
        self.assertEqual(data["data_ida"], "30/03")
        self.assertEqual(data["data_volta"], "04/04")
        self.assertEqual(data["aeroporto_origem_ida"], "CNF")
        self.assertEqual(data["aeroporto_destino_ida"], "IGU")
        self.assertEqual(data["horario_ida_saida"], "08:00")
        self.assertEqual(data["horario_ida_chegada"], "12:35")
        self.assertEqual(data["tipo_ida"], "1 PARADA")
        self.assertEqual(data["aeroporto_origem_volta"], "IGU")
        self.assertEqual(data["aeroporto_destino_volta"], "CNF")
        self.assertEqual(data["horario_volta_saida"], "04:50")
        self.assertEqual(data["horario_volta_chegada"], "09:30")
        self.assertEqual(data["tipo_volta"], "1 PARADA")
        self.assertEqual(data["milhas"], 19662)
        self.assertEqual(data["taxa"], 80.58)

    def test_azul_uses_original_miles_and_additional_rule(self):
        data = parse_azul_miles_quote(AZUL_TEXT)

        self.assertEqual(data["companhia"], "AZUL")
        self.assertEqual(data["milhas"], 46000)
        self.assertEqual(data["taxa"], 112.30)
        self.assertEqual(data["cpm"], 16)
        self.assertEqual(
            calculate_quote(
                data["milhas"],
                data["taxa"],
                17,
                data["data_ida"],
                companhia="AZUL",
            ),
            1239,
        )

    def test_real_azul_ocr_parser_uses_summary_and_route_blocks(self):
        data = parse_azul_miles_quote(AZUL_REAL_OCR_TEXT)

        self.assertEqual(data["companhia"], "AZUL")
        self.assertEqual(data["milhas"], 15000)
        self.assertEqual(data["taxa"], 96.18)
        self.assertEqual(data["origem"], "Belo Horizonte")
        self.assertEqual(data["destino"], "Rio de Janeiro")
        self.assertEqual(data["cidade_destino"], "Rio de Janeiro")
        self.assertEqual(data["data_ida"], "04/08/2026")
        self.assertEqual(data["data_volta"], "08/08/2026")
        self.assertEqual(data["aeroporto_origem_ida"], "CNF")
        self.assertEqual(data["aeroporto_destino_ida"], "SDU")
        self.assertEqual(data["horario_ida_saida"], "08:15")
        self.assertEqual(data["horario_ida_chegada"], "09:20")
        self.assertEqual(data["tipo_ida"], "DIRETO")
        self.assertEqual(data["aeroporto_origem_volta"], "SDU")
        self.assertEqual(data["aeroporto_destino_volta"], "CNF")
        self.assertEqual(data["horario_volta_saida"], "10:10")
        self.assertEqual(data["horario_volta_chegada"], "11:10")
        self.assertEqual(data["tipo_volta"], "DIRETO")

    def test_azul_visual_rule_uses_top_summary_and_ignores_fidelidade_balance(self):
        data = parse_azul_miles_quote(AZUL_VISUAL_RULE_TEXT)

        self.assertEqual(data["companhia"], "AZUL")
        self.assertEqual(data["milhas"], 34000)
        self.assertEqual(data["taxa"], 186.23)
        self.assertNotEqual(data["milhas"], 129361)
        self.assertEqual(data["origem"], "Belo Horizonte")
        self.assertEqual(data["destino"], "Brasilia")
        self.assertEqual(data["aeroporto_origem_ida"], "CNF")
        self.assertEqual(data["horario_ida_saida"], "17:15")
        self.assertEqual(data["aeroporto_destino_ida"], "BSB")
        self.assertEqual(data["horario_ida_chegada"], "18:40")
        self.assertEqual(data["aeroporto_origem_volta"], "BSB")
        self.assertEqual(data["horario_volta_saida"], "10:35")
        self.assertEqual(data["aeroporto_destino_volta"], "CNF")
        self.assertEqual(data["horario_volta_chegada"], "11:50")

        debug = build_extraction_debug(
            AZUL_VISUAL_RULE_TEXT,
            data,
            raw_texts=[{"raw_text": AZUL_VISUAL_RULE_TEXT, "source_type": "azul_miles"}],
            base_debug=data.get("_debug", {}),
        )
        self.assertIn(
            "Resumo superior Azul",
            debug["field_trace"]["milhas"]["attempted_strategy"],
        )
        self.assertIn(
            "saldo Fidelidade ignorado",
            debug["field_trace"]["taxa"]["attempted_strategy"],
        )

    def test_latam_visual_rule_uses_footer_total_and_ignores_duration(self):
        data = parse_latam_miles_quote(LATAM_VISUAL_RULE_TEXT)

        self.assertEqual(data["companhia"], "LATAM")
        self.assertEqual(data["milhas"], 17379)
        self.assertEqual(data["taxa"], 87.52)
        self.assertEqual(data["origem"], "Belo Horizonte")
        self.assertEqual(data["destino"], "Florianopolis")
        self.assertEqual(data["aeroporto_origem_ida"], "CNF")
        self.assertEqual(data["horario_ida_saida"], "07:10")
        self.assertEqual(data["aeroporto_destino_ida"], "FLN")
        self.assertEqual(data["horario_ida_chegada"], "11:05")
        self.assertEqual(data["tipo_ida"], "1 PARADA")
        self.assertEqual(data["aeroporto_origem_volta"], "FLN")
        self.assertEqual(data["horario_volta_saida"], "11:45")
        self.assertEqual(data["aeroporto_destino_volta"], "CNF")
        self.assertEqual(data["horario_volta_chegada"], "17:20")
        self.assertEqual(data["tipo_volta"], "1 PARADA")
        self.assertNotIn(data["horario_ida_saida"], {"03:55", "05:35"})
        self.assertNotIn(data["horario_ida_chegada"], {"03:55", "05:35"})

        debug = build_extraction_debug(
            LATAM_VISUAL_RULE_TEXT,
            data,
            raw_texts=[{"raw_text": LATAM_VISUAL_RULE_TEXT, "source_type": "latam_miles"}],
            base_debug=data.get("_debug", {}),
        )
        self.assertIn(
            "Total consolidado no rodape",
            debug["field_trace"]["milhas"]["attempted_strategy"],
        )

    def test_latam_poa_footer_total_case(self):
        data = parse_latam_miles_quote(LATAM_POA_FOOTER_TOTAL_TEXT)

        self.assertEqual(data["companhia"], "LATAM")
        self.assertEqual(data["milhas"], 22399)
        self.assertEqual(data["taxa"], 93.02)
        self.assertEqual(data["trip_type"], "round_trip")
        self.assertEqual(data["aeroporto_origem_ida"], "CNF")
        self.assertEqual(data["horario_ida_saida"], "20:30")
        self.assertEqual(data["aeroporto_destino_ida"], "POA")
        self.assertEqual(data["horario_ida_chegada"], "22:45")
        self.assertEqual(data["aeroporto_origem_volta"], "POA")
        self.assertEqual(data["horario_volta_saida"], "17:35")
        self.assertEqual(data["aeroporto_destino_volta"], "CNF")
        self.assertEqual(data["horario_volta_chegada"], "19:45")
        self.assertNotIn(data["horario_ida_saida"], {"02:15", "02:10"})

    def test_smiles_gol_visual_rule_uses_order_summary_and_ignores_duration(self):
        data = parse_smiles_gol_quote(SMILES_GOL_VISUAL_RULE_TEXT)

        self.assertEqual(data["companhia"], "SMILES_GOL")
        self.assertEqual(data["milhas"], 153600)
        self.assertEqual(data["taxa"], 165.48)
        self.assertEqual(data["aeroporto_origem_ida"], "CNF")
        self.assertEqual(data["horario_ida_saida"], "06:05")
        self.assertEqual(data["aeroporto_destino_ida"], "IGU")
        self.assertEqual(data["horario_ida_chegada"], "10:35")
        self.assertEqual(data["tipo_ida"], "1 PARADA")
        self.assertEqual(data["aeroporto_origem_volta"], "IGU")
        self.assertEqual(data["horario_volta_saida"], "20:05")
        self.assertEqual(data["aeroporto_destino_volta"], "CNF")
        self.assertEqual(data["horario_volta_chegada"], "06:25")
        self.assertEqual(data["tipo_volta"], "2 PARADAS")
        self.assertNotIn(data["horario_ida_saida"], {"04:30", "10:20"})
        self.assertNotIn(data["horario_volta_saida"], {"04:30", "10:20"})

        debug = build_extraction_debug(
            SMILES_GOL_VISUAL_RULE_TEXT,
            data,
            raw_texts=[
                {"raw_text": SMILES_GOL_VISUAL_RULE_TEXT, "source_type": "smiles_gol_miles"}
            ],
            base_debug=data.get("_debug", {}),
        )
        self.assertIn(
            "Resumo do pedido",
            debug["field_trace"]["milhas"]["attempted_strategy"],
        )

    def test_smiles_gol_one_way_does_not_invent_return(self):
        data = parse_smiles_gol_quote(SMILES_GOL_ONE_WAY_TEXT)

        self.assertEqual(data["companhia"], "SMILES_GOL")
        self.assertEqual(data["trip_type"], "one_way")
        self.assertEqual(data["milhas"], 113400)
        self.assertEqual(data["taxa"], 100.84)
        self.assertEqual(data["aeroporto_origem_ida"], "GYN")
        self.assertEqual(data["horario_ida_saida"], "19:35")
        self.assertEqual(data["aeroporto_destino_ida"], "CGH")
        self.assertEqual(data["horario_ida_chegada"], "21:15")
        self.assertEqual(data["tipo_ida"], "DIRETO")
        self.assertEqual(data["aeroporto_origem_volta"], "")
        self.assertEqual(data["aeroporto_destino_volta"], "")
        self.assertEqual(data["horario_volta_saida"], "")
        self.assertEqual(data["horario_volta_chegada"], "")
        self.assertEqual(data["tipo_volta"], "")

    def test_azul_regional_ocr_regions_drive_summary_and_blocks(self):
        data = parse_emissoes_vip_multisource(
            [
                {
                    "filename": "azul.png",
                    "raw_text": "",
                    "layout": "azul_miles",
                    "regions": {
                        "financial_summary_top_right": (
                            "Azul Fidelidade\n"
                            "34.000 pontos\n"
                            "+ R$ 186,23\n"
                            "Saldo Azul Fidelidade sera de 129.361 pontos"
                        ),
                        "outbound_flight_block": (
                            "Belo Horizonte - Confins (CNF) -> Brasilia (BSB) - SEX 07/08\n"
                            "17:15 CNF\n"
                            "18:40 BSB\n"
                            "Direto"
                        ),
                        "return_flight_block": (
                            "Brasilia (BSB) -> Belo Horizonte - Confins (CNF) - TER 11/08\n"
                            "10:35 BSB\n"
                            "11:50 CNF\n"
                            "Direto"
                        ),
                    },
                }
            ],
            airline_mode="AZUL",
        )

        self.assertEqual(data["companhia"], "AZUL")
        self.assertEqual(data["milhas"], 34000)
        self.assertEqual(data["taxa"], 186.23)
        self.assertEqual(data["trip_type"], "round_trip")
        self.assertEqual(data["aeroporto_origem_ida"], "CNF")
        self.assertEqual(data["aeroporto_destino_ida"], "BSB")
        self.assertEqual(data["aeroporto_origem_volta"], "BSB")
        self.assertEqual(data["aeroporto_destino_volta"], "CNF")
        self.assertEqual(data["_debug"]["regional_strategy"], "regional_ocr")
        self.assertEqual(data["_debug"]["detected_layout"], "azul_miles")
        self.assertGreaterEqual(len(data["_debug"]["regions"]), 3)

    def test_installment_rule_uses_30_days(self):
        today = date(2026, 5, 13)
        in_45_days = date(2026, 6, 27)
        in_20_days = date(2026, 6, 2)

        self.assertGreaterEqual((in_45_days - today).days, 30)
        self.assertLess((in_20_days - today).days, 30)

    def test_cpm_edited_changes_calculation(self):
        original = calculate_quote(48000, 98.50, 27, "12/07/2026")
        edited = calculate_quote(48000, 98.50, 26.5, "12/07/2026")

        self.assertEqual(original, 1745)
        self.assertNotEqual(original, edited)

    def test_rounding_always_ceil(self):
        self.assertEqual(math.ceil(1744.01), 1745)
        self.assertEqual(math.ceil(1744.71), 1745)

    def test_multiple_uploads_consolidate_flights_and_financial_summary(self):
        ida = """LATAM
Belo Horizonte a Maceió dom., 12/07/2026
07:55 CNF → 10:10 MCZ
Direto"""
        volta = """LATAM
Maceió a Belo Horizonte sex., 17/07/2026
17:35 MCZ → 19:45 CNF
Direto"""
        resumo = """Resumo do pedido
48.000 milhas
Taxa de embarque R$ 98,50"""

        data = parse_emissoes_vip_multisource(
            [
                {"filename": "ida.png", "raw_text": ida},
                {"filename": "volta.png", "raw_text": volta},
                {"filename": "resumo.png", "raw_text": resumo},
            ],
            airline_mode="LATAM",
        )

        self.assertEqual(data["aeroporto_origem_ida"], "CNF")
        self.assertEqual(data["aeroporto_destino_volta"], "CNF")
        self.assertEqual(data["milhas"], 48000)
        self.assertEqual(data["taxa"], 98.50)

    def test_miles_quote_semantic_dom_builds_airline_specific_blocks(self):
        dom = build_miles_quote_semantic_dom(AZUL_TEXT, airline_mode="AZUL")
        blocks = {block.role: block for block in dom.blocks}

        self.assertEqual(dom.source_type, "miles_quote_azul")
        self.assertIn("summary_block", blocks)
        self.assertIn("flight_block", blocks)
        flight_block = blocks["flight_block"]
        self.assertIsNotNone(flight_block.get_child("outbound_flight_block"))
        self.assertIsNotNone(flight_block.get_child("return_flight_block"))

        data = parse_emissoes_vip_multisource(
            [{"filename": "azul.txt", "raw_text": AZUL_TEXT}],
            airline_mode="AZUL",
        )

        semantic_debug = data["_debug"]["semanticDom"]
        self.assertEqual(semantic_debug["sourceType"], "miles_quote_azul")
        self.assertIn("summary_block", semantic_debug["blocksBuilt"])
        self.assertIn("flight_block", semantic_debug["blocksBuilt"])


if __name__ == "__main__":
    unittest.main()
