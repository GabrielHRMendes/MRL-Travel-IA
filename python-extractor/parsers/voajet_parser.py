import json
import re
from datetime import datetime
from html import unescape

from utils.airports import AIRPORT_TO_CITY
from utils.text import normalize_spaces, strip_accents


AIRLINE_MAP = {
    "latam airlines": "LATAM",
    "latam airlines group": "LATAM",
    "latam airlines brasil": "LATAM",
    "latam": "LATAM",
    "gol": "GOL",
    "gol linhas aereas": "GOL",
    "gol linhas aéreas": "GOL",
    "azul": "Azul",
    "azul linhas aereas": "Azul",
    "azul linhas aéreas": "Azul",
    "american": "American Airlines",
    "american airlines": "American Airlines",
}


def normalize_for_compare(value):
    value = strip_accents(value or "").lower()
    value = re.sub(r"[^a-z0-9]+", " ", value)
    return normalize_spaces(value)


def normalize_airline(value):
    comparable = normalize_for_compare(value)
    return AIRLINE_MAP.get(comparable, value or "")


def normalize_time(value):
    value = normalize_spaces(str(value or ""))
    match = re.search(r"\b(\d{1,2}):(\d{2})\b", value)
    if match:
        return f"{int(match.group(1)):02d}:{match.group(2)}"

    match = re.search(r"\b(\d{1,2})h(\d{2})\b", value, re.I)
    if match:
        return f"{int(match.group(1)):02d}:{match.group(2)}"

    match = re.search(r"\b([0-2]?\d)([0-5]\d)\b", value)
    if match:
        hour = int(match.group(1))
        if hour <= 23:
            return f"{hour:02d}:{match.group(2)}"

    return ""


def normalize_date(value):
    value = normalize_spaces(str(value or ""))
    if not value:
        return ""

    iso_match = re.search(r"\b(20\d{2})-(\d{1,2})-(\d{1,2})\b", value)
    if iso_match:
        return f"{int(iso_match.group(1)):04d}-{int(iso_match.group(2)):02d}-{int(iso_match.group(3)):02d}"

    slash_match = re.search(r"\b(\d{1,2})/(\d{1,2})/(\d{2,4})\b", value)
    if slash_match:
        day = int(slash_match.group(1))
        month = int(slash_match.group(2))
        year = int(slash_match.group(3))
        if year < 100:
            year += 2000
        return f"{year:04d}-{month:02d}-{day:02d}"

    for pattern in ("%Y-%m-%d", "%d/%m/%Y", "%d/%m/%y"):
        try:
            return datetime.strptime(value, pattern).strftime("%Y-%m-%d")
        except ValueError:
            pass

    return ""


def airport_name(code):
    return AIRPORT_TO_CITY.get((code or "").upper(), "")


def empty_flight():
    return {
        "data": "",
        "origem": "",
        "origemNome": "",
        "destino": "",
        "destinoNome": "",
        "saida": "",
        "chegada": "",
        "voo": "",
        "trechos": 1,
    }


def normalize_baggage(value):
    value = normalize_spaces(str(value or ""))
    match = re.search(r"\b(\d+)\b", value)
    count = int(match.group(1)) if match else 0
    label = "bagagem despachada" if count == 1 else "bagagens despachadas"
    return f"{count} {label}"


def deep_find_ticket_objects(value):
    found = []
    if isinstance(value, dict):
        keys = {normalize_for_compare(key) for key in value.keys()}
        if any(
            key in keys
            for key in [
                "localizador",
                "locator",
                "record locator",
                "recordlocator",
                "booking code",
                "bookingcode",
            ]
        ):
            found.append(value)
        for item in value.values():
            found.extend(deep_find_ticket_objects(item))
    elif isinstance(value, list):
        for item in value:
            found.extend(deep_find_ticket_objects(item))
    return found


