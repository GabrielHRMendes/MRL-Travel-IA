import ipaddress
import os
import re
import socket
from html import unescape
from html.parser import HTMLParser
from urllib.parse import urlparse

from utils.airports import AIRPORT_TO_CITY
from utils.text import normalize_spaces, strip_accents


DEFAULT_ALLOWED_DOMAINS = [
    "agencia.iddas.com.br",
    "iddas.com.br",
    "www.iddas.com.br",
    "voajet.com.br",
    "www.voajet.com.br",
]


class IddasUrlError(ValueError):
    pass


class VisibleHtmlParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.skip_depth = 0
        self.lines = []
        self.links = []
        self.title_parts = []
        self._in_title = False

    def handle_starttag(self, tag, attrs):
        attrs_dict = dict(attrs or [])
        if tag in {"script", "style", "noscript"}:
            self.skip_depth += 1
        if tag == "title":
            self._in_title = True
        if tag == "a" and attrs_dict.get("href"):
            self.links.append(attrs_dict["href"])
        if tag == "img":
            alt = attrs_dict.get("alt", "")
            if alt:
                self.lines.append(alt)
            src = attrs_dict.get("src", "")
            if src and not src.startswith("data:"):
                self.lines.append(src)

    def handle_endtag(self, tag):
        if tag in {"script", "style", "noscript"} and self.skip_depth:
            self.skip_depth -= 1
        if tag == "title":
            self._in_title = False

    def handle_data(self, data):
        if self.skip_depth:
            return

        text = normalize_spaces(unescape(data or ""))
        if not text:
            return
        if self._in_title:
            self.title_parts.append(text)
        self.lines.append(text)


def normalize_for_compare(value):
    return normalize_spaces(re.sub(r"[^a-z0-9]+", " ", strip_accents(value or "").lower()))


def allowed_domains():
    configured = os.getenv("IDDAS_ALLOWED_DOMAINS", "")
    domains = [item.strip().lower() for item in configured.split(",") if item.strip()]
    return domains or DEFAULT_ALLOWED_DOMAINS


def host_matches(host, domain):
    host = (host or "").lower()
    domain = (domain or "").lower()
    return host == domain or host.endswith(f".{domain}")


def assert_public_host(host):
    try:
        ip = ipaddress.ip_address(host)
        if ip.is_private or ip.is_loopback or ip.is_link_local or ip.is_multicast or ip.is_reserved:
            raise IddasUrlError("Domínio não permitido para importação IDDAS.")
        return
    except ValueError:
        pass

    try:
        addresses = {item[4][0] for item in socket.getaddrinfo(host, None)}
    except socket.gaierror:
        addresses = set()

    for address in addresses:
        try:
            ip = ipaddress.ip_address(address)
        except ValueError:
            continue
        if ip.is_private or ip.is_loopback or ip.is_link_local or ip.is_multicast or ip.is_reserved:
            raise IddasUrlError("Domínio não permitido para importação IDDAS.")


def validate_iddas_url(url):
    parsed = urlparse((url or "").strip())
    host = (parsed.hostname or "").lower()

    if parsed.scheme not in {"http", "https"} or not host:
        raise IddasUrlError("Informe uma URL http/https válida.")
    if parsed.scheme != "https":
        raise IddasUrlError("Use um link HTTPS da reserva IDDAS.")
    if not any(host_matches(host, domain) for domain in allowed_domains()):
        raise IddasUrlError("Domínio não permitido para importação IDDAS.")

    assert_public_host(host)
    return parsed.geturl()


def parse_visible_html(raw_html):
    parser = VisibleHtmlParser()
    parser.feed(raw_html or "")
    lines = [line for line in (normalize_spaces(item) for item in parser.lines) if line]
    return {
        "title": normalize_spaces(" ".join(parser.title_parts)),
        "lines": lines,
        "links": parser.links,
        "visibleText": "\n".join(lines),
    }


def normalize_airline(value):
    comparable = normalize_for_compare(value)
    if "latam" in comparable:
        return "LATAM"
    if "gol" in comparable:
        return "GOL"
    if "azul" in comparable:
        return "Azul"
    if "american" in comparable:
        return "American Airlines"
    return normalize_spaces(value or "")


