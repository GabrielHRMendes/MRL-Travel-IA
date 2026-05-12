import re

from utils.airports import AIRPORT_TO_CITY
from utils.text import normalize_spaces, normalize_text, normalize_time, strip_accents


DATE_PATTERN = r"\d{2}/\d{2}/\d{4}"
PRICE_PATTERN = r"R\$\s*-?\s*\d{1,3}(?:\.\d{3})*,\d{2}"
PRICE_RE = re.compile(PRICE_PATTERN, re.I)
FLIGHT_RE = re.compile(
    rf"\b([A-Z]{{3}})\s+({DATE_PATTERN})\s+(\d{{1,2}}:\d{{2}})\s*-\s*"
    rf"([A-Z]{{3}})\s+({DATE_PATTERN})\s+(\d{{1,2}}:\d{{2}})\s*-\s*([^\n]+)",
    re.I,
)
PRIORITY_PRICE_LABELS = [
    (
        r"preco\s+de\s+reserva\s+com\s+codigos\s+promocionais\s+aplicad[ao]s?",
        {"codigo promocional", "codigos promocionais"},
    ),
    (r"preco\s+total\s+da\s+reserva", set()),
    (r"valor\s+total\s+da\s+reserva", set()),
]
EXCLUDED_PRICE_CONTEXTS = {
    "comissao",
    "preco final",
    "encargos",
    "taxa",
    "desconto",
    "codigo promocional",
    "codigos promocionais",
    "oferta",
    "festa",
    "esquenta",
    "consumidor",
    "transfer",
    "traslado",
    "translado",
}
FINANCIAL_SUMMARY_CONTEXTS = {
    "comissao",
    "preco final",
    "encargos",
    "taxa",
    "desconto",
    "codigo promocional",
    "codigos promocionais",
    "preco total da reserva",
    "valor total da reserva",
    "preco de reserva",
    "valor da reserva",
}
CITY_ALIASES = {
    "gramado": "Gramado",
    "porto seguro": "Porto Seguro",
    "porto alegre": "Porto Alegre",
    "natal": "Natal",
    "ponta negra": "Natal",
    "joao pessoa": "João Pessoa",
    "jericoacoara": "Jericoacoara",
    "maceio": "Maceió",
    "recife": "Recife",
    "aracaju": "Aracaju",
    "salvador": "Salvador",
    "fortaleza": "Fortaleza",
    "rio de janeiro": "Rio de Janeiro",
    "sao paulo": "São Paulo",
    "campinas": "Campinas",
}
FLIGHT_AIRPORT_TO_CITY = {
    **AIRPORT_TO_CITY,
    "POA": "Porto Alegre",
    "REC": "Recife",
}
MONTHS = {
    "janeiro": "01",
    "jan": "01",
    "fevereiro": "02",
    "fev": "02",
    "marco": "03",
    "mar": "03",
    "abril": "04",
    "abr": "04",
    "maio": "05",
    "mai": "05",
    "junho": "06",
    "jun": "06",
    "julho": "07",
    "jul": "07",
    "agosto": "08",
    "ago": "08",
    "setembro": "09",
    "set": "09",
    "outubro": "10",
    "out": "10",
    "novembro": "11",
    "nov": "11",
    "dezembro": "12",
    "dez": "12",
}


def empty_flight():
    return {
        "date": "",
        "origin": "",
        "originTime": "",
        "destination": "",
        "destinationTime": "",
        "stops": "",
        "airline": "",
        "flightNumber": "",
    }


def empty_budget(mode="ORÇAMENTO"):
    return {
        "mode": mode,
        "airline": "",
        "destination": "",
        "period": "",
        "passengers": "",
        "carryOnBags": "",
        "personalItems": "",
        "outboundFlight": empty_flight(),
        "returnFlight": empty_flight(),
        "hotel": "",
        "mealPlan": "",
        "room": "",
        "transferIncluded": False,
        "totalPrice": "",
        "postDate": "",
    }


def budget_has_value(value):
    if isinstance(value, str):
        return bool(value.strip())
    if isinstance(value, bool):
        return value
    if isinstance(value, dict):
        return any(budget_has_value(item) for item in value.values())
    return value not in (None, "", 0)


def count_filled_fields(value):
    if not isinstance(value, dict):
        return int(budget_has_value(value))

    return sum(count_filled_fields(item) for item in value.values())