def json_objects_from_html(raw_html):
    objects = []
    for match in re.finditer(
        r"<script[^>]*(?:application/json|__NEXT_DATA__)[^>]*>(.*?)</script>",
        raw_html or "",
        re.I | re.S,
    ):
        try:
            objects.append(json.loads(unescape(match.group(1)).strip()))
        except json.JSONDecodeError:
            continue

    for marker in ["window.__INITIAL_STATE__", "window.__APOLLO_STATE__", "__INITIAL_STATE__"]:
        pattern = rf"{re.escape(marker)}\s*=\s*(\{{.*?\}})\s*</script>"
        match = re.search(pattern, raw_html or "", re.I | re.S)
        if match:
            try:
                objects.append(json.loads(match.group(1)))
            except json.JSONDecodeError:
                continue
    return objects


def first_present(source, *keys):
    if not isinstance(source, dict):
        return ""
    normalized = {normalize_for_compare(key): value for key, value in source.items()}
    for key in keys:
        value = normalized.get(normalize_for_compare(key))
        if value not in (None, ""):
            return value
    return ""


def normalize_flight(source):
    flight = empty_flight()
    if not isinstance(source, dict):
        return flight

    origin = str(first_present(source, "origem", "origin", "originCode", "from", "aeroportoOrigem") or "").upper()
    destination = str(
        first_present(source, "destino", "destination", "destinationCode", "to", "aeroportoDestino") or ""
    ).upper()
    flight.update(
        {
            "data": normalize_date(first_present(source, "data", "date", "departureDate")),
            "origem": origin,
            "origemNome": str(first_present(source, "origemNome", "originName") or airport_name(origin)),
            "destino": destination,
            "destinoNome": str(first_present(source, "destinoNome", "destinationName") or airport_name(destination)),
            "saida": normalize_time(first_present(source, "saida", "departure", "departureTime")),
            "chegada": normalize_time(first_present(source, "chegada", "arrival", "arrivalTime")),
            "voo": str(first_present(source, "voo", "flight", "flightNumber", "numeroVoo") or ""),
            "trechos": int(first_present(source, "trechos", "segments", "legs") or 1),
        }
    )
    return flight


def normalize_passengers(source):
    passengers = first_present(source, "passageiros", "passengers", "travellers", "viajantes")
    if not isinstance(passengers, list):
        passengers = []
    normalized = []
    for passenger in passengers:
        if not isinstance(passenger, dict):
            continue
        name = str(first_present(passenger, "nome", "name", "passengerName") or "").strip()
        eticket = str(first_present(passenger, "eticket", "eTicket", "ticket", "ticketNumber") or "").strip()
        if name or eticket:
            normalized.append({"nome": name, "eticket": eticket})
    return normalized


def normalize_ticket_object(source, airline="", purchase_number="", last_name=""):
    if not isinstance(source, dict):
        source = {}

    outbound = first_present(source, "ida", "outbound", "outboundFlight", "departure")
    inbound = first_present(source, "volta", "return", "returnFlight", "inbound")
    baggage = first_present(source, "bagagem", "baggage", "luggage")
    baggage = baggage if isinstance(baggage, dict) else {}

    return {
        "companhia": normalize_airline(first_present(source, "companhia", "airline") or airline),
        "numeroCompra": str(first_present(source, "numeroCompra", "purchaseNumber", "orderNumber") or purchase_number),
        "localizador": str(first_present(source, "localizador", "locator", "recordLocator") or ""),
        "sobrenome": str(first_present(source, "sobrenome", "lastName") or last_name).upper(),
        "passageiros": normalize_passengers(source),
        "ida": normalize_flight(outbound if isinstance(outbound, dict) else {}),
        "volta": normalize_flight(inbound if isinstance(inbound, dict) else {}),
        "bagagem": {
            "ida": normalize_baggage(first_present(baggage, "ida", "outbound") or "0"),
            "volta": normalize_baggage(first_present(baggage, "volta", "return") or "0"),
        },
    }


