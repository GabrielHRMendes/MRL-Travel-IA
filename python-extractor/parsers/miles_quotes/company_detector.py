from parsers.miles_quotes.common import normalize_airline_mode, normalize_for_compare
from parsers.layout_detector import detect_layout


def detect_airline(text):
    layout = detect_layout(text).get("layout")

    if layout == "latam_miles":
        return "LATAM"
    if layout == "azul_miles":
        return "AZUL"
    if layout == "smiles_gol_miles":
        return "SMILES_GOL"

    normalized = normalize_for_compare(text)
    scores = {"LATAM": 0, "AZUL": 0, "SMILES_GOL": 0}

    for keyword in [
        "latam",
        "latam airlines brasil",
        "operado pela latam",
        "combine suas milhas dinheiro para pagar",
        "preco por passageiro",
        "milhas brl",
    ]:
        if keyword in normalized:
            scores["LATAM"] += 2

    for keyword in [
        "azul fidelidade",
        "trocar esse voo",
        "alterar tarifa",
        "saldo azul",
        "saldo azul fidelidade",
        "pontos r",
        "informar viajantes",
        "informar viajante",
    ]:
        if keyword in normalized:
            scores["AZUL"] += 2

    if "azul" in normalized:
        scores["AZUL"] += 1

    for keyword in [
        "smiles",
        "gol linhas aereas",
        "passagem de ida",
        "passagem de volta",
        "taxas da viagem",
        "resumo do pedido",
        "taxa de embarque",
    ]:
        if keyword in normalized:
            scores["SMILES_GOL"] += 2

    best_airline, best_score = max(scores.items(), key=lambda item: item[1])
    return best_airline if best_score > 0 else ""


def detect_travel_miles_source_type(text):
    airline = detect_airline(text)

    if airline == "LATAM":
        return "latam_miles"

    if airline == "AZUL":
        return "azul_miles"

    if airline == "SMILES_GOL":
        return "smiles_gol_miles"

    return "unknown_miles"


__all__ = ["detect_airline", "detect_travel_miles_source_type", "normalize_airline_mode"]