def is_flight_route_line(line):
    return bool(
        re.search(r"\b(?:CPF|[A-Z]{3})\s+\d{2}/\d{2}/\d{4}\s+\d{1,2}:\d{2}", line, re.I)
        and re.search(r"-\s*(?:CPF|[A-Z]{3})\s+\d{2}/\d{2}/\d{4}\s+\d{1,2}:\d{2}", line, re.I)
    )


def normalize_flight_line_context(line):
    if not is_flight_route_line(line):
        return line

    return re.sub(r"\bCPF\b", "CNF", line)


def normalize_budget_text(text):
    text = normalize_text(text)
    lines = [
        normalize_flight_line_context(normalize_spaces(line))
        for line in text.splitlines()
        if normalize_spaces(line)
    ]
    return "\n".join(lines)


def normalize_for_compare(value):
    value = strip_accents(value or "").lower()
    value = re.sub(r"\bprego\b", "preco", value)
    value = re.sub(r"[^a-z0-9]+", " ", value)
    return normalize_spaces(value)


def normalize_label_text(value):
    value = strip_accents(value or "").lower()
    return re.sub(r"\bprego\b", "preco", value)


def canonicalize_city(value):
    normalized = normalize_for_compare(value)

    if normalized in CITY_ALIASES:
        return CITY_ALIASES[normalized]

    for alias, city in CITY_ALIASES.items():
        if re.search(rf"\b{re.escape(alias)}\b", normalized):
            return city

    return ""


def normalize_stops(value):
    normalized = strip_accents(value or "").lower()

    count_match = re.search(
        r"\b(\d+)\s+(?:escalas?|paradas?|conex\w*)\b",
        normalized,
    )
    if count_match:
        count = count_match.group(1)
        suffix = "" if count == "1" else "s"
        return f"{count} escala{suffix}"

    if re.search(r"\buma\s+(?:escala|parada|conexao)\b", normalized):
        return "1 escala"

    if re.search(r"sem escalas?|direto", normalized):
        return "DIRETO"

    if "escala" in normalized or "parada" in normalized or "conex" in normalized:
        return "Com escala"

    return ""


def extract_airline(text):
    normalized = normalize_for_compare(text)

    if any(
        keyword in normalized
        for keyword in [
            "azul linhas aereas brasileiras",
            "azul linhas aereas",
            "azul viagens",
            "azul",
        ]
    ):
        return "Azul Linhas Aéreas"

    if any(
        keyword in normalized
        for keyword in ["latam airlines brasil", "latam airlines", "latam"]
    ):
        return "LATAM Airlines"

    if any(
        keyword in normalized
        for keyword in ["gol linhas aereas", "gol", "smiles"]
    ):
        return "GOL Linhas Aéreas"

    if any(
        keyword in normalized
        for keyword in ["tap air portugal", "tap portugal", "tap"]
    ):
        return "TAP Air Portugal"

    if "copa airlines" in normalized or re.search(r"\bcopa\b", normalized):
        return "Copa Airlines"

    if "avianca" in normalized:
        return "Avianca"

    return ""


def normalize_hour(hour, minute):
    return normalize_time(f"{hour}:{minute}")


def extract_partial_date(text):
    normalized = normalize_label_text(text)
    found_dates = []

    for numeric_match in re.finditer(
        r"\b(?:seg|ter|qua|qui|sex|sab|dom)?\.?\s*(\d{1,2}/\d{1,2})(?:/\d{2,4})?\b",
        normalized,
    ):
        day, month = numeric_match.group(1).split("/", 1)
        found_dates.append(
            (numeric_match.start(), f"{int(day):02d}/{int(month):02d}")
        )

    for month_match in re.finditer(r"\b(\d{1,2})\s+de\s+([a-zç.]+)", normalized):
        month_key = month_match.group(2).strip(".")
        month = MONTHS.get(month_key)
        if month:
            found_dates.append(
                (month_match.start(), f"{int(month_match.group(1)):02d}/{month}")
            )

    if found_dates:
        return sorted(found_dates, key=lambda item: item[0])[-1][1]

    return ""


def airport_to_flight_city(code):
    return FLIGHT_AIRPORT_TO_CITY.get((code or "").upper(), "")


def following_block(text, index, max_chars=220):
    block = (text or "")[index : index + max_chars]
    return block.split("\n\n", 1)[0]