def text_from_html(raw_html):
    text = re.sub(r"<script[\s\S]*?</script>", "\n", raw_html or "", flags=re.I)
    text = re.sub(r"<style[\s\S]*?</style>", "\n", text, flags=re.I)
    text = re.sub(r"<[^>]+>", "\n", text)
    text = unescape(text)
    return "\n".join(line.strip() for line in text.splitlines() if line.strip())


def parse_text_fallback(raw_html, airline="", purchase_number="", last_name=""):
    text = text_from_html(raw_html)
    lines = [normalize_spaces(line) for line in text.splitlines() if normalize_spaces(line)]
    joined = "\n".join(lines)
    ticket = normalize_ticket_object({}, airline, purchase_number, last_name)

    locator = re.search(r"(?i)\b(?:localizador|locator|record locator)\b[\s:#-]*([A-Z0-9]{5,8})", joined)
    if locator:
        ticket["localizador"] = locator.group(1).upper()

    purchase = re.search(
        r"(?i)\b(?:numero da compra|n[uú]mero da compra|compra|pedido)\b[\s:#-]*([A-Z0-9-]{6,})",
        joined,
    )
    if purchase:
        ticket["numeroCompra"] = purchase.group(1).upper()

    passenger = re.search(r"(?i)\bpassageiro(?:s)?\b[\s:#-]*([A-ZÀ-ÿ ]{5,})", joined)
    eticket = re.search(r"(?i)\b(?:e-ticket|eticket|ticket)\b[\s:#-]*(\d{8,})", joined)
    if passenger or eticket:
        ticket["passageiros"] = [
            {
                "nome": normalize_spaces(passenger.group(1)).upper() if passenger else "",
                "eticket": eticket.group(1) if eticket else "",
            }
        ]

    flight_pattern = re.compile(
        r"\b([A-Z]{3})\b.*?(\d{1,2}:?\d{2}|\d{1,2}h\d{2}).*?\b([A-Z]{3})\b.*?(\d{1,2}:?\d{2}|\d{1,2}h\d{2})",
        re.S,
    )
    flights = []
    for line in lines:
        for match in flight_pattern.findall(line):
            if match[0].upper() in AIRPORT_TO_CITY and match[2].upper() in AIRPORT_TO_CITY:
                flights.append(match)
    if not flights:
        flights = [
            match
            for match in flight_pattern.findall(joined)
            if match[0].upper() in AIRPORT_TO_CITY and match[2].upper() in AIRPORT_TO_CITY
        ]
    dates = re.findall(r"\b(?:20\d{2}-\d{1,2}-\d{1,2}|\d{1,2}/\d{1,2}/\d{2,4})\b", joined)
    flight_numbers = re.findall(r"(?i)\bvoo\b\D*(\d{2,5})", joined)
    for index, match in enumerate(flights[:2]):
        target = "ida" if index == 0 else "volta"
        origin, departure, destination, arrival = match
        ticket[target] = {
            "data": normalize_date(dates[index] if index < len(dates) else ""),
            "origem": origin,
            "origemNome": airport_name(origin),
            "destino": destination,
            "destinoNome": airport_name(destination),
            "saida": normalize_time(departure),
            "chegada": normalize_time(arrival),
            "voo": flight_numbers[index] if index < len(flight_numbers) else "",
            "trechos": 1,
        }
    return ticket


def parse_voajet_response(raw_html: str, airline: str = "", purchase_number: str = "", last_name: str = "") -> dict:
    """Extract and normalize ticket data from Voajet HTML/JSON."""
    for json_object in json_objects_from_html(raw_html):
        ticket_objects = deep_find_ticket_objects(json_object)
        for ticket_object in ticket_objects:
            parsed = normalize_ticket_object(ticket_object, airline, purchase_number, last_name)
            if parsed.get("localizador") or parsed.get("passageiros") or parsed["ida"].get("origem"):
                return parsed

    return parse_text_fallback(raw_html, airline, purchase_number, last_name)
