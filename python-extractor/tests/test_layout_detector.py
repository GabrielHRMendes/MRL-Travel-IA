import unittest

from parsers.layout_detector import detect_layout, source_type_from_layout


class LayoutDetectorTest(unittest.TestCase):
    def test_detects_miles_and_budget_layouts(self):
        cases = [
            (
                "Azul Fidelidade Informar viajantes Trocar esse voo pontos + R$",
                "azul_miles",
            ),
            (
                "LATAM Airlines Brasil Selecione a opcao que preferir para pagar sua passagem milhas + BRL",
                "latam_miles",
            ),
            (
                "Smiles Passagem de ida Taxas da viagem Resumo do pedido GOL Linhas Aereas",
                "smiles_gol_miles",
            ),
            (
                "Pacote Voo + Hotel Preco total da reserva Taxa de embarque e/ou imposto Preco final",
                "azul_viagens_budget",
            ),
            (
                "Voo + Hotel Data de entrada Data de saida Encargos Taxa de embarque e/ou imposto Preco total da reserva",
                "azul_viagens_pre_coupon",
            ),
            (
                "Check in Check out TOTAL Traslado Hotel Tarifa Publica",
                "hotel_do",
            ),
        ]

        for text, expected_layout in cases:
            with self.subTest(expected_layout=expected_layout):
                detected = detect_layout(text)
                self.assertEqual(detected["layout"], expected_layout)
                self.assertGreater(detected["score"], 0)
                self.assertNotEqual(source_type_from_layout(expected_layout), "unknown")

    def test_unknown_when_no_layout_signals_exist(self):
        self.assertEqual(detect_layout("texto solto sem sinais")["layout"], "unknown")


if __name__ == "__main__":
    unittest.main()
