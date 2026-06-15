import unittest

from parsers.layout import build_points_promotion_semantic_dom
from parsers.promocoes_pontos_parser import parse_promocoes_pontos_text


def assert_rule(test_case, rules, points, description):
    normalized_description = description.lower()
    test_case.assertTrue(
        any(
            rule["pontuacao"] == points
            and normalized_description in rule["descricao"].lower()
            for rule in rules
        ),
        f"Regra {points} / {description} nao encontrada em {rules}",
    )


class PromocoesPontosParserTest(unittest.TestCase):
    def test_livelo_casas_bahia_standard_template(self):
        text = """Livelo & Casas Bahia
Até 7 pontos por real gasto
Promoção válida até 16/04/2025
7 pontos Clube Livelo
6 pontos demais clientes
1 ponto marketplace e gift card
Válido apenas para produtos vendidos e entregues pela Casas Bahia
Pagamentos aceitos: cartão, Pix e boleto
Esvazie o carrinho antes da compra
Grave o processo da compra
Confira o regulamento"""

        data = parse_promocoes_pontos_text(text)

        self.assertEqual(data["programa"], "Livelo")
        self.assertEqual(data["parceiro"], "Casas Bahia")
        self.assertEqual(data["pontuacao_maxima"], "7")
        self.assertTrue(data["usar_ate"])
        self.assertEqual(data["data_limite"], "16/04/2025")
        self.assertEqual(data["pontuacao_clube"], "7")
        self.assertEqual(data["nome_clube"], "Clube Livelo")
        self.assertEqual(data["pontuacao_demais_clientes"], "6")
        self.assertEqual(data["pontuacao_categoria_especifica"], "1")
        self.assertEqual(data["categoria_especifica"], "Marketplace e gift card")
        self.assertTrue(data["valido_vendidos_entregues_parceiro"])
        self.assertEqual(data["formas_pagamento"], "cartão, Pix e boleto")
        self.assertEqual(data["template_mode"], "standard")

    def test_esfera_magalu_standard_template(self):
        text = """Esfera + Magazine Luiza
Até 10 pontos por real
Válida até 22/05/2026
10 pontos Clube Esfera
8 pontos para demais clientes
Produtos vendidos e entregues pelo Magazine Luiza
Regulamento obrigatório"""

        data = parse_promocoes_pontos_text(text)

        self.assertEqual(data["programa"], "Esfera")
        self.assertEqual(data["parceiro"], "Magazine Luiza")
        self.assertEqual(data["pontuacao_maxima"], "10")
        self.assertEqual(data["data_limite"], "22/05/2026")
        self.assertEqual(data["pontuacao_clube"], "10")
        self.assertEqual(data["pontuacao_demais_clientes"], "8")
        self.assertEqual(data["template_mode"], "standard")

    def test_simple_promotion_template(self):
        text = """Smiles & Amazon
5 pontos por real gasto
Promoção válida até 10/06/2026
Confira o regulamento"""

        data = parse_promocoes_pontos_text(text)

        self.assertEqual(data["programa"], "Smiles")
        self.assertEqual(data["parceiro"], "Amazon")
        self.assertEqual(data["pontuacao_maxima"], "5")
        self.assertFalse(data["usar_ate"])
        self.assertEqual(data["template_mode"], "simple")

    def test_real_livelo_natura_coupon_period_and_multiple_bonus_rules(self):
        raw_text = """Livelo
Home > Juntar Pontos > Natura

15 pontos por R$ 1

Ganhe 15 pontos a cada real gasto, exclusivo para
primeira compra e 4 pontos demais clientes.
Utilize o cupom LIVELO, Campanha válida de 13 a
15/05/2026. Consulte o regulamento.

Regra
Use o cupom LIVELO e faça suas compras.

Prazo
Os pontos serão creditados em até 30 corridos da entrega do produto."""

        data = parse_promocoes_pontos_text(raw_text)

        self.assertEqual(data["programa"], "Livelo")
        self.assertEqual(data["parceiro"], "Natura")
        self.assertEqual(data["pontuacao_maxima"], "15")
        self.assertFalse(data["usar_ate"])
        self.assertTrue(data["cupom_obrigatorio"])
        self.assertEqual(data["cupom"], "LIVELO")
        self.assertEqual(data["data_inicio"], "13/05/2026")
        self.assertEqual(data["data_fim"], "15/05/2026")
        self.assertEqual(
            data["prazo_credito"],
            "Até 30 dias corridos da entrega do produto",
        )
        assert_rule(self, data["regras_pontuacao"], "15", "Primeira compra")
        assert_rule(self, data["regras_pontuacao"], "4", "Demais clientes")

        debug = data["_debug"]["field_trace"]
        self.assertEqual(debug["programa"]["source_label"], "OCR")
        self.assertIn("Breadcrumb Home > Juntar Pontos > Natura", debug["parceiro"]["attempted_strategy"])
        self.assertIn("cupom LIVELO", debug["cupom"]["matched_text"])

    def test_real_livelo_sephora_single_date_coupon_and_deadline(self):
        raw_text = """LIVELO

SEPHORA

Até 15 pontos por R$ 1

Ganhe 15 pontos a cada real gasto, exclusivo para
primeira compra e 4 pontos demais clientes. Utilize o
cupom LIVELO, Campanha válida em 15/05/2026.
Consulte o regulamento.

Regra
Use o cupom LIVELO e faça suas compras.

Prazo
Os pontos serão creditados em até 60 dias após a entrega do produto."""

        data = parse_promocoes_pontos_text(raw_text)

        self.assertEqual(data["programa"], "Livelo")
        self.assertEqual(data["parceiro"], "Sephora")
        self.assertEqual(data["pontuacao_maxima"], "15")
        self.assertEqual(data["pontuacao_principal"], "15")
        self.assertTrue(data["usar_ate"])
        self.assertTrue(data["cupom_obrigatorio"])
        self.assertEqual(data["cupom"], "LIVELO")
        self.assertNotEqual(data["cupom"], "NO")
        self.assertEqual(data["validade_tipo"], "single_date")
        self.assertEqual(data["data_inicio"], "15/05/2026")
        self.assertEqual(data["data_fim"], "15/05/2026")
        self.assertIn("60 dias", data["prazo_credito"])
        self.assertEqual(
            data["prazo_credito"],
            "Até 60 dias após a entrega do produto",
        )
        assert_rule(self, data["regras_pontuacao"], "15", "Primeira compra")
        assert_rule(self, data["regras_pontuacao"], "4", "Demais clientes")
        self.assertIn(
            {"pontuacao": "15", "publico": "Primeira compra"},
            data["pontuacao_secundaria"],
        )

        debug = data["_debug"]["field_trace"]
        self.assertEqual(debug["parceiro"]["status"], "found")
        self.assertEqual(debug["parceiro"]["value"], "Sephora")
        self.assertEqual(debug["parceiro"]["matched_text"], "SEPHORA")
        self.assertIn("Nome de parceiro reconhecido", debug["parceiro"]["attempted_strategy"])
        self.assertEqual(debug["cupom_obrigatorio"]["value"], True)
        self.assertEqual(debug["cupom"]["value"], "LIVELO")
        self.assertEqual(debug["data_inicio"]["value"], "15/05/2026")
        self.assertIn("Validade em data única", debug["data_inicio"]["attempted_strategy"])

    def test_points_promotion_semantic_dom_builds_campaign_blocks(self):
        raw_text = """Livelo
Sephora
Até 15 pontos por R$ 1
Use o cupom LIVELO
Campanha válida em 15/05/2026
Os pontos serão creditados em até 60 dias após entrega
Confira o regulamento"""

        dom = build_points_promotion_semantic_dom(raw_text)
        blocks = {block.role: block for block in dom.blocks}

        self.assertEqual(dom.source_type, "promotion_points")
        self.assertIn("headline_block", blocks)
        self.assertIn("points_offer_block", blocks)
        self.assertIn("coupon_block", blocks)
        self.assertIn("validity_block", blocks)
        self.assertIn("rules_block", blocks)
        self.assertEqual(blocks["headline_block"].fields["program"], "Livelo")
        self.assertEqual(blocks["headline_block"].fields["partner"], "Sephora")
        self.assertTrue(blocks["coupon_block"].fields["couponRequired"])
        self.assertEqual(blocks["coupon_block"].fields["coupon"], "LIVELO")
        self.assertEqual(blocks["validity_block"].fields["endDate"], "15/05/2026")

        data = parse_promocoes_pontos_text(raw_text)

        semantic_debug = data["_debug"]["semanticDom"]
        self.assertEqual(semantic_debug["sourceType"], "promotion_points")
        self.assertIn("coupon_block", semantic_debug["blocksBuilt"])
        self.assertIn("points_offer_block", semantic_debug["blocksBuilt"])


if __name__ == "__main__":
    unittest.main()