def normalize_time(value):
    value = normalize_spaces(value or "")
    hour_only = re.fullmatch(r"([0-2]?\d)\s*[hH]", value)
    if hour_only:
        hour = int(hour_only.group(1))
        if hour <= 23:
            return f"{hour:02d}:00"
    match = re.search(r"\b([0-2]?\d)[:hH]?([0-5]\d)\b", value)
    if not match:
        return ""
    hour = int(match.group(1))
    if hour > 23:
        return ""
    return f"{hour:02d}:{match.group(2)}"


def normalize_stops(value):
    comparable = normalize_for_compare(value)
    if "direto" in comparable or "sem escala" in comparable:
        return "DIRETO"
    match = re.search(r"\b(\d+)\s*(escala|escalas|parada|paradas)\b", comparable)
    if match:
        number = int(match.group(1))
        word = match.group(2)
        if word.startswith("escala"):
            return f"{number} {'ESCALA' if number == 1 else 'ESCALAS'}"
        return f"{number} {'PARADA' if number == 1 else 'PARADAS'}"
    if any(token in comparable for token in ["escala", "parada", "conexao", "conexao"]):
        return "COM PARADA"
    return ""


def split_city_airport(value):
    match = re.search(r"(.+?)\s*\(([A-Z]{3})\)", value or "")
    if not match:
        code = (value or "").strip().upper()
        if code in AIRPORT_TO_CITY:
            return AIRPORT_TO_CITY.get(code, ""), code
        return normalize_spaces(value or ""), ""
    return normalize_spaces(match.group(1)), match.group(2).upper()


def normalize_cpf(value):
    digits = re.sub(r"\D", "", value or "")
    if len(digits) != 11:
        return value or ""
    return f"{digits[:3]}.{digits[3:6]}.{digits[6:9]}-{digits[9:]}"


def format_passenger_label(adults, children, infants):
    parts = []
    if adults:
        parts.append(f"{adults} {'adulto' if adults == 1 else 'adultos'}")
    if children:
        parts.append(f"{children} {'criança' if children == 1 else 'crianças'}")
    if infants:
        parts.append(f"{infants} {'bebê' if infants == 1 else 'bebês'}")
    if not parts:
        return ""
    if len(parts) == 1:
        return parts[0]
    if len(parts) == 2:
        return " e ".join(parts)
    return f"{', '.join(parts[:-1])} e {parts[-1]}"


def passenger_counts_from_text(text):
    comparable = normalize_for_compare(text)
    adults = children = infants = 0
    match = re.search(r"(\d+)\s*adult", comparable)
    if match:
        adults = int(match.group(1))
    match = re.search(r"(\d+)\s*crianc", comparable)
    if match:
        children = int(match.group(1))
    match = re.search(r"(\d+)\s*beb", comparable)
    if match:
        infants = int(match.group(1))
    return adults, children, infants


def _extract_passengers_legacy(lines):
    main_name = ""
    passengers = []
    adults = children = infants = 0

    for index, line in enumerate(lines):
        if normalize_for_compare(line) == "cliente" and index + 1 < len(lines):
            main_name = lines[index + 1]
        if "passageiros" in normalize_for_compare(line):
            adults, children, infants = passenger_counts_from_text(line)

    for index, line in enumerate(lines):
        merged = line
        if "cpf" not in normalize_for_compare(merged) and index + 1 < len(lines):
            merged = normalize_spaces(f"{line} {lines[index + 1]}")
        if "cpf" not in normalize_for_compare(merged):
            continue

        match = re.search(
            r"(?P<name>[A-ZÀ-ÿ][A-ZÀ-ÿ'´`^~ .-]+?),\s*(?P<birth>\d{2}/\d{2}/\d{4}),\s*CPF\s*(?P<cpf>[\d.\-]+),\s*(?P<phone>\(?\d{2}\)?\s*\d{4,5}-?\d{4}),\s*(?P<email>[\w.+-]+@[\w.-]+\.\w+)",
            merged,
            re.I,
        )
        if match:
            passengers.append(
                {
                    "name": normalize_spaces(match.group("name")),
                    "birthDate": match.group("birth"),
                    "cpf": normalize_cpf(match.group("cpf")),
                    "phone": normalize_spaces(match.group("phone")),
                    "email": match.group("email"),
                    "type": "adult",
                }
            )

    if passengers and not main_name:
        main_name = passengers[0]["name"]
    if not adults and not children and not infants and passengers:
        adults = len(passengers)

    return main_name, passengers, adults, children, infants