def is_section_label(line, label):
    compact = re.sub(r"[^a-z]+", "", strip_accents(line or "").lower())
    expected = re.sub(r"[^a-z]+", "", strip_accents(label or "").lower())
    return compact == expected


def get_between_sections(text, start_label, end_label=None):
    lines = text.splitlines()
    start_index = None
    end_index = None

    for index, line in enumerate(lines):
        if start_index is None and is_section_label(line, start_label):
            start_index = index
            continue

        if start_index is not None and end_label and is_section_label(line, end_label):
            end_index = index
            break

    if start_index is None:
        return ""

    if end_label and end_index is not None:
        return "\n".join(lines[start_index + 1 : end_index])

    return "\n".join(lines[start_index + 1 :])


def flight_from_match(match):
    return {
        "date": match.group(2),
        "origin": match.group(1).upper(),
        "originTime": normalize_time(match.group(3)),
        "destination": match.group(4).upper(),
        "destinationTime": normalize_time(match.group(6)),
        "stops": normalize_stops(match.group(7)) or "DIRETO",
    }


def find_all_flight_lines(text):
    normalized_lines = [
        normalize_flight_line_context(normalize_spaces(line))
        for line in (text or "").splitlines()
    ]
    normalized_text = "\n".join(normalized_lines)
    return [flight_from_match(match) for match in FLIGHT_RE.finditer(normalized_text)]


def parse_flight_from_section(section):
    flights = find_all_flight_lines(section)
    return flights[0] if flights else empty_flight()


def extract_period(text):
    match = re.search(
        r"Pacote\s+Voo\s*\+\s*Hotel\s+(\d{2}/\d{2}/\d{4})\s*-\s*(\d{2}/\d{2}/\d{4})",
        text,
        re.I,
    )
    if match:
        return f"{match.group(1)} a {match.group(2)}"

    header_text = re.split(
        r"\n\s*(?:Adulto\s+\d+|Titular)\s*:",
        text,
        maxsplit=1,
        flags=re.I,
    )[0]
    compact_header = re.sub(r"\s+", " ", header_text)
    match = re.search(
        r"Pacote.+?(\d{2}/\d{2}/\d{4})\s*-\s*(\d{2}/\d{2}/\d{4})",
        compact_header,
        re.I,
    )
    if match:
        return f"{match.group(1)} a {match.group(2)}"

    match = re.search(
        r"(?:per[ií]odo|datas?)\s*:?\s*(\d{2}/\d{2}/\d{4})\s*(?:a|até|-)\s*(\d{2}/\d{2}/\d{4})",
        text,
        re.I,
    )
    if match:
        return f"{match.group(1)} a {match.group(2)}"

    match = re.search(r"(\d{2}/\d{2}/\d{4})\s*-\s*(\d{2}/\d{2}/\d{4})", text)
    return f"{match.group(1)} a {match.group(2)}" if match else ""


def extract_passengers(text):
    lines = text.splitlines()
    adults = [
        line for line in lines if re.search(r"^\W*Adulto\s+\d+\s*:", line, re.I)
    ]
    titulars = [
        line for line in lines if re.search(r"^\W*Titular\s*:", line, re.I)
    ]

    if adults or titulars:
        count = len(adults)
        if titulars:
            count += len(titulars)

        label = "adulto" if count == 1 else "adultos"
        return f"{count} {label}", str(count), str(count)

    match = re.search(r"\b(\d+)\s+(adultos?|passageiros?|pax)\b", text, re.I)
    if match:
        count = match.group(1)
        label = "adulto" if count == "1" else "adultos"
        return f"{count} {label}", count, count

    return "", "", ""


def clean_field_line(value):
    value = normalize_spaces(value or "")
    value = re.sub(r"^[^\wÀ-ú]+", "", value).strip()
    value = re.split(
        r"\s+(?:Quarto|Descri[cç][aã]o|Endere[cç]o|Tipo\s+de\s+acomoda[cç][aã]o):",
        value,
        flags=re.I,
    )[0]
    return normalize_spaces(value.strip(" -:•"))


def is_passenger_line(line):
    return bool(
        re.search(r"^\W*(?:Adulto\s+\d+|Titular)\s*:", line or "", re.I)
    )


