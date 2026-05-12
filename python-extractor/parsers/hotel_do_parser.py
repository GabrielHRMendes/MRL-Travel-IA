import re

from parsers.budget_parser import parse_budget_text


def _extract_passenger_count(value: str) -> int:
    match = re.search(r"(\d+)", value or "")
    return int(match.group(1)) if match else 0


def parse_hotel_do_text(text: str):
    budget = parse_budget_text(text, "ORÇAMENTO")
    airline = budget.get("airline", "")
    outbound_flight = budget.get("outboundFlight", {})
    return_flight = budget.get("returnFlight", {})

    return {
        "destino": budget.get("destination", ""),
        "periodo": budget.get("period", ""),
        "quantidade_passageiros": _extract_passenger_count(
            budget.get("passengers", "")
        ),
        "airline": airline,
        "airline_ida": outbound_flight.get("airline", "") or airline,
        "data_ida": outbound_flight.get("date", ""),
        "origem_ida": outbound_flight.get("origin", ""),
        "horario_saida_ida": outbound_flight.get("originTime", ""),
        "destino_ida": outbound_flight.get("destination", ""),
        "horario_chegada_ida": outbound_flight.get("destinationTime", ""),
        "tipo_voo_ida": outbound_flight.get("stops", ""),
        "airline_volta": return_flight.get("airline", "") or airline,
        "data_volta": return_flight.get("date", ""),
        "origem_volta": return_flight.get("origin", ""),
        "horario_saida_volta": return_flight.get("originTime", ""),
        "destino_volta": return_flight.get("destination", ""),
        "horario_chegada_volta": return_flight.get("destinationTime", ""),
        "tipo_voo_volta": return_flight.get("stops", ""),
        "hotel": budget.get("hotel", ""),
        "alimentacao": budget.get("mealPlan", ""),
        "quarto": budget.get("room", ""),
        "translado_incluso": budget.get("transferIncluded", False),
        "valor_total": budget.get("totalPrice", ""),
        "parcelas": 10,
    }