def parse_passenger_text(value):
    match = re.search(
        r"(?P<name>[^,\n]{2,}?),\s*(?P<birth>\d{2}/\d{2}/\d{4}),\s*CPF\s*(?P<cpf>[\d.\-]+)(?:,?\s*(?P<phone>\(?\d{2,3}\)?\s*\d{4,5}-?\d{4}))?,?\s*(?P<email>[\w.+-]+@[\w.-]+\.\w+)?",
        value,
        re.I,
    )
    if not match:
        return None
    return {
        "name": normalize_spaces(match.group("name")),
        "birthDate": match.group("birth") or "",
        "cpf": normalize_cpf(match.group("cpf") or ""),
        "phone": normalize_spaces(match.group("phone") or ""),
        "email": match.group("email") or "",
        "type": "adult",
    }


def extract_passengers(lines):
    main_name = ""
    passengers = []
    adults = children = infants = 0
    seen = set()
    passenger_block_found = False
    regex_matches = 0
    fallback_used = False

    for index, line in enumerate(lines):
        if normalize_for_compare(line) == "cliente" and index + 1 < len(lines):
            main_name = lines[index + 1]
        if "passageiros" in normalize_for_compare(line):
            passenger_block_found = True
            adults, children, infants = passenger_counts_from_text(line)

    for index, line in enumerate(lines):
        candidates = [
            line,
            normalize_spaces(f"{line} {lines[index + 1]}") if index + 1 < len(lines) else "",
            normalize_spaces(f"{lines[index - 1]} {line}") if index > 0 else "",
        ]
        for candidate in candidates:
            if "cpf" not in normalize_for_compare(candidate):
                continue
            passenger = parse_passenger_text(candidate)
            if not passenger:
                continue
            regex_matches += 1
            key = passenger["cpf"] or normalize_for_compare(passenger["name"])
            if key in seen:
                continue
            seen.add(key)
            passengers.append(passenger)

    if passengers and not main_name:
        main_name = passengers[0]["name"]
    if not passengers and main_name:
        for index, line in enumerate(lines):
            if normalize_for_compare(line) != normalize_for_compare(main_name):
                continue
            nearby = normalize_spaces(" ".join(lines[index : index + 4]))
            passenger = parse_passenger_text(nearby)
            if passenger:
                passengers.append(passenger)
                fallback_used = True
                break
    if not adults and not children and not infants and passengers:
        adults = len(passengers)

    debug = {
        "passengerBlockFound": passenger_block_found,
        "passengersExpectedCount": adults + children + infants,
        "passengerCardsFound": len(passengers),
        "passengerRegexMatches": regex_matches,
        "passengersExtractedCount": len(passengers),
        "passengerEmailMissingCount": sum(1 for passenger in passengers if not passenger.get("email")),
        "fallbackMainPassengerUsed": fallback_used,
        "passengersCountMismatch": bool((adults + children + infants) and len(passengers) != adults + children + infants),
    }
    return main_name, passengers, adults, children, infants, debug


def airline_from_context(lines, start_index, links):
    window = " ".join(lines[start_index : start_index + 12])
    for value in [window, *links]:
        airline = normalize_airline(value)
        if airline in {"GOL", "LATAM", "Azul", "American Airlines"}:
            return airline
    return ""


def is_flight_label(line):
    comparable = normalize_for_compare(line)
    return comparable in {
        "voo de ida",
        "voo de volta",
        "itinerario de ida",
        "itinerario de volta",
        "ida",
        "volta",
    }


def direction_from_label(line):
    comparable = normalize_for_compare(line)
    return "volta" if "volta" in comparable else "ida"


def is_section_boundary(line):
    comparable = normalize_for_compare(line)
    return comparable in {"hospedagem", "servicos adicionais", "servicos", "valor final", "cliente"}


def flight_blocks_from_lines(lines):
    blocks = []
    for index, line in enumerate(lines):
        if not is_flight_label(line):
            continue
        end = len(lines)
        for cursor in range(index + 1, len(lines)):
            if is_flight_label(lines[cursor]) or is_section_boundary(lines[cursor]):
                end = cursor
                break
        blocks.append(
            {
                "label": line,
                "direction": direction_from_label(line),
                "start": index,
                "lines": lines[index:end],
            }
        )
    return blocks