def extract_hotel_from_line(line):
    match = re.match(
        rf"^\W*(?P<name>.+?)\s*-\s*{DATE_PATTERN}\s*-\s*{DATE_PATTERN}\s*$",
        line or "",
        re.I,
    )
    if not match:
        return ""

    hotel = clean_field_line(match.group("name"))
    hotel = re.sub(r"^(?:hotel|hospedagem)\s*:\s*", "", hotel, flags=re.I).strip()

    if re.search(r"\bpacote\s+voo\s*\+\s*hotel\b", hotel, re.I):
        return ""

    return hotel


def extract_hotel(text):
    lines = text.splitlines()
    last_passenger_index = -1

    for index, line in enumerate(lines):
        if is_passenger_line(line):
            last_passenger_index = index

    search_lines = lines[last_passenger_index + 1 :] if last_passenger_index >= 0 else lines

    for line in search_lines:
        if is_section_label(line, "Ida") or is_section_label(line, "Volta"):
            break

        if re.match(
            r"^\W*(?:Tipo\s+de\s+acomoda[cç][aã]o|Quarto|Descri[cç][aã]o)\s*:",
            line,
            re.I,
        ):
            break

        hotel = extract_hotel_from_line(line)
        if hotel:
            return hotel

    for line in lines:
        hotel = extract_hotel_from_line(line)
        if hotel:
            return hotel

    match = re.search(r"(?:hotel|hospedagem)\s*:\s*([^\n,;]+)", text, re.I)
    return clean_field_line(match.group(1)) if match else ""


def canonicalize_meal_plan(value):
    value = clean_field_line(value)
    normalized = strip_accents(value).lower()

    if re.search(r"\bcafe\s+da\s+manha\b", normalized):
        return "Café da manhã"
    if re.search(r"\ball\s+inclusive\b", normalized):
        return "All inclusive"
    if re.search(r"\bmeia\s+pensao\b", normalized):
        return "Meia pensão"
    if re.search(r"\bpensao\s+completa\b", normalized):
        return "Pensão completa"
    if re.search(r"\bsem\s+alimentacao\b", normalized):
        return "Sem alimentação"

    return value


def extract_meal_plan(text):
    match = re.search(r"Tipo\s+de\s+acomoda[cç][aã]o:\s*([^\n]+)", text, re.I)
    if match:
        return canonicalize_meal_plan(match.group(1))

    known = re.search(
        r"(Caf[eé]\s+da\s+manh[aã]|All Inclusive|Meia pens[aã]o|Pensão completa|Sem alimenta[cç][aã]o)",
        text,
        re.I,
    )
    return canonicalize_meal_plan(known.group(1)) if known else ""


def extract_room(text):
    match = re.search(r"Quarto:\s*([^\n]+)", text, re.I)
    return clean_field_line(match.group(1)) if match else ""


def normalize_price(value):
    value = re.sub(r"\s+", " ", value or "").strip()
    value = re.sub(r"R\$\s*", "R$ ", value, flags=re.I)
    value = re.sub(r"R\$ -\s*", "R$ -", value)
    return value


def is_negative_price(value):
    return bool(re.search(r"R\$\s*-", value or "", re.I))


def has_context_keyword(value, keywords, allowed_keywords=None):
    allowed_keywords = allowed_keywords or set()
    normalized = normalize_for_compare(value)

    return any(
        keyword in normalized
        for keyword in keywords
        if keyword not in allowed_keywords
    )


def find_price_after_label(text, label_end, allowed_keywords=None):
    segment = text[label_end : label_end + 600]

    for price_match in PRICE_RE.finditer(segment):
        price = price_match.group(0)
        if is_negative_price(price):
            continue

        between_label_and_price = segment[: price_match.start()]
        if has_context_keyword(
            between_label_and_price,
            EXCLUDED_PRICE_CONTEXTS,
            allowed_keywords,
        ):
            continue

        line_start = segment.rfind("\n", 0, price_match.start()) + 1
        line_end = segment.find("\n", price_match.end())
        if line_end == -1:
            line_end = len(segment)

        price_line = segment[line_start:line_end]
        if has_context_keyword(price_line, EXCLUDED_PRICE_CONTEXTS, allowed_keywords):
            continue

        return normalize_price(price)

    return ""


def has_financial_summary(text):
    return has_context_keyword(text, FINANCIAL_SUMMARY_CONTEXTS)


