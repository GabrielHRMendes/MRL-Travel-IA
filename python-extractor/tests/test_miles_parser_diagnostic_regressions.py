import unittest

from parsers.emissoes_vip_parser import (
    parse_azul_miles_quote,
    parse_latam_miles_quote,
    parse_smiles_gol_quote,
)
from parsers.miles_quotes.diagnostics import (
    STATUS_FOUND,
    STATUS_PARTIAL_OCR_CANDIDATE,
    STATUS_PARSER_MISS,
    build_extraction_debug,
)


LATAM_BOSTON_TEXT = """LATAM Airlines Brasil
Belo Horizonte, CNF - Brasil
Boston, BOS - Estados Unidos
Ida seg., 18 de maio
Volta sex., 22 de maio

O voo de ida Light + seg., 18 de maio
Direto
08:00 CNF
16:10 BOS
30.000 milhas
+ BRL 60,00

O voo de volta Light + sex., 22 de maio
Direto
22:00 BOS
06:30 CNF
30.000 milhas
+ BRL 60,00

60.000 milhas + BRL 120,00"""


AZUL_MISSING_TOTAL_WITH_TWO_LEGS_TEXT = """Azul Fidelidade
04/08/26 - 08/08/26
01 Viajante
+ R$ 93,02

Belo Horizonte - Confins (CNF) = Recife (REC) - TER 04/08
Azul
08:15
Voo 2048 Direto
09:20
7.500 pontos + R$ 46,51

Recife (REC) > Belo Horizonte - Confins (CNF) - SAB 08/08
Azul
10:10
Voo 4118 Direto
11:10
7.500 pontos + R$ 46,51"""


AZUL_MISSING_TOTAL_WITH_ONE_LEG_TEXT = """Azul Fidelidade
04/08/26
01 Viajante
+ R$ 46,51

Belo Horizonte - Confins (CNF) = Recife (REC) - TER 04/08
Azul
08:15
Voo 2048 Direto
09:20
7.500 pontos + R$ 46,51"""


AZUL_AMBIGUOUS_TIME_TEXT = """Azul Fidelidade
04/08/26 - 08/08/26
+ R$ 93,02

Belo Horizonte - Confins (CNF) = Recife (REC) - TER 04/08
Azul
08:15
Voo 2048 Direto
09:20
7.500 pontos

Recife (REC) > Belo Horizonte - Confins (CNF) - SAB 08/08
Azul
10:10
Voo 4118 Direto
1
230
7.500 pontos"""


AZUL_TOP_SUMMARY_TEXT = """Azul Fidelidade
20.000 pontos
+ R$ 93,02
Saldo Azul Fidelidade sera de 148.361 pontos.

Belo Horizonte - Confins (CNF) = Foz do Iguacu (IGU) - TER 04/08
Azul
08:15
Voo 2048 Direto
09:20
10.000 pontos + R$ 46,51

Foz do Iguacu (IGU) > Belo Horizonte - Confins (CNF) - SAB 08/08
Azul
10:10
Voo 4118 Direto
11:10
10.000 pontos + R$ 46,51"""


AZUL_TOP_SUMMARY_WITH_FIDELIDADE_BALANCE_TEXT = """Azul Fidelidade
otal 01 Visjanto

21.840 pontos

Informar

E R$ 87,52

Viajantes

—

Saido Azul Fidetidade será de 53.345 pontos.)

Belo Horizonte - Confins (CNF) = Foz do Iguaçu (IGU) - TER 04/08

Azul

08:15

Voo 2048 Direto

09:20

10.920 pontos ns 33 se

Foz do Iguaçu (IGU) > Belo Horizonte - Confins (CNF) - SAB 08/08

Azul

10:10

Voo 4118 Direto

11:10

10.920 portos + 1553 26"""


SMILES_REAL_LAYOUT_TEXT = """Smiles
Resumo do pedido
30.000 milhas + R$ 88,40

Passagem de ida
Segunda, 18 de Maio
CNF 06h15 + GRU07h40
Voo GOL direto

Passagem de volta
Sexta, 22 de Maio
GRU 13h30 + CNF 14h45
Voo GOL direto"""


SMILES_COMPACT_RETURN_TEXT = """Smiles
Passagem de ida
Sexta, 06 de Março
CNF 06h15 + IGU 08h10
Voo GOL direto

Passagem de volta
Terça, 10 de Março
à parada 04h40min
IGUOSh5O + CNF 10h30

Taxas da viagem
R$ 120,00
Resumo do pedido
40.000 milhas + R$ 120,00"""