def find_airline_in_block(block_lines, context_lines, start_index, links):
    for value in block_lines:
        airline = normalize_airline(value)
        if airline in {"GOL", "LATAM", "Azul", "American Airlines"}:
            return airline
    return airline_from_context(context_lines, start_index, links)


def find_flight_number(block_lines):
    for line in block_lines:
        if re.search(r"\b(?:voo\s*)?(?:direto\s*)?\d{2,5}\b", line, re.I):
            match = re.search(r"\b(\d{2,5})\b", line)
            if match and not re.fullmatch(r"\d{2}/\d{2}/\d{4}", line):
                return match.group(1)
    for line in block_lines:
        match = re.search(r"\b(?:GOL|LATAM|Azul|American Airlines)\s+(\d{2,5})\b", line, re.I)
        if match:
            return match.group(1)
    return ""


def parse_flight_block(block, lines, links):
    block_lines = block["lines"]
    locator = next((item for item in block_lines if re.fullmatch(r"[A-Z0-9]{5,8}", item)), "")
    dates = [item for item in block_lines if re.fullmatch(r"\d{2}/\d{2}/\d{4}", item)]
    stops_line = next((item for item in block_lines if normalize_stops(item)), "")
    airline = find_airline_in_block(block_lines, lines, block["start"], links)
    flight_number = find_flight_number(block_lines)

    airport_indexes = [
        block_index
        for block_index, item in enumerate(block_lines)
        if re.search(r"\([A-Z]{3}\)", item)
    ]
    if len(airport_indexes) >= 2:
        airports = [split_city_airport(block_lines[block_index]) for block_index in airport_indexes[:2]]
        departure_time = normalize_time(block_lines[airport_indexes[0] - 1]) if airport_indexes[0] > 0 else ""
        arrival_time = normalize_time(block_lines[airport_indexes[1] - 1]) if airport_indexes[1] > 0 else ""
    else:
        iata_indexes = [
            block_index
            for block_index, item in enumerate(block_lines)
            if re.fullmatch(r"[A-Z]{3}", item.strip())
        ]
        airports = [(AIRPORT_TO_CITY.get(block_lines[block_index].strip(), ""), block_lines[block_index].strip()) for block_index in iata_indexes[:2]]
        departure_time = ""
        arrival_time = ""
        if len(iata_indexes) >= 2:
            origin_index, destination_index = iata_indexes[:2]
            for candidate in block_lines[origin_index + 1 : destination_index]:
                if normalize_time(candidate):
                    departure_time = normalize_time(candidate)
                    break
            for candidate in block_lines[destination_index + 1 :]:
                if normalize_time(candidate):
                    arrival_time = normalize_time(candidate)
                    break

    if len(airports) < 2 or not departure_time or not arrival_time:
        return None

    origin_city, origin = airports[0]
    destination_city, destination = airports[1]
    return {
        "direction": block["direction"],
        "airline": airline,
        "flightNumber": flight_number,
        "origin": origin,
        "originCity": origin_city,
        "destination": destination,
        "destinationCity": destination_city,
        "departureDate": dates[0] if dates else "",
        "departureTime": departure_time,
        "arrivalDate": dates[1] if len(dates) > 1 else (dates[0] if dates else ""),
        "arrivalTime": arrival_time,
        "stops": normalize_stops(stops_line),
        "locator": locator,
    }


def parse_flight_block_with_reason(block, lines, links):
    flight = parse_flight_block(block, lines, links)
    if flight:
        return flight, ""

    block_lines = block.get("lines", [])
    airports_with_city = [item for item in block_lines if re.search(r"\([A-Z]{3}\)", item)]
    plain_iatas = [item for item in block_lines if re.fullmatch(r"[A-Z]{3}", item.strip())]
    times = [normalize_time(item) for item in block_lines if normalize_time(item)]
    dates = [item for item in block_lines if re.fullmatch(r"\d{2}/\d{2}/\d{4}", item)]

    if len(airports_with_city) < 2 and len(plain_iatas) < 2:
        return None, "missing_origin_or_destination"
    if len(times) < 2:
        return None, "missing_departure_or_arrival_time"
    if not dates:
        return None, "missing_departure_date"
    return None, "invalid_flight_candidate"


def dedupe_flights(flights):
    deduped = []
    seen = set()
    for flight in flights:
        key = (
            flight.get("airline"),
            flight.get("flightNumber"),
            flight.get("origin"),
            flight.get("destination"),
            flight.get("departureDate"),
            flight.get("departureTime"),
        )
        if key in seen:
            continue
        seen.add(key)
        deduped.append(flight)
    return deduped