def extract_fallback_package_price(text):
    for line in text.splitlines():
        if has_context_keyword(line, EXCLUDED_PRICE_CONTEXTS):
            continue

        for price_match in PRICE_RE.finditer(line):
            price = price_match.group(0)
            if not is_negative_price(price):
                return normalize_price(price)

    return ""


def extract_total_price(text):
    normalized_text = normalize_label_text(text)

    for label_pattern, allowed_keywords in PRIORITY_PRICE_LABELS:
        for label_match in re.finditer(label_pattern, normalized_text, re.I):
            price = find_price_after_label(
                text,
                label_match.end(),
                allowed_keywords,
            )
            if price:
                return price

    if has_financial_summary(text):
        return ""

    return extract_fallback_package_price(text)


def extract_destination_from_package_title(text):
    header_text = re.split(
        r"\n\s*(?:Adulto\s+\d+|Titular)\s*:",
        text,
        maxsplit=1,
        flags=re.I,
    )[0]
    compact_header = re.sub(r"\s+", " ", header_text)

    match = re.search(r"\bPacote\b(.+?)(?=\d{2}/\d{2}/\d{4}|$)", compact_header, re.I)
    if not match:
        return ""

    title = match.group(1)
    title = re.sub(r"\([^)]*\)", " ", title)
    parts = [part.strip() for part in re.split(r"\s+-\s+", title) if part.strip()]

    for candidate in reversed(parts):
        city = canonicalize_city(candidate)
        if city:
            return city

    return ""


def extract_destination_from_isolated_line(text):
    for line in text.splitlines():
        city = canonicalize_city(line)
        if city and normalize_for_compare(line) in CITY_ALIASES:
            return city

    return ""


def extract_destination_from_text(text):
    normalized = normalize_for_compare(text)

    for alias, city in CITY_ALIASES.items():
        if re.search(rf"\b{re.escape(alias)}\b", normalized):
            return city

    return ""


def extract_destination(text, outbound):
    title_destination = extract_destination_from_package_title(text)
    if title_destination:
        return title_destination

    isolated_destination = extract_destination_from_isolated_line(text)
    if isolated_destination:
        return isolated_destination

    text_destination = extract_destination_from_text(text)
    if text_destination:
        return text_destination

    dest_airport = outbound.get("destination", "")
    if dest_airport in AIRPORT_TO_CITY:
        return AIRPORT_TO_CITY[dest_airport]

    match = re.search(r",\s*([A-ZÀ-Ú][^,\n]+),\s*CEP\b", text)
    if match:
        return clean_field_line(match.group(1))

    return ""


def extract_post_date(text, mode):
    if mode != "GRUPO":
        return ""

    match = re.search(
        r"(?:postagem|publica[cç][aã]o|data\s*(?:do|da)\s*post)\s*:?\s*(\d{2}/\d{2}/\d{4})",
        text,
        re.I,
    )
    return match.group(1) if match else ""


def extract_transfer_included(text):
    normalized = strip_accents(text).lower()
    return bool(re.search(r"\b(?:traslado|translado|transfer)\b", normalized))


def detect_source_type(text: str) -> str:
    normalized = normalize_for_compare(text)

    if any(
        keyword in normalized
        for keyword in [
            "pacote voo hotel",
            "tipo de acomodacao",
            "preco total da reserva",
            "preco de reserva com codigos promocionais",
        ]
    ):
        return "azul_viagens_package"

    if any(
        keyword in normalized
        for keyword in [
            "passagem de ida",
            "passagem de volta",
            "gol linhas aereas",
            "milhas",
            "smiles",
        ]
    ):
        return "smiles_gol_flight"

    if any(
        keyword in normalized
        for keyword in [
            "total azul fidelidade",
            "pontos r",
            "alterar tarifa",
            "trocar esse voo",
        ]
    ) or (
        "azul" in normalized
        and re.search(r"\b[A-Z]{3}\b.*(?:->|→|>)", text or "")
    ):
        return "azul_airline_flight"

    if re.search(r"\d{1,2}:\d{2}\s+[A-Z]{3}.{0,80}\d{1,2}:\d{2}\s+[A-Z]{3}", text or "", re.I) and re.search(
        r"\b(?:voo|direto|conex)",
        normalized,
        re.I,
    ):
        return "azul_airline_flight"

    if any(
        keyword in normalized
        for keyword in [
            "latam airlines brasil",
            "consulte as condicoes",
            "operado pela latam",
            "belo horizonte a porto alegre",
        ]
    ):
        return "latam_flight"

    return "unknown"


