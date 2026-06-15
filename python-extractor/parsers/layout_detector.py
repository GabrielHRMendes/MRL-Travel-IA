import re

from utils.text import normalize_spaces, strip_accents


LAYOUT_SCORES = {
    "azul_miles": [
        ("azul fidelidade", 4),
        ("informar viajantes", 3),
        ("trocar esse voo", 3),
        ("saldo azul fidelidade", 4),
        ("pontos r", 3),
        ("sera de", 1),
    ],
    "latam_miles": [
        ("combine suas milhas dinheiro", 4),
        ("latam airlines brasil", 4),
        ("selecione a opcao que preferir para pagar sua passagem", 5),
        ("milhas brl", 3),
        ("operado pela latam", 3),
    ],
    "smiles_gol_miles": [
        ("passagem de ida", 4),
        ("passagem de volta", 3),
        ("taxas da viagem", 4),
        ("resumo do pedido", 5),
        ("gol linhas aereas", 4),
        ("smiles money", 3),
        ("smiles", 2),
    ],
    "azul_viagens_budget": [
        ("pacote voo hotel", 5),
        ("preco total da reserva", 4),
        ("taxa de embarque e ou imposto", 3),
        ("preco final", 3),
        ("codigo promocional", 3),
    ],
    "azul_viagens_pre_coupon": [
        ("voo hotel", 5),
        ("data de entrada", 4),
        ("data de saida", 4),
        ("encargos", 3),
        ("taxa de embarque e ou imposto", 4),
        ("preco total da reserva", 3),
    ],
    "hotel_do": [
        ("check in", 3),
        ("check out", 3),
        ("tarifa publica", 3),
        ("traslado", 2),
        ("transfer", 2),
        ("hotel", 1),
        ("total", 1),
    ],
}


def normalize_for_layout(value):
    value = strip_accents(value or "").lower()
    value = re.sub(r"[^a-z0-9]+", " ", value)
    return normalize_spaces(value)


def score_layout(text, layout):
    normalized = normalize_for_layout(text)
    score = 0
    signals = []

    for keyword, weight in LAYOUT_SCORES.get(layout, []):
        if keyword in normalized:
            score += weight
            signals.append(keyword)

    return score, signals


def detect_layout(text):
    scores = {
        layout: score_layout(text, layout)
        for layout in LAYOUT_SCORES
    }
    best_layout, (best_score, signals) = max(
        scores.items(),
        key=lambda item: item[1][0],
    )

    if best_score <= 0:
        return {
            "layout": "unknown",
            "score": 0,
            "signals": [],
            "scores": {layout: score for layout, (score, _signals) in scores.items()},
        }

    return {
        "layout": best_layout,
        "score": best_score,
        "signals": signals,
        "scores": {layout: score for layout, (score, _signals) in scores.items()},
    }


def source_type_from_layout(layout):
    return {
        "azul_miles": "azul_miles",
        "latam_miles": "latam_miles",
        "smiles_gol_miles": "smiles_gol_miles",
        "azul_viagens_budget": "azul_viagens_package",
        "azul_viagens_pre_coupon": "azul_viagens_pre_coupon",
        "hotel_do": "hotel_do_mixed",
    }.get(layout or "", "unknown")