def extract_flights_with_debug(lines, links):
    flights = []
    discarded = []
    blocks = flight_blocks_from_lines(lines)

    for block in blocks:
        flight, reason = parse_flight_block_with_reason(block, lines, links)
        if flight:
            flights.append(flight)
        else:
            discarded.append(
                {
                    "direction": block.get("direction", ""),
                    "reason": reason,
                    "rawText": "\n".join(block.get("lines", []))[:1000],
                }
            )

    if len(flights) == 2:
        explicit = {flight.get("direction") for flight in flights}
        if explicit == {"ida"}:
            flights[1]["direction"] = "volta"
        elif explicit == {"volta"}:
            flights[0]["direction"] = "ida"

    deduped = []
    seen = set()
    for flight in flights:
        key = (
            flight.get("airline"),
            flight.get("flightNumber"),
            flight.get("origin"),
            flight.get("destination"),
            flight.get("departureDate"),
            flight.get("departureTime"),
        )
        if key in seen:
            discarded.append(
                {
                    "direction": flight.get("direction", ""),
                    "reason": "duplicate_flight_candidate",
                    "rawText": f"{flight.get('origin', '')} {flight.get('departureTime', '')} -> {flight.get('destination', '')} {flight.get('arrivalTime', '')}",
                }
            )
            continue
        seen.add(key)
        deduped.append(flight)

    return deduped, discarded, blocks


def extract_flights(lines, links):
    flights, _, _ = extract_flights_with_debug(lines, links)
    return flights


def extract_hotels(lines):
    hotels = []
    for index, line in enumerate(lines):
        if normalize_for_compare(line) != "hospedagem":
            continue
        block = lines[index + 1 : index + 12]
        dates = [item for item in block if re.fullmatch(r"\d{2}/\d{2}/\d{4}", item)]
        name = next(
            (
                item
                for item in block
                if not re.fullmatch(r"\d{2}/\d{2}/\d{4}", item)
                and not re.fullmatch(r"\d{1,2}h(?:\s*a)?", item)
                and not re.fullmatch(r"\d{8,}", item)
                and "rua " not in normalize_for_compare(item)
            ),
            "",
        )
        address = next((item for item in block if "rua " in normalize_for_compare(item)), "")
        locator = next((item for item in block if re.fullmatch(r"\d{8,}", item)), "")
        if name:
            hotels.append(
                {
                    "name": name,
                    "checkIn": dates[0] if dates else "",
                    "checkOut": dates[1] if len(dates) > 1 else "",
                    "address": address,
                    "locator": locator,
                    "room": "",
                    "mealPlan": "",
                }
            )
    return hotels


def build_title(existing_title, flights):
    if flights:
        outbound = next((flight for flight in flights if flight.get("direction") == "ida"), None)
        first = outbound or sorted(
            flights,
            key=lambda flight: (
                flight.get("departureDate", "")[-4:],
                flight.get("departureDate", "")[3:5],
                flight.get("departureDate", "")[:2],
                flight.get("departureTime", ""),
            ),
        )[0]
        return f"{first.get('origin', '')} \u00e0 {first.get('destination', '')} ({first.get('departureDate', '')})"
    title = re.sub(r"\s*-\s*Comprovante.*$", "", existing_title or "", flags=re.I)
    return normalize_spaces(title)


def build_flight_debug(lines, flights, hotels, discarded_flight_candidates=None, flight_blocks=None):
    transport_section_found = any(normalize_for_compare(line) == "transporte aereo" for line in lines)
    labels = [line for line in lines if is_flight_label(line)]
    directions = [flight.get("direction", "") for flight in flights if flight.get("direction")]
    blocks = flight_blocks if flight_blocks is not None else flight_blocks_from_lines(lines)
    has_outbound_label = any(direction_from_label(label) == "ida" for label in labels)
    has_return_label = any(direction_from_label(label) == "volta" for label in labels)
    possible_missing_outbound = bool(has_outbound_label and "ida" not in directions)
    possible_missing_return = bool(has_return_label and "volta" not in directions)

    if len(flights) == 1 and hotels:
        only = flights[0]
        for hotel in hotels:
            if hotel.get("checkOut") and only.get("departureDate") == hotel.get("checkOut"):
                possible_missing_outbound = True

    section_lines = []
    if transport_section_found:
        started = False
        for line in lines:
            if normalize_for_compare(line) == "transporte aereo":
                started = True
            if started:
                if normalize_for_compare(line) == "hospedagem":
                    break
                section_lines.append(line)

    return {
        "transportSectionFound": transport_section_found,
        "rawFlightSectionTextLength": len("\n".join(section_lines)),
        "flightLabelsFound": labels,
        "flightCardsFound": len(blocks),
        "flightCandidatesFound": len(blocks),
        "flightsExtractedCount": len(flights),
        "extractedDirections": directions,
        "possibleMissingOutbound": possible_missing_outbound,
        "possibleMissingReturn": possible_missing_return,
        "discardedFlightCandidates": discarded_flight_candidates or [],
    }