def section_between_labels(text, start_pattern, end_pattern=None):
    normalized = normalize_label_text(text)
    start = re.search(start_pattern, normalized, re.I)
    if not start:
        return ""

    start_index = start.end()
    end_index = len(text)

    if end_pattern:
        end = re.search(end_pattern, normalized[start_index:], re.I)
        if end:
            end_index = start_index + end.start()

    return text[start_index:end_index]


def flight_from_h_route_match(match, context):
    return {
        "date": extract_partial_date(context),
        "origin": match.group(1).upper(),
        "originTime": normalize_hour(match.group(2), match.group(3)),
        "destination": match.group(4).upper(),
        "destinationTime": normalize_hour(match.group(5), match.group(6)),
        "stops": normalize_stops(context),
    }


def parse_smiles_gol_flight(text):
    data = empty_budget()
    candidates = []
    normalized = normalize_label_text(text)
    route_re = re.compile(
        r"\b([A-Z]{3})\s+(\d{1,2})h(\d{2})\s+([A-Z]{3})\s+(\d{1,2})h(\d{2})\b",
        re.I,
    )

    ida_section = section_between_labels(
        text,
        r"passagem\s+de\s+ida",
        r"passagem\s+de\s+volta",
    )
    volta_section = section_between_labels(text, r"passagem\s+de\s+volta")

    for role, section in [("outbound", ida_section), ("return", volta_section)]:
        match = route_re.search(section)
        if match:
            flight = flight_from_h_route_match(match, section)
            candidates.append({"role": role, "flight": flight})
            key = "outboundFlight" if role == "outbound" else "returnFlight"
            data[key] = flight

    if not candidates:
        matches = list(route_re.finditer(text))
        for index, match in enumerate(matches):
            context = text[max(0, match.start() - 180) : match.end() + 180]
            role = (
                "unknown"
                if len(matches) == 1
                else "outbound"
                if index == 0
                else "return"
                if index == 1
                else "unknown"
            )
            flight = flight_from_h_route_match(match, context)
            candidates.append({"role": role, "flight": flight})
            if role == "outbound":
                data["outboundFlight"] = flight
            elif role == "return":
                data["returnFlight"] = flight

    if data["outboundFlight"]["destination"]:
        data["destination"] = airport_to_flight_city(data["outboundFlight"]["destination"])

    if "milhas" in normalized:
        miles_match = re.search(r"\b\d{1,3}(?:\.\d{3})*\s+milhas\b", text, re.I)
        if miles_match:
            data["totalPrice"] = miles_match.group(0)

    return {"data": data, "flightCandidates": candidates}


def flight_from_arrow_match(match, context, date_context=None):
    return {
        "date": extract_partial_date(date_context if date_context is not None else context),
        "origin": match.group(2).upper(),
        "originTime": normalize_time(match.group(1)),
        "destination": match.group(4).upper(),
        "destinationTime": normalize_time(match.group(3)),
        "stops": normalize_stops(context),
    }


def parse_arrow_flights(text):
    route_re = re.compile(
        r"(\d{1,2}:\d{2})\s+([A-Z]{3}).{0,80}?(\d{1,2}:\d{2})\s+([A-Z]{3})",
        re.I,
    )
    candidates = []

    matches = list(route_re.finditer(text))

    for index, match in enumerate(matches):
        context = following_block(text, match.end())
        date_context = text[max(0, match.start() - 220) : match.start()]
        role = (
            "unknown"
            if len(matches) == 1
            else "outbound"
            if index == 0
            else "return"
            if index == 1
            else "unknown"
        )
        candidates.append(
            {
                "role": role,
                "flight": flight_from_arrow_match(match, context, date_context),
            }
        )

    return candidates


def parse_azul_airline_flight(text):
    data = empty_budget()
    candidates = parse_arrow_flights(text)

    for candidate in candidates:
        if candidate["role"] == "outbound":
            data["outboundFlight"] = candidate["flight"]
        elif candidate["role"] == "return":
            data["returnFlight"] = candidate["flight"]

    if budget_has_value(data["outboundFlight"]):
        data["destination"] = airport_to_flight_city(
            data["outboundFlight"]["destination"]
        )

    text_destination = extract_destination_from_text(text)
    if text_destination:
        data["destination"] = text_destination

    return {"data": data, "flightCandidates": candidates}