class MilesParserDiagnosticRegressionTest(unittest.TestCase):
    def test_latam_destination_accepts_country_other_than_brazil(self):
        data = parse_latam_miles_quote(LATAM_BOSTON_TEXT)

        self.assertEqual(data["destino"], "Boston")
        self.assertEqual(data["cidade_destino"], "Boston")
        self.assertEqual(data["aeroporto_destino_ida"], "BOS")

        debug = build_extraction_debug(
            LATAM_BOSTON_TEXT,
            data,
            raw_texts=[{"raw_text": LATAM_BOSTON_TEXT, "source_type": "latam_miles"}],
            base_debug=data.get("_debug", {}),
        )

        self.assertEqual(debug["field_trace"]["destino"]["status"], STATUS_FOUND)
        self.assertIn("Estados Unidos", debug["field_trace"]["destino"]["matched_text"])

    def test_latam_diagnostic_does_not_mark_foreign_destination_as_ocr_miss(self):
        parsed = parse_latam_miles_quote(LATAM_BOSTON_TEXT)
        parsed["destino"] = ""
        parsed["cidade_destino"] = ""

        debug = build_extraction_debug(
            LATAM_BOSTON_TEXT,
            parsed,
            raw_texts=[{"raw_text": LATAM_BOSTON_TEXT, "source_type": "latam_miles"}],
            base_debug=parsed.get("_debug", {}),
        )

        self.assertEqual(
            debug["field_trace"]["destino"]["status"],
            STATUS_PARSER_MISS,
        )
        self.assertIn("Estados Unidos", debug["field_trace"]["destino"]["candidate_text"])

    def test_azul_missing_total_sums_two_legs_but_never_single_leg(self):
        two_leg_data = parse_azul_miles_quote(AZUL_MISSING_TOTAL_WITH_TWO_LEGS_TEXT)
        one_leg_data = parse_azul_miles_quote(AZUL_MISSING_TOTAL_WITH_ONE_LEG_TEXT)

        self.assertEqual(two_leg_data["milhas"], 15000)
        self.assertEqual(two_leg_data["taxa"], 93.02)
        self.assertEqual(one_leg_data["milhas"], 0)
        self.assertNotEqual(one_leg_data["milhas"], 7500)

    def test_azul_does_not_reconstruct_ambiguous_split_time(self):
        data = parse_azul_miles_quote(AZUL_AMBIGUOUS_TIME_TEXT)

        self.assertEqual(data["horario_volta_saida"], "10:10")
        self.assertEqual(data["horario_volta_chegada"], "")

    def test_azul_top_summary_extracts_total_miles_and_tax(self):
        data = parse_azul_miles_quote(AZUL_TOP_SUMMARY_TEXT)

        self.assertEqual(data["milhas"], 20000)
        self.assertEqual(data["taxa"], 93.02)

    def test_azul_top_summary_ignores_fidelidade_balance_and_confirms_by_legs(self):
        data = parse_azul_miles_quote(AZUL_TOP_SUMMARY_WITH_FIDELIDADE_BALANCE_TEXT)

        self.assertEqual(data["milhas"], 21840)
        self.assertNotEqual(data["milhas"], 53345)
        self.assertEqual(data["taxa"], 87.52)

        debug = build_extraction_debug(
            AZUL_TOP_SUMMARY_WITH_FIDELIDADE_BALANCE_TEXT,
            data,
            raw_texts=[
                {
                    "raw_text": AZUL_TOP_SUMMARY_WITH_FIDELIDADE_BALANCE_TEXT,
                    "source_type": "azul_miles",
                }
            ],
            base_debug=data.get("_debug", {}),
        )

        trace = debug["field_trace"]["milhas"]
        self.assertEqual(trace["status"], STATUS_FOUND)
        self.assertEqual(trace["value"], 21840)
        self.assertIn("21.840 pontos", trace["matched_text"])
        self.assertIn("saldo Fidelidade ignorado", trace["attempted_strategy"])
        self.assertIn("10.920 + 10.920", trace["attempted_strategy"])

    def test_smiles_real_layout_extracts_dates_airports_and_times(self):
        data = parse_smiles_gol_quote(SMILES_REAL_LAYOUT_TEXT)

        self.assertEqual(data["origem"], "Belo Horizonte")
        self.assertEqual(data["destino"], "Sao Paulo")
        self.assertEqual(data["data_ida"], "18/05")
        self.assertEqual(data["data_volta"], "22/05")
        self.assertEqual(data["aeroporto_origem_ida"], "CNF")
        self.assertEqual(data["aeroporto_destino_ida"], "GRU")
        self.assertEqual(data["horario_ida_saida"], "06:15")
        self.assertEqual(data["horario_ida_chegada"], "07:40")
        self.assertEqual(data["aeroporto_origem_volta"], "GRU")
        self.assertEqual(data["aeroporto_destino_volta"], "CNF")
        self.assertEqual(data["horario_volta_saida"], "13:30")
        self.assertEqual(data["horario_volta_chegada"], "14:45")
        self.assertEqual(data["milhas"], 30000)
        self.assertEqual(data["taxa"], 88.40)

    def test_smiles_return_block_extracts_compact_ocr_time_token(self):
        data = parse_smiles_gol_quote(SMILES_COMPACT_RETURN_TEXT)

        self.assertEqual(data["data_volta"], "10/03")
        self.assertEqual(data["aeroporto_origem_volta"], "IGU")
        self.assertEqual(data["aeroporto_destino_volta"], "CNF")
        self.assertEqual(data["horario_volta_saida"], "05:50")
        self.assertEqual(data["horario_volta_chegada"], "10:30")
        self.assertEqual(data["tipo_volta"], "")

    def test_diagnostic_marks_ambiguous_return_stop_type_as_partial(self):
        data = parse_smiles_gol_quote(SMILES_COMPACT_RETURN_TEXT)
        debug = build_extraction_debug(
            SMILES_COMPACT_RETURN_TEXT,
            data,
            raw_texts=[
                {
                    "raw_text": SMILES_COMPACT_RETURN_TEXT,
                    "source_type": "smiles_gol_miles",
                }
            ],
            base_debug=data.get("_debug", {}),
        )

        trace = debug["field_trace"]["tipo_volta"]
        self.assertEqual(trace["status"], STATUS_PARTIAL_OCR_CANDIDATE)
        self.assertIn("parada", trace["candidate_text"].lower())
        self.assertTrue(trace["failure_reason"])


if __name__ == "__main__":
    unittest.main()