def build_hotel_debug(lines, hotels):
    hotel_section_present = any(normalize_for_compare(line) == "hospedagem" for line in lines)
    return {
        "hotelSectionPresent": hotel_section_present,
        "hotelBlocksFound": len(hotels),
        "hotelsMissingIsCritical": bool(hotel_section_present and not hotels),
    }


def parse_iddas_reservation_html(raw_html, source_url="", company="MRL TRAVEL", http_status=None, fetch_method="requests"):
    parsed_html = parse_visible_html(raw_html)
    lines = parsed_html["lines"]
    visible_text = parsed_html["visibleText"]
    links = parsed_html["links"]

    main_name, passengers, adults, children, infants, passenger_debug = extract_passengers(lines)
    flights, discarded_flight_candidates, flight_blocks = extract_flights_with_debug(lines, links)
    hotels = extract_hotels(lines)
    title = build_title(parsed_html["title"], flights)
    sections = [
        section
        for section in ["Cliente", "Transporte Aéreo", "Hospedagem", "Serviços Adicionais"]
        if section in lines
    ]
    hotel_debug = build_hotel_debug(lines, hotels)
    flight_debug = build_flight_debug(lines, flights, hotels, discarded_flight_candidates, flight_blocks)
    critical_missing = []
    noncritical_missing = []
    if not passengers:
        noncritical_missing.append("passengers")
    if not flights and not hotels:
        critical_missing.append("travel_items")
    if hotel_debug["hotelsMissingIsCritical"]:
        noncritical_missing.append("hotels")
    if flight_debug["possibleMissingOutbound"]:
        noncritical_missing.append("possible_missing_outbound_flight")
    if flight_debug["possibleMissingReturn"]:
        noncritical_missing.append("possible_missing_return_flight")

    has_enough_data = bool(
        source_url
        and title
        and (flights or hotels)
        and (adults + children + infants) >= 1
        and (main_name or passengers)
    )

    return {
        "status": "success" if has_enough_data and not noncritical_missing else "partial",
        "source": "iddas_html",
        "reservation": {
            "title": title,
            "company": company or "MRL TRAVEL",
            "sourceUrl": source_url,
            "mainPassengerName": main_name,
            "passengers": passengers,
            "passengersCount": adults + children + infants,
            "passengersLabel": format_passenger_label(adults, children, infants),
            "adultsCount": adults,
            "childrenCount": children,
            "infantsCount": infants,
            "flights": flights,
            "hotels": hotels,
            "cars": [],
            "paidValue": 0.0,
            "airlineValue": 0.0,
        },
        "debug": {
            "urlValidated": bool(source_url),
            "fetchMethod": fetch_method,
            "httpStatus": http_status,
            "htmlFetched": bool(raw_html),
            "usedPlaywright": False,
            "title": parsed_html["title"],
            "visibleTextPreview": visible_text[:1200],
            "sectionsFound": sections,
            "blocksFound": {
                "passenger_block": bool(passengers),
                "flight_blocks": len(flights),
                "hotel_blocks": len(hotels),
            },
            "missingFields": critical_missing + noncritical_missing,
            "flightParsing": flight_debug,
            "passengerParsing": passenger_debug,
            "hotelParsing": hotel_debug,
            "validation": {
                "hasEnoughData": has_enough_data,
                "validationReason": "Dados minimos encontrados." if has_enough_data else "Campos criticos ausentes.",
                "nonCriticalMissingFields": noncritical_missing,
                "criticalMissingFields": critical_missing,
            },
            "errors": [],
        },
    }