def parse_latam_flight(text):
    data = empty_budget()
    route_re = re.compile(
        r"(\d{1,2}:\d{2})\s+([A-Z]{3})\s*(?:→|->|-|>)\s*(\d{1,2}:\d{2})\s+([A-Z]{3})",
        re.I,
    )
    candidates = []

    matches = list(route_re.finditer(text))

    for index, match in enumerate(matches):
        context = following_block(text, match.end())
        date_context = text[max(0, match.start() - 220) : match.start()]
        role = (
            "unknown"
            if len(matches) == 1
            else "outbound"
            if index == 0
            else "return"
            if index == 1
            else "unknown"
        )
        flight = flight_from_arrow_match(match, context, date_context)
        candidates.append({"role": role, "flight": flight})

    for candidate in candidates:
        if candidate["role"] == "outbound":
            data["outboundFlight"] = candidate["flight"]
        elif candidate["role"] == "return":
            data["returnFlight"] = candidate["flight"]

    if budget_has_value(data["outboundFlight"]):
        data["destination"] = airport_to_flight_city(
            data["outboundFlight"]["destination"]
        )

    text_destination = extract_destination_from_text(text)
    if text_destination:
        data["destination"] = text_destination

    return {"data": data, "flightCandidates": candidates}


def parse_azul_viagens_package(text, mode="ORÇAMENTO"):
    return {"data": parse_budget_text(text, mode), "flightCandidates": []}


def parse_generic_flight_text(text, mode="ORÇAMENTO"):
    parsed = parse_budget_text(text, mode)
    candidates = []

    for flight in find_all_flight_lines(normalize_budget_text(text)):
        role = "unknown" if len(candidates) >= 1 else "outbound"
        candidates.append({"role": role, "flight": flight})

    h_route_re = re.compile(
        r"\b([A-Z]{3})\s+(\d{1,2})h(\d{2})\s+([A-Z]{3})\s+(\d{1,2})h(\d{2})\b",
        re.I,
    )
    h_matches = list(h_route_re.finditer(text))
    for index, match in enumerate(h_matches):
        context = text[max(0, match.start() - 180) : match.end() + 180]
        role = "outbound" if index == 0 else "return" if index == 1 else "unknown"
        candidates.append({"role": role, "flight": flight_from_h_route_match(match, context)})

    arrow_candidates = parse_arrow_flights(text)
    candidates.extend(arrow_candidates)

    for candidate in candidates:
        assign_flight_candidate(parsed, candidate)

    assign_unknown_flight_candidates(parsed, candidates)

    if not budget_has_value(parsed["destination"]) and budget_has_value(
        parsed["outboundFlight"]
    ):
        parsed["destination"] = airport_to_flight_city(
            parsed["outboundFlight"].get("destination", "")
        )

    return {"data": parsed, "flightCandidates": candidates}


def parse_generic_budget(text, mode="ORÇAMENTO"):
    return parse_generic_flight_text(text, mode)


def merge_flight(current, incoming):
    if not budget_has_value(incoming):
        return current

    if not budget_has_value(current):
        return incoming

    if count_filled_fields(incoming) > count_filled_fields(current):
        return {**current, **incoming}

    return current


def merge_budget_data(base, incoming, prefer_incoming=False):
    for key, value in incoming.items():
        if key == "mode":
            continue

        if key in {"outboundFlight", "returnFlight"}:
            base[key] = merge_flight(base.get(key, empty_flight()), value)
            continue

        if isinstance(value, bool):
            base[key] = bool(base.get(key)) or value
            continue

        if prefer_incoming and budget_has_value(value):
            base[key] = value
        elif not budget_has_value(base.get(key)) and budget_has_value(value):
            base[key] = value

    return base


def assign_flight_candidate(data, candidate):
    role = candidate.get("role")
    flight = candidate.get("flight") or empty_flight()

    if role == "outbound":
        data["outboundFlight"] = merge_flight(data["outboundFlight"], flight)
    elif role == "return":
        data["returnFlight"] = merge_flight(data["returnFlight"], flight)


def assign_unknown_flight_candidates(data, candidates):
    unknowns = [
        candidate.get("flight") or empty_flight()
        for candidate in candidates
        if candidate.get("role") == "unknown"
    ]

    for flight in unknowns:
        if flight.get("origin") == "CNF":
            data["outboundFlight"] = merge_flight(data["outboundFlight"], flight)
        elif flight.get("destination") == "CNF":
            data["returnFlight"] = merge_flight(data["returnFlight"], flight)

    if len(unknowns) >= 2:
        first, second = unknowns[0], unknowns[1]
        if (
            first.get("origin") == second.get("destination")
            and first.get("destination") == second.get("origin")
        ):
            if not budget_has_value(data["outboundFlight"]):
                data["outboundFlight"] = first
            if not budget_has_value(data["returnFlight"]):
                data["returnFlight"] = second


def parser_for_source(source_type):
    return {
        "azul_viagens_package": parse_azul_viagens_package,
        "smiles_gol_flight": parse_smiles_gol_flight,
        "azul_airline_flight": parse_azul_airline_flight,
        "latam_flight": parse_latam_flight,
        "unknown": parse_generic_flight_text,
    }.get(source_type, parse_generic_budget)


def complete_partial_dates_from_message(data, message):
    year_match = re.search(r"\b(20\d{2})\b", message or "")
    if not year_match:
        return data

    year = year_match.group(1)

    for key in ["outboundFlight", "returnFlight"]:
        date = data.get(key, {}).get("date", "")
        if re.fullmatch(r"\d{2}/\d{2}", date):
            data[key]["date"] = f"{date}/{year}"

    return data


def parse_budget_multisource(raw_texts, message="", mode="ORÇAMENTO"):
    data = empty_budget(mode)
    all_candidates = []
    combined_text_for_airline = "\n".join(
        [
            item.get("raw_text", "") if isinstance(item, dict) else str(item or "")
            for item in raw_texts
        ]
        + [message or ""]
    )

    for item in raw_texts:
        text = item.get("raw_text", "") if isinstance(item, dict) else str(item or "")
        source_type = (
            item.get("source_type", "") if isinstance(item, dict) else ""
        ) or detect_source_type(text)
        parser = parser_for_source(source_type)

        if source_type in {"azul_viagens_package", "unknown"}:
            parsed = parser(text, mode)
        else:
            parsed = parser(text)

        parsed_data = parsed.get("data", empty_budget(mode))
        candidates = parsed.get("flightCandidates", [])
        all_candidates.extend(candidates)
        data = merge_budget_data(data, parsed_data)

        for candidate in candidates:
            assign_flight_candidate(data, candidate)

    if message.strip():
        parsed_message = parse_generic_flight_text(message, mode)
        data = merge_budget_data(data, parsed_message.get("data", {}), prefer_incoming=True)

    assign_unknown_flight_candidates(data, all_candidates)

    if not budget_has_value(data["destination"]) and budget_has_value(
        data["outboundFlight"]
    ):
        data["destination"] = airport_to_flight_city(
            data["outboundFlight"].get("destination", "")
        )

    data["mode"] = mode
    if not budget_has_value(data.get("airline")):
        data["airline"] = extract_airline(combined_text_for_airline)
    data = complete_partial_dates_from_message(data, message)
    return data


def parse_budget_text(text, mode="ORÇAMENTO"):
    text = normalize_budget_text(text)
    data = empty_budget(mode)

    if not text:
        return data

    passengers, carry_on, personal = extract_passengers(text)
    ida_section = get_between_sections(text, "Ida", "Volta")
    volta_section = get_between_sections(text, "Volta")
    all_flights = find_all_flight_lines(text)
    outbound = all_flights[0] if len(all_flights) >= 1 else parse_flight_from_section(ida_section)
    return_flight = (
        all_flights[1] if len(all_flights) >= 2 else parse_flight_from_section(volta_section)
    )

    data["period"] = extract_period(text)
    data["airline"] = extract_airline(text)
    data["passengers"] = passengers
    data["carryOnBags"] = carry_on
    data["personalItems"] = personal
    data["outboundFlight"] = outbound
    data["returnFlight"] = return_flight
    data["hotel"] = extract_hotel(text)
    data["mealPlan"] = extract_meal_plan(text)
    data["room"] = extract_room(text)
    data["transferIncluded"] = extract_transfer_included(text)
    data["totalPrice"] = extract_total_price(text)
    data["postDate"] = extract_post_date(text, mode)
    data["destination"] = extract_destination(text, outbound)

    return data
