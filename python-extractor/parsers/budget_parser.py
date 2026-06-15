import re
from datetime import datetime
from decimal import Decimal, ROUND_HALF_UP

from utils.airports import AIRPORT_TO_CITY
from utils.passengers import passenger_summary
from utils.text import normalize_spaces, normalize_text, normalize_time, strip_accents
from parsers.layout.azul_viagens_semantic_builder import build_azul_viagens_semantic_dom
from parsers.regional_text import BUDGET_REGION_ORDER, parser_text_for_item, region_debug_from_items


DATE_PATTERN = r"\d{2}/\d{2}/\d{4}"
PRICE_PATTERN = r"R(?:\$|S)\s*-?\s*(?:\d{1,3}(?:[.\s]\d{3})+|\d+)(?:,\d{2}|\.\d{2})"
PRICE_RE = re.compile(PRICE_PATTERN, re.I)
FLIGHT_RE = re.compile(
    rf"\b([A-Z]{{3}})\s+({DATE_PATTERN})\s+(\d{{1,2}}:\d{{2}})\s*-\s*"
    rf"([A-Z]{{3}})\s+({DATE_PATTERN})\s+(\d{{1,2}}:\d{{2}})\s*-\s*([^\n]+)",
    re.I,
)
DE_PRICE_LABEL_PATTERN = r"pre(?:c|\W)?o\s+total\s+da\s+reserva"
POR_PRICE_LABEL_PATTERN = (
    r"pre(?:c|\W)?o\s+de\s+reserva\s+com\s+codig\w*\s+promocion\w*\s+aplicad\w*"
)
PROMO_PRICE_ALLOWED_CONTEXTS = {"codigo promocional", "codigos promocionais"}
PROMOTIONAL_PRICE_SCOPE_KINDS = {"promo_summary_region", "promotional_label_window"}
COMMERCIAL_PRICE_FIELDS = {"dePrice", "porPrice"}
PRIORITY_PRICE_LABELS = [
    (
        POR_PRICE_LABEL_PATTERN,
        PROMO_PRICE_ALLOWED_CONTEXTS,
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
        "layout": "",
        "sourceType": "",
        "airline": "",
        "destination": "",
        "period": "",
        "passengers": "",
        "passengersCount": 0,
        "passengersLabel": "",
        "adultsCount": 0,
        "childrenCount": 0,
        "infantsCount": 0,
        "passengersTotal": 0,
        "carryOnBags": "",
        "personalItems": "",
        "outboundFlight": empty_flight(),
        "returnFlight": empty_flight(),
        "hotel": "",
        "mealPlan": "",
        "room": "",
        "transferDetected": False,
        "transferIncluded": False,
        "transferIncludedSource": "default",
        "transferDescription": "",
        "transferDescriptionCandidate": "",
        "transferOutboundDateCandidate": "",
        "transferOutboundTimeCandidate": "",
        "transferReturnDateCandidate": "",
        "transferReturnTimeCandidate": "",
        "totalPrice": "",
        "basePackagePrice": None,
        "chargesPrice": None,
        "boardingTaxPrice": None,
        "originalTotalPrice": None,
        "couponPercent": None,
        "couponDiscountValue": None,
        "promotionalBasePrice": None,
        "finalPrice": None,
        "pricePerPerson": None,
        "dePrice": None,
        "porPrice": None,
        "discountAmount": None,
        "usedDiscountCoupon": False,
        "usedCouponDiscount": False,
        "couponCode": "",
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


def normalize_money_ocr(value):
    def replace_money(match):
        is_negative = bool(match.group("lead") or match.group("trail"))
        number = re.sub(r"\s+", "", match.group("number"))
        leading_space = " " if match.group(0)[:1].isspace() else ""
        return f"{leading_space}R$ {'-' if is_negative else ''}{number}"

    return re.sub(
        r"(?i)(?P<lead>-?)\s*(?:R\s*\$|R\$|RS)\s*(?P<trail>-?)\s*(?P<number>\d[\d.\s]*[,.]\d{2})",
        replace_money,
        value or "",
    )


def normalize_budget_text(text):
    text = normalize_text(text)
    text = normalize_money_ocr(text)
    lines = [
        normalize_flight_line_context(normalize_spaces(line))
        for line in text.splitlines()
        if normalize_spaces(line)
    ]
    return "\n".join(lines)


def normalize_for_compare(value):
    value = strip_accents(value or "").lower()
    value = re.sub(r"\bprego\b", "preco", value)
    value = re.sub(r"\bpre[^a-z0-9]?o\b", "preco", value)
    value = re.sub(r"\bpre\s+o\b", "preco", value)
    value = re.sub(r"[^a-z0-9]+", " ", value)
    return normalize_spaces(value)


def normalize_label_text(value):
    value = strip_accents(value or "").lower()
    value = re.sub(r"\bprego\b", "preco", value)
    value = re.sub(r"\bpre[^a-z0-9]?o\b", "preco", value)
    return re.sub(r"\bpre\s+o\b", "preco", value)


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


def is_valid_date_br(value):
    try:
        datetime.strptime(value or "", "%d/%m/%Y")
        return True
    except (TypeError, ValueError):
        return False


def invalid_date_reason(value):
    match = re.fullmatch(r"(\d{2})/(\d{2})/(\d{4})", value or "")
    if not match:
        return "Formato de data invÃ¡lido"

    day = int(match.group(1))
    month = int(match.group(2))
    if day == 0:
        return "Dia invÃ¡lido no OCR"
    if month == 0:
        return "MÃªs invÃ¡lido no OCR"
    if month > 12:
        return "MÃªs invÃ¡lido no OCR"
    if day > 31:
        return "Dia invÃ¡lido no OCR"
    return "Data impossÃ­vel no OCR"


def date_parts(value):
    match = re.fullmatch(r"(\d{2})/(\d{2})/(\d{4})", value or "")
    if not match:
        return None
    return match.group(1), match.group(2), match.group(3)


def valid_dates_from_text(text):
    return [
        match.group(0)
        for match in re.finditer(DATE_PATTERN, text or "")
        if is_valid_date_br(match.group(0))
    ]


def period_bounds(period):
    dates = valid_dates_from_text(period or "")
    if len(dates) >= 2:
        return dates[0], dates[1]
    return "", ""


def detailed_date_evidence(block_text, label):
    pattern = rf"\b{label}\s+({DATE_PATTERN})\s*[-â€“â€”]\s*\d{{1,2}}:\d{{2}}"
    match = re.search(pattern, block_text or "", re.I)
    if match and is_valid_date_br(match.group(1)):
        return match.group(1), normalize_spaces(match.group(0))
    return "", ""


def extract_flight_number(block_text):
    match = re.search(r"\bVoo\s*:?\s*(\d{2,5})\b", block_text or "", re.I)
    return match.group(1) if match else ""


def normalize_and_reconcile_flight_date(
    candidate_date,
    flight_direction,
    flight_block_text,
    package_period,
    hotel_period="",
    departure_line_date="",
    arrival_line_date="",
    reference_dates=None,
):
    debug = {
        "changed": False,
        "invalid": False,
        "from": candidate_date or "",
        "to": candidate_date or "",
        "reason": "",
        "strategy": "",
        "evidence": [],
    }

    if is_valid_date_br(candidate_date):
        return candidate_date, debug

    if candidate_date and not re.fullmatch(DATE_PATTERN, candidate_date):
        return candidate_date, debug

    if candidate_date:
        debug["invalid"] = True
        debug["reason"] = invalid_date_reason(candidate_date)

    direction_index = 0 if flight_direction == "outbound" else 1
    period_start, period_end = period_bounds(package_period)
    hotel_start, hotel_end = period_bounds(hotel_period)

    evidence_candidates = []
    for value, evidence, strategy in [
        (departure_line_date, f"Partida {departure_line_date}", "same-block departure date"),
        (arrival_line_date, f"Chegada {arrival_line_date}", "same-block arrival date"),
    ]:
        if is_valid_date_br(value):
            evidence_candidates.append((value, evidence, strategy))

    for date in valid_dates_from_text(flight_block_text):
        evidence_candidates.append((date, date, "valid date in flight block"))

    if direction_index == 0:
        fallback_chain = [
            (period_start, package_period, "package period start"),
            (hotel_start, hotel_period, "hotel period start"),
        ]
    else:
        fallback_chain = [
            (period_end, package_period, "package period end"),
            (hotel_end, hotel_period, "hotel period end"),
        ]
    for value, evidence, strategy in fallback_chain:
        if is_valid_date_br(value):
            evidence_candidates.append((value, evidence, strategy))

    for date in reference_dates or []:
        if is_valid_date_br(date):
            evidence_candidates.append((date, date, "reference valid date"))

    parts = date_parts(candidate_date)
    if parts:
        day, month, year = parts
        if month == "00":
            same_day = next(
                (
                    item
                    for item in evidence_candidates
                    if date_parts(item[0])
                    and date_parts(item[0])[0] == day
                    and date_parts(item[0])[2] == year
                ),
                None,
            )
            if same_day:
                value, evidence, strategy = same_day
                debug.update(
                    {
                        "changed": True,
                        "to": value,
                        "strategy": f"{strategy} + invalid OCR month correction",
                        "evidence": [evidence],
                    }
                )
                return value, debug

    if evidence_candidates:
        value, evidence, strategy = evidence_candidates[0]
        debug.update(
            {
                "changed": True,
                "to": value,
                "strategy": strategy,
                "evidence": [evidence],
            }
        )
        return value, debug

    debug["to"] = ""
    debug["strategy"] = "invalid date discarded without safe evidence"
    return "", debug


def reconcile_budget_flight_dates(data, text):
    normalized_text = normalize_budget_text(text or "")
    package_period = data.get("period") or extract_period(normalized_text)
    hotel_period = extract_period(normalized_text)
    ida_section = get_between_sections(normalized_text, "Ida", "Volta")
    volta_section = get_between_sections(normalized_text, "Volta")
    all_valid_dates = valid_dates_from_text(normalized_text)
    debug = {
        "enabled": True,
        "invalidDatesFound": [],
        "evidenceUsed": [],
        "corrections": [],
    }

    for flight_key, direction, block_text in [
        ("outboundFlight", "outbound", ida_section),
        ("returnFlight", "return", volta_section),
    ]:
        if not normalize_spaces(block_text or ""):
            continue
        flight = data.get(flight_key) or empty_flight()
        invalid_block_dates = [
            match.group(0)
            for match in re.finditer(DATE_PATTERN, block_text or "")
            if not is_valid_date_br(match.group(0))
        ]
        departure_date, departure_evidence = detailed_date_evidence(block_text, "Partida")
        arrival_date, arrival_evidence = detailed_date_evidence(block_text, "Chegada")
        reconciled_date, date_debug = normalize_and_reconcile_flight_date(
            flight.get("date", ""),
            direction,
            block_text,
            package_period,
            hotel_period=hotel_period,
            departure_line_date=departure_date,
            arrival_line_date=arrival_date,
            reference_dates=all_valid_dates,
        )

        if date_debug["invalid"]:
            debug["invalidDatesFound"].append(
                {
                    "field": f"{flight_key}.date",
                    "value": date_debug["from"],
                    "reason": date_debug["reason"],
                }
            )
        elif invalid_block_dates and is_valid_date_br(flight.get("date", "")):
            for invalid_date in invalid_block_dates:
                debug["invalidDatesFound"].append(
                    {
                        "field": f"{flight_key}.date",
                        "value": invalid_date,
                        "reason": invalid_date_reason(invalid_date),
                    }
                )
                debug["corrections"].append(
                    {
                        "field": f"{flight_key}.date",
                        "from": invalid_date,
                        "to": flight.get("date", ""),
                        "strategy": "same-block departure date + package period",
                    }
                )
        if date_debug["evidence"]:
            debug["evidenceUsed"].extend(date_debug["evidence"])
        if departure_evidence:
            debug["evidenceUsed"].append(departure_evidence)
        if arrival_evidence:
            debug["evidenceUsed"].append(arrival_evidence)
        if package_period:
            debug["evidenceUsed"].append(package_period)
        if date_debug["changed"]:
            debug["corrections"].append(
                {
                    "field": f"{flight_key}.date",
                    "from": date_debug["from"],
                    "to": date_debug["to"],
                    "strategy": date_debug["strategy"],
                }
            )
            flight["date"] = reconciled_date
        elif not is_valid_date_br(flight.get("date", "")):
            flight["date"] = reconciled_date

        flight_number = extract_flight_number(block_text)
        if flight_number and not flight.get("flightNumber"):
            flight["flightNumber"] = flight_number

        data[flight_key] = flight

    debug["evidenceUsed"] = list(dict.fromkeys(item for item in debug["evidenceUsed"] if item))
    return data, debug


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


def is_package_header_line(line):
    return "pacote voo hotel" in normalize_for_compare(line)


def is_initial_package_section_boundary(line, has_passenger_lines):
    if not has_passenger_lines:
        return False

    if is_section_label(line, "Ida") or is_section_label(line, "Volta"):
        return True

    normalized = normalize_for_compare(line)
    if normalized.startswith(("tipo de acomodacao", "quarto", "descricao")):
        return True

    if re.search(rf"\s-\s*{DATE_PATTERN}\s*-\s*{DATE_PATTERN}\s*$", line or "", re.I):
        return True

    return False


def package_initial_sections(text):
    lines = (text or "").splitlines()
    sections = []

    for start_index, line in enumerate(lines):
        if not is_package_header_line(line):
            continue

        section_lines = [line]
        has_passenger_lines = False

        for line in lines[start_index + 1 : start_index + 22]:
            if is_initial_package_section_boundary(line, has_passenger_lines):
                break

            section_lines.append(line)
            if passenger_category_match(line):
                has_passenger_lines = True

        sections.append("\n".join(section_lines))

    return sections


def adult_passenger_match(line):
    normalized = normalize_label_text(line)
    return re.search(
        r"^\W*(?:adulto|aduto|adul[dt]o|adult0)\s*([1-9]\d?)\s*:?",
        normalized,
        re.I,
    )


def passenger_category_match(line):
    normalized = normalize_label_text(line)
    patterns = {
        "adults": r"^\W*(?:adulto|aduto|adul[dt]o|adult0)\s*([1-9]\d?)\s*:?",
        "children": r"^\W*(?:crianca|menor|infantil)\s*([1-9]\d?)\s*:?",
        "infants": r"^\W*(?:bebe|infante|infant)\s*([1-9]\d?)\s*:?",
    }

    for category, pattern in patterns.items():
        match = re.search(pattern, normalized, re.I)
        if match:
            return category, match

    return None


def extract_azul_package_passengers(text):
    sections = package_initial_sections(text)
    numbers = {"adults": set(), "children": set(), "infants": set()}
    matched_lines = []
    matched_by_category = {"adults": [], "children": [], "infants": []}

    for section in sections:
        for line in section.splitlines()[1:]:
            category_match = passenger_category_match(line)
            if not category_match:
                continue

            category, match = category_match
            normalized_line = normalize_spaces(line)
            numbers[category].add(int(match.group(1)))
            matched_lines.append(normalized_line)
            matched_by_category[category].append(normalized_line)

    return {
        "section_found": bool(sections),
        "adultsCount": len(numbers["adults"]),
        "childrenCount": len(numbers["children"]),
        "infantsCount": len(numbers["infants"]),
        "matched_text": "\n".join(dict.fromkeys(matched_lines)),
        "adult_matched_text": "\n".join(dict.fromkeys(matched_by_category["adults"])),
        "children_matched_text": "\n".join(dict.fromkeys(matched_by_category["children"])),
        "infants_matched_text": "\n".join(dict.fromkeys(matched_by_category["infants"])),
    }


def extract_numbered_passenger_lines(text):
    numbers = {"adults": set(), "children": set(), "infants": set()}
    matched_lines = []
    matched_by_category = {"adults": [], "children": [], "infants": []}

    for line in (text or "").splitlines():
        category_match = passenger_category_match(line)
        if not category_match:
            continue

        category, match = category_match
        normalized_line = normalize_spaces(line)
        numbers[category].add(int(match.group(1)))
        matched_lines.append(normalized_line)
        matched_by_category[category].append(normalized_line)

    return {
        "adultsCount": len(numbers["adults"]),
        "childrenCount": len(numbers["children"]),
        "infantsCount": len(numbers["infants"]),
        "matched_text": "\n".join(dict.fromkeys(matched_lines)),
        "adult_matched_text": "\n".join(dict.fromkeys(matched_by_category["adults"])),
        "children_matched_text": "\n".join(dict.fromkeys(matched_by_category["children"])),
        "infants_matched_text": "\n".join(dict.fromkeys(matched_by_category["infants"])),
    }


def passenger_result(
    adults=0,
    children=0,
    infants=0,
    matched_text="",
    strategy="",
    adult_matched_text="",
    children_matched_text="",
    infants_matched_text="",
):
    result = passenger_summary(adults, children, infants)
    result.update(
        {
            "matched_text": matched_text,
            "adult_matched_text": adult_matched_text,
            "children_matched_text": children_matched_text,
            "infants_matched_text": infants_matched_text,
            "strategy": strategy,
        }
    )
    return result


def generic_passenger_result(count, label, matched_text="", strategy=""):
    result = passenger_result(matched_text=matched_text, strategy=strategy)
    result.update(
        {
            "passengers": label,
            "passengersCount": int(count),
            "passengersTotal": int(count),
            "passengersLabel": label,
            "carryOnBags": str(int(count)),
            "personalItems": str(int(count)),
        }
    )
    return result


def extract_explicit_category_counts(text):
    normalized = normalize_label_text(text)
    patterns = {
        "adultsCount": r"\b(\d+)\s+adultos?\b",
        "childrenCount": r"\b(\d+)\s+(?:criancas?|menores?|infantis?)\b",
        "infantsCount": r"\b(\d+)\s+(?:bebes?|infantes?|infants?)\b",
    }
    result = {"adultsCount": 0, "childrenCount": 0, "infantsCount": 0}
    matched = []

    for key, pattern in patterns.items():
        match = re.search(pattern, normalized, re.I)
        if match:
            result[key] = int(match.group(1))
            matched.append(normalize_spaces(text[match.start() : match.end()]))

    return result, ", ".join(matched)


def extract_passengers(text):
    package_result = extract_azul_package_passengers(text)
    if any(package_result[key] for key in ["adultsCount", "childrenCount", "infantsCount"]):
        return passenger_result(
            package_result["adultsCount"],
            package_result["childrenCount"],
            package_result["infantsCount"],
            matched_text=package_result["matched_text"],
            adult_matched_text=package_result["adult_matched_text"],
            children_matched_text=package_result["children_matched_text"],
            infants_matched_text=package_result["infants_matched_text"],
            strategy="Contagem de Adulto/Criança/Bebê N na seção inicial do pacote.",
        )

    numbered_lines = extract_numbered_passenger_lines(text)
    if any(numbered_lines[key] for key in ["adultsCount", "childrenCount", "infantsCount"]):
        return passenger_result(
            numbered_lines["adultsCount"],
            numbered_lines["childrenCount"],
            numbered_lines["infantsCount"],
            matched_text=numbered_lines["matched_text"],
            adult_matched_text=numbered_lines["adult_matched_text"],
            children_matched_text=numbered_lines["children_matched_text"],
            infants_matched_text=numbered_lines["infants_matched_text"],
            strategy="Contagem de linhas Adulto/Criança/Bebê N no OCR.",
        )

    category_counts, category_matched = extract_explicit_category_counts(text)
    if any(category_counts.values()):
        return passenger_result(
            category_counts["adultsCount"],
            category_counts["childrenCount"],
            category_counts["infantsCount"],
            matched_text=category_matched,
            strategy="Fallback por quantidades explícitas de adultos, crianças e bebês no OCR.",
        )

    match = re.search(r"\b(\d+)\s+(passageiros?|pax)\b", text, re.I)
    if match:
        count = int(match.group(1))
        label = f"{count} passageiro" if count == 1 else f"{count} passageiros"
        return generic_passenger_result(
            count,
            label,
            matched_text=normalize_spaces(match.group(0)),
            strategy="Fallback por quantidade explícita de passageiros no OCR, sem categoria identificada.",
        )

    if not package_result["section_found"]:
        titulars = [
            line for line in text.splitlines() if re.search(r"^\W*Titular\s*:", line, re.I)
        ]
        if titulars:
            return passenger_result(
                adults=len(titulars),
                matched_text="\n".join(titulars),
                strategy="Fallback por linha Titular quando não há seção Azul Viagens.",
            )

    return passenger_result(
        matched_text=package_result["matched_text"],
        strategy="Contagem de Adulto/Criança/Bebê N na seção inicial do pacote.",
    )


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
        re.search(
            r"^\W*(?:(?:Adulto|Aduto|Criança|Crianca|Menor|Infantil|Bebê|Bebe|Infante|Infant)\s*\d+|Titular)\s*:",
            line or "",
            re.I,
        )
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

    for line in (text or "").splitlines():
        if "tipo de acomodacao" in normalize_for_compare(line) and ":" in line:
            return canonicalize_meal_plan(line.split(":", 1)[1])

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
    value = re.sub(r"R(?:\$|S)\s*", "R$ ", value, flags=re.I)
    value = re.sub(r"R\$ -\s*", "R$ -", value)
    return value


def parse_price_amount(value, absolute=False):
    match = PRICE_RE.search(value or "")
    if not match:
        return None

    price = match.group(0)
    is_negative = is_negative_price(price)
    number = re.sub(r"R(?:\$|S)|\s|-", "", price, flags=re.I)

    if "," in number:
        number = number.replace(".", "").replace(",", ".")
    elif "." in number:
        parts = number.split(".")
        if len(parts[-1]) == 2:
            number = "".join(parts[:-1]) + "." + parts[-1]
        else:
            number = "".join(parts)

    try:
        amount = float(number)
    except ValueError:
        return None

    amount = -amount if is_negative else amount
    return abs(amount) if absolute else amount


def format_brl_amount(value):
    if value is None:
        return ""

    amount = float(value)
    formatted = f"{abs(amount):,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")
    prefix = "-R$ " if amount < 0 else "R$ "
    return f"{prefix}{formatted}"


def is_negative_price(value):
    return bool(re.search(r"R(?:\$|S)\s*-", value or "", re.I))


def has_context_keyword(value, keywords, allowed_keywords=None):
    allowed_keywords = allowed_keywords or set()
    normalized = normalize_for_compare(value)

    return any(
        keyword in normalized
        for keyword in keywords
        if keyword not in allowed_keywords
    )


def trim_budget_context(value, limit=260):
    return normalize_spaces(re.sub(r"\s+", " ", value or ""))[:limit].strip()


def price_candidate_after_label(
    text,
    label_start,
    label_end,
    allowed_keywords=None,
    allow_negative_as_positive=False,
    stop_patterns=None,
):
    segment = text[label_end : label_end + 600]

    for price_match in PRICE_RE.finditer(segment):
        price = price_match.group(0)
        if is_negative_price(price) and not allow_negative_as_positive:
            continue

        between_label_and_price = segment[: price_match.start()]
        normalized_between = normalize_label_text(between_label_and_price)
        if stop_patterns and any(
            re.search(pattern, normalized_between, re.I) for pattern in stop_patterns
        ):
            return None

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

        normalized_price = normalize_price(price)
        amount = parse_price_amount(
            normalized_price,
            absolute=allow_negative_as_positive,
        )
        if amount is None:
            continue

        price_start = label_end + price_match.start()
        price_end = label_end + price_match.end()
        return {
            "price": normalized_price,
            "amount": amount,
            "matched_text": trim_budget_context(
                text[label_start : label_end + price_match.end()]
            ),
            "label_start": label_start,
            "label_end": label_end,
            "price_start": price_start,
            "price_end": price_end,
        }

    return None


def labeled_price_candidates(
    text,
    label_pattern,
    allowed_keywords=None,
    allow_negative_as_positive=False,
    stop_patterns=None,
):
    normalized_text = normalize_label_text(text)
    candidates = []

    for label_match in re.finditer(label_pattern, normalized_text, re.I):
        candidate = price_candidate_after_label(
            text,
            label_match.start(),
            label_match.end(),
            allowed_keywords=allowed_keywords,
            allow_negative_as_positive=allow_negative_as_positive,
            stop_patterns=stop_patterns,
        )
        if candidate:
            candidates.append(candidate)

    return candidates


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


def annotated_region_body(text, region_name):
    bodies = annotated_region_bodies(text, region_name)
    return bodies[0] if bodies else ""


def annotated_region_bodies(text, region_name):
    pattern = re.compile(
        rf"---\s*REGION:\s*{re.escape(region_name)}\s*---\s*\n(?P<body>.*?)(?=\n---\s*REGION:|\Z)",
        re.I | re.S,
    )
    return [
        match.group("body").strip()
        for match in pattern.finditer(text or "")
        if match.group("body").strip()
    ]


def commercial_price_scope(text):
    return commercial_price_scopes(text)[0]


def commercial_price_scopes(text):
    text = text or ""
    scopes = []
    promo_regions = annotated_region_bodies(text, "promo_summary_region")
    if promo_regions:
        scopes.append(("\n\n".join(promo_regions), "promo_summary_region"))

    normalized_text = normalize_label_text(text)
    por_matches = list(re.finditer(POR_PRICE_LABEL_PATTERN, normalized_text, re.I))
    if not por_matches:
        scopes.append((text, "standalone_or_unknown"))
        return scopes

    por_match = por_matches[-1]
    de_matches = [
        match
        for match in re.finditer(DE_PRICE_LABEL_PATTERN, normalized_text[: por_match.start()], re.I)
    ]
    start = de_matches[-1].start() if de_matches else max(0, por_match.start() - 450)
    end = min(len(text or ""), por_match.end() + 600)
    scopes.append((text[start:end], "promotional_label_window"))
    return scopes


def de_candidate_belongs_to_promotional_pair(text, de_candidate, por_candidate, scope_kind):
    if not de_candidate or not por_candidate:
        return False

    if scope_kind == "promo_summary_region":
        return de_candidate["label_start"] < por_candidate["label_start"]

    if de_candidate["label_start"] > por_candidate["label_start"]:
        return False

    between = text[de_candidate.get("price_end", de_candidate["label_end"]) : por_candidate["label_start"]]
    normalized_between = normalize_for_compare(between)
    blocked_contexts = {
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

    return (
        len(between) <= 260
        and not any(keyword in normalized_between for keyword in blocked_contexts)
    )


def extract_commercial_prices_from_scope(scoped_text, scope_kind):
    de_candidates = labeled_price_candidates(
        scoped_text,
        DE_PRICE_LABEL_PATTERN,
        allow_negative_as_positive=True,
        stop_patterns=[POR_PRICE_LABEL_PATTERN],
    )
    por_candidates = labeled_price_candidates(
        scoped_text,
        POR_PRICE_LABEL_PATTERN,
        allowed_keywords=PROMO_PRICE_ALLOWED_CONTEXTS,
        allow_negative_as_positive=True,
    )

    por_candidate = por_candidates[-1] if por_candidates else None
    de_candidate = None
    discarded_de_candidates = []

    if de_candidates and por_candidate:
        previous_de_candidates = [
            candidate
            for candidate in de_candidates
            if candidate["label_start"] < por_candidate["label_start"]
        ]
        for candidate in reversed(previous_de_candidates):
            if de_candidate_belongs_to_promotional_pair(
                scoped_text,
                candidate,
                por_candidate,
                scope_kind,
            ):
                de_candidate = candidate
                break
            discarded_de_candidates.append(candidate)
    elif de_candidates:
        de_candidate = de_candidates[-1] if scope_kind == "standalone_or_unknown" else None
        if not de_candidate:
            discarded_de_candidates.extend(de_candidates)

    de_price = de_candidate.get("amount") if de_candidate else None
    por_price = por_candidate.get("amount") if por_candidate else None
    explicit_promotional_scope = scope_kind in PROMOTIONAL_PRICE_SCOPE_KINDS

    return {
        "dePrice": de_price,
        "porPrice": por_price,
        "deMatchedText": de_candidate.get("matched_text", "") if de_candidate else "",
        "porMatchedText": por_candidate.get("matched_text", "") if por_candidate else "",
        "scope": scope_kind,
        "explicitPromotionalScope": explicit_promotional_scope,
        "deSource": (
            "PREÇO TOTAL DA RESERVA no bloco promocional inferior"
            if de_candidate and explicit_promotional_scope
            else "PREÇO TOTAL DA RESERVA sem bloco promocional identificado"
            if de_candidate
            else ""
        ),
        "porSource": (
            "PREÇO DE RESERVA COM CÓDIGOS PROMOCIONAIS APLICADA no bloco promocional inferior"
            if por_candidate and explicit_promotional_scope
            else "PREÇO DE RESERVA COM CÓDIGOS PROMOCIONAIS APLICADA sem bloco promocional identificado"
            if por_candidate
            else ""
        ),
        "discardedDeMatchedText": "\n".join(
            candidate.get("matched_text", "") for candidate in discarded_de_candidates
        ),
    }


def commercial_price_empty_result(text):
    scoped_text, scope_kind = commercial_price_scope(text)
    return {
        "dePrice": None,
        "porPrice": None,
        "deMatchedText": "",
        "porMatchedText": "",
        "scope": scope_kind,
        "explicitPromotionalScope": scope_kind in PROMOTIONAL_PRICE_SCOPE_KINDS,
        "deSource": "",
        "porSource": "",
        "discardedDeMatchedText": "",
    }


def extract_commercial_prices(text):
    scoped_results = [
        extract_commercial_prices_from_scope(scoped_text, scope_kind)
        for scoped_text, scope_kind in commercial_price_scopes(text)
    ]

    if not scoped_results:
        return commercial_price_empty_result(text)

    has_promotional_scope = any(
        result.get("explicitPromotionalScope") for result in scoped_results
    )
    eligible_results = (
        [
            result
            for result in scoped_results
            if result.get("explicitPromotionalScope")
        ]
        if has_promotional_scope
        else scoped_results
    )

    de_result = next(
        (result for result in eligible_results if result.get("dePrice") is not None),
        None,
    )
    por_result = next(
        (result for result in eligible_results if result.get("porPrice") is not None),
        None,
    )
    primary_result = de_result or por_result or scoped_results[0]
    discarded = "\n".join(
        result.get("discardedDeMatchedText", "")
        for result in scoped_results
        if result.get("discardedDeMatchedText")
    )

    return {
        "dePrice": de_result.get("dePrice") if de_result else None,
        "porPrice": por_result.get("porPrice") if por_result else None,
        "deMatchedText": de_result.get("deMatchedText", "") if de_result else "",
        "porMatchedText": por_result.get("porMatchedText", "") if por_result else "",
        "scope": primary_result.get("scope", ""),
        "explicitPromotionalScope": has_promotional_scope,
        "deSource": de_result.get("deSource", "") if de_result else "",
        "porSource": por_result.get("porSource", "") if por_result else "",
        "discardedDeMatchedText": discarded,
    }


def extract_discount_amount(text, de_price=None, por_price=None):
    promo_line_re = re.compile(
        r"(?:(?:codigo|cupom)\s+promocional|oferta\w*|desconto)[^\n]{0,140}?"
        rf"({PRICE_PATTERN})",
        re.I,
    )

    for match in promo_line_re.finditer(text or ""):
        amount = parse_price_amount(match.group(1))
        if amount is not None and amount < 0:
            return round(abs(amount), 2)

    if de_price is not None and por_price is not None and de_price > por_price:
        return round(de_price - por_price, 2)

    return None


def extract_discount_coupon(text):
    normalized = normalize_for_compare(text or "")
    used_discount_coupon = any(
        signal in normalized
        for signal in [
            "codigo promocional",
            "cupom promocional",
            "codigos promocionais aplicada",
            "codigos promocionais aplicados",
            "desconto",
        ]
    )
    coupon_match = re.search(
        r"(?:c[oó]digo|cupom)\s+promocional\s*:?\s*(?:\n\s*)?([A-Z0-9_-]{3,})",
        text or "",
        re.I,
    )
    normalized_money_text = normalize_money_ocr(text or "")
    if not coupon_match:
        candidate_coupon_match = re.search(
            rf"\b([A-Z][A-Z0-9_-]{{3,}})\b\s+({PRICE_PATTERN})",
            normalized_money_text,
            re.I,
        )
        if candidate_coupon_match:
            line_start = normalized_money_text.rfind("\n", 0, candidate_coupon_match.start()) + 1
            line_end = normalized_money_text.find("\n", candidate_coupon_match.end())
            if line_end == -1:
                line_end = len(normalized_money_text)
            candidate_line = normalized_money_text[line_start:line_end]
            normalized_line = normalize_for_compare(candidate_line)
            amount = parse_price_amount(candidate_coupon_match.group(2))
            if (
                amount is not None
                and amount < 0
                and not any(
                    blocked in normalized_line
                    for blocked in ["taxa", "imposto", "encargos", "comissao", "preco total", "preco final"]
                )
            ):
                coupon_match = candidate_coupon_match

    coupon_code = coupon_match.group(1).upper() if coupon_match else ""
    if coupon_code:
        used_discount_coupon = True

    return {
        "usedDiscountCoupon": used_discount_coupon,
        "usedCouponDiscount": used_discount_coupon,
        "couponCode": coupon_code,
    }


def extract_destination_from_package_title(text):
    header_text = re.split(
        r"\n\s*(?:(?:Adulto|Aduto|Criança|Crianca|Menor|Infantil|Bebê|Bebe|Infante|Infant)\s*\d+|Titular)\s*:",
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


def has_real_azul_transfer_anchor(value):
    normalized = normalize_for_compare(value or "")
    if re.search(r"\b(?:traslado|translado|transfer|shuttle|receptivo)\b", normalized):
        return True
    if "do aeroporto" in normalized:
        return True
    if "ida e volta do aeroporto" in normalized or "regular ida e volta" in normalized:
        return True
    if re.search(r"\baeroporto\b.{0,80}\bao\b.{0,80}\b(?:hotel|hoteis|pousada|resort)\b", normalized):
        return True
    return False


def is_invalid_transfer_candidate_for_azul_viagens(value):
    normalized = normalize_for_compare(value or "")
    if has_real_azul_transfer_anchor(value):
        return False
    flight_signals = [
        "azul linhas aereas",
        "latam",
        "gol",
        "voo",
        "aviao",
        "classe",
        "operado por",
        "aeroporto internacional",
        "partida",
        "chegada",
    ]
    return any(signal in normalized for signal in flight_signals)


def azul_transfer_candidate_debug(text):
    rejected = []
    detected_lines = []
    for line in [normalize_spaces(line) for line in (text or "").splitlines() if normalize_spaces(line)]:
        normalized = normalize_for_compare(line)
        if has_real_azul_transfer_anchor(line):
            detected_lines.append(line)
        elif (
            "aeroporto" in normalized
            or "voo" in normalized
            or "partida" in normalized
            or "chegada" in normalized
        ) and is_invalid_transfer_candidate_for_azul_viagens(line):
            rejected.append(
                {
                    "value": line,
                    "reason": "Texto identificado como descriÃ§Ã£o de voo, nÃ£o traslado.",
                }
            )
    return {
        "transferDetected": bool(detected_lines),
        "detectedCandidates": detected_lines,
        "rejectedCandidates": rejected,
    }


def extract_transfer_included(text):
    return azul_transfer_candidate_debug(text).get("transferDetected", False)


def is_azul_viagens_pre_coupon_text(text):
    normalized = normalize_for_compare(text or "")
    required = [
        "voo hotel",
        "data de entrada",
        "data de saida",
        "encargos",
        "taxa de embarque",
        "preco total da reserva",
    ]
    if not all(signal in normalized for signal in required):
        return False

    post_coupon_signals = [
        "preco de reserva com codigos promocionais",
        "codigos promocionais aplicada",
        "codigos promocionais aplicados",
    ]
    return not any(signal in normalized for signal in post_coupon_signals)


def is_azul_viagens_coupon_summary_text(text):
    normalized = normalize_for_compare(text or "")
    if "pacote voo hotel" not in normalized:
        return False
    if "preco de reserva com codigos promocionais" in normalized:
        return False
    if "preco total da reserva" not in normalized:
        return False
    has_final_price = "preco final" in normalized
    has_negative_coupon = bool(
        re.search(r"\b[A-Z][A-Z0-9_-]{3,}\b\s+R\$\s*-", normalize_money_ocr(text or ""), re.I)
    )
    return has_final_price and has_negative_coupon


def round_money(value):
    if value is None:
        return None
    return float(Decimal(str(value)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP))


def number_from_percent(value):
    if value is None:
        return None
    text = str(value).strip().replace(",", ".")
    try:
        percent = float(text)
    except ValueError:
        return None
    return percent if percent > 0 else None


def extract_coupon_percent(text):
    patterns = [
        r"\bcoupon\s*percent\s*[:=]\s*(\d+(?:[,.]\d+)?)",
        r"\bcouponpercent\s*[:=]\s*(\d+(?:[,.]\d+)?)",
        r"\bcoupon_percent\s*[:=]\s*(\d+(?:[,.]\d+)?)",
        r"\bpercentual\s+do\s+cupom\s*[:=]?\s*(\d+(?:[,.]\d+)?)",
        r"\bcupom[^\d%\n]{0,40}(\d+(?:[,.]\d+)?)\s*%",
    ]
    for pattern in patterns:
        match = re.search(pattern, text or "", re.I)
        if match:
            return number_from_percent(match.group(1))
    return None


def extract_money_from_labeled_line(text, label_predicate):
    lines = [line for line in (text or "").splitlines()]
    for index, line in enumerate(lines):
        if not label_predicate(normalize_for_compare(line)):
            continue
        window = " ".join(lines[index : index + 3])
        for price_match in PRICE_RE.finditer(window):
            amount = parse_price_amount(price_match.group(0), absolute=True)
            if amount is not None:
                return round_money(amount), normalize_price(price_match.group(0))
    return None, ""


def extract_pre_coupon_prices(text):
    base_price, base_evidence = extract_money_from_labeled_line(
        text,
        lambda line: "data de entrada" in line and "data de saida" in line,
    )
    charges_price, charges_evidence = extract_money_from_labeled_line(
        text,
        lambda line: line.startswith("encargos") or line == "encargos",
    )
    boarding_tax_price, tax_evidence = extract_money_from_labeled_line(
        text,
        lambda line: "taxa de embarque" in line or "imposto" in line,
    )
    original_total_price, total_evidence = extract_money_from_labeled_line(
        text,
        lambda line: "preco total da reserva" in line,
    )

    return {
        "basePackagePrice": base_price,
        "chargesPrice": charges_price,
        "boardingTaxPrice": boarding_tax_price,
        "originalTotalPrice": original_total_price,
        "evidence": {
            "basePackagePrice": base_evidence,
            "chargesPrice": charges_evidence,
            "boardingTaxPrice": tax_evidence,
            "originalTotalPrice": total_evidence,
        },
    }


def extract_first_money_from_line(line, absolute=True):
    for price_match in PRICE_RE.finditer(line or ""):
        amount = parse_price_amount(price_match.group(0), absolute=absolute)
        if amount is not None:
            return round_money(amount), normalize_price(price_match.group(0))
    return None, ""


def extract_coupon_summary_financials(text):
    normalized_text = normalize_money_ocr(text or "")
    normalized_compare = normalize_for_compare(normalized_text)
    result = {
        "layout": "",
        "basePackagePrice": None,
        "couponCode": "",
        "discountAmount": None,
        "chargesPrice": None,
        "boardingTaxPrice": None,
        "originalTotalPrice": None,
        "finalPrice": None,
        "dePrice": None,
        "porPrice": None,
        "usedCouponDiscount": False,
        "evidence": {},
    }

    if "preco de reserva com codigos promocionais" in normalized_compare:
        return result

    for line in normalized_text.splitlines():
        clean_line = normalize_spaces(line)
        normalized = normalize_for_compare(clean_line)
        if not clean_line:
            continue

        amount, evidence = extract_first_money_from_line(clean_line)
        if "pacote voo hotel" in normalized and amount is not None:
            result["basePackagePrice"] = amount
            result["evidence"]["basePackagePrice"] = clean_line
        elif normalized.startswith("encargos") and amount is not None:
            result["chargesPrice"] = amount
            result["evidence"]["chargesPrice"] = clean_line
        elif ("taxa de embarque" in normalized or "imposto" in normalized) and amount is not None:
            result["boardingTaxPrice"] = amount
            result["evidence"]["boardingTaxPrice"] = clean_line
        elif "preco total da reserva" in normalized and amount is not None:
            result["originalTotalPrice"] = amount
            result["dePrice"] = amount
            result["evidence"]["originalTotalPrice"] = clean_line
        elif "preco final" in normalized and amount is not None:
            result["finalPrice"] = amount
            result["porPrice"] = amount
            result["evidence"]["finalPrice"] = clean_line

        coupon_match = re.search(
            rf"\b([A-Z][A-Z0-9_-]{{3,}})\b\s+({PRICE_PATTERN})",
            clean_line,
            re.I,
        )
        if coupon_match and not any(
            blocked in normalized
            for blocked in ["taxa", "imposto", "encargos", "comissao", "preco total", "preco final"]
        ):
            discount = parse_price_amount(coupon_match.group(2))
            if discount is not None and discount < 0:
                result["couponCode"] = coupon_match.group(1).upper()
                result["discountAmount"] = round_money(abs(discount))
                result["usedCouponDiscount"] = True
                result["evidence"]["discountAmount"] = clean_line

    if result["originalTotalPrice"] is not None and result["finalPrice"] is not None:
        result["dePrice"] = result["originalTotalPrice"]
        result["porPrice"] = result["finalPrice"]
    elif result["finalPrice"] is not None and result["porPrice"] is None:
        result["porPrice"] = result["finalPrice"]

    if (
        result["usedCouponDiscount"]
        or result["couponCode"]
    ) and result["originalTotalPrice"] is not None and result["finalPrice"] is not None:
        result["layout"] = "azul_viagens_coupon_summary"

    return result


def apply_coupon_summary_financials(data, text, events=None):
    summary = extract_coupon_summary_financials(text)
    if not summary.get("layout"):
        return data, summary

    data["layout"] = summary["layout"]
    data["sourceType"] = summary["layout"]
    for field in [
        "basePackagePrice",
        "chargesPrice",
        "boardingTaxPrice",
        "originalTotalPrice",
        "finalPrice",
        "dePrice",
        "porPrice",
        "discountAmount",
    ]:
        if summary.get(field) is not None:
            previous = data.get(field)
            data[field] = summary[field]
            if events is not None:
                record_commercial_reconciliation_event(
                    events,
                    field,
                    "overwritten_by_coupon_summary" if budget_has_value(previous) else "filled_from_coupon_summary",
                    previous_value=previous,
                    incoming_value=summary[field],
                    source="azul_viagens_coupon_summary",
                    reason="Resumo financeiro com cupom aplicado tem PreÃ§o total da reserva/PreÃ§o final explÃ­citos.",
                )

    if summary.get("couponCode"):
        data["couponCode"] = summary["couponCode"]
    if summary.get("usedCouponDiscount"):
        data["usedDiscountCoupon"] = True
        data["usedCouponDiscount"] = True
    if summary.get("finalPrice") is not None:
        data["totalPrice"] = format_brl_amount(summary["finalPrice"])

    paying_passengers = int(data.get("adultsCount") or 0) + int(data.get("childrenCount") or 0)
    if paying_passengers > 0 and summary.get("finalPrice") is not None:
        data["pricePerPerson"] = round_money(
            Decimal(str(summary["finalPrice"])) / Decimal(str(paying_passengers))
        )

    return data, summary


def pre_coupon_flight_from_summary_match(match):
    return {
        "date": match.group(5),
        "origin": match.group(1).upper(),
        "originTime": normalize_time(match.group(2)),
        "destination": match.group(3).upper(),
        "destinationTime": normalize_time(match.group(4)),
        "stops": "DIRETO",
        "airline": "Azul",
        "flightNumber": "",
    }


def extract_pre_coupon_flights(text):
    route_re = re.compile(
        rf"\b([A-Z]{{3}})\s+(\d{{1,2}}:\d{{2}})\s*[-–—]\s*"
        rf"([A-Z]{{3}})\s+(\d{{1,2}}:\d{{2}})\s+"
        rf"({DATE_PATTERN})\s*[-–—]\s*({DATE_PATTERN})\b",
        re.I,
    )
    flights = []
    for line in (text or "").splitlines():
        match = route_re.search(normalize_spaces(line))
        if match:
            flights.append(pre_coupon_flight_from_summary_match(match))

    return {
        "outbound": flights[0] if len(flights) >= 1 else empty_flight(),
        "return": flights[1] if len(flights) >= 2 else empty_flight(),
        "candidates": [
            {"role": "outbound" if index == 0 else "return", "flight": flight}
            for index, flight in enumerate(flights[:2])
        ],
    }


def extract_pre_coupon_lodging(text):
    for line in (text or "").splitlines():
        clean_line = normalize_spaces(line)
        if "voo" in normalize_for_compare(clean_line) and "hotel" in normalize_for_compare(clean_line):
            continue
        match = re.match(
            rf"^\W*(?P<hotel>.+?)\s+(?P<checkin>{DATE_PATTERN})\s*[-–—]\s*"
            rf"(?P<checkout>{DATE_PATTERN})(?P<meal>.*)$",
            clean_line,
            re.I,
        )
        if not match:
            continue
        hotel = clean_field_line(match.group("hotel"))
        if not re.search(r"\bhotel\b", normalize_for_compare(hotel)):
            continue
        meal = canonicalize_meal_plan(match.group("meal"))
        checkin = match.group("checkin")
        checkout = match.group("checkout")
        return {
            "hotel": hotel,
            "period": f"{checkin} a {checkout}",
            "mealPlan": meal,
            "checkInDate": checkin,
            "checkOutDate": checkout,
            "evidence": clean_line,
        }

    return {
        "hotel": "",
        "period": "",
        "mealPlan": "",
        "checkInDate": "",
        "checkOutDate": "",
        "evidence": "",
    }


def extract_pre_coupon_transfer(text):
    lines = [normalize_spaces(line) for line in (text or "").splitlines() if normalize_spaces(line)]
    transfer_start = next(
        (
            index
            for index, line in enumerate(lines)
            if has_real_azul_transfer_anchor(line)
        ),
        -1,
    )
    if transfer_start < 0:
        return {
            "transferDetected": False,
            "transferIncluded": False,
            "transferIncludedSource": "default",
            "transferDescription": "",
            "transferDescriptionCandidate": "",
            "evidence": "",
        }

    stop_re = re.compile(r"\b(?:data de entrada|encargos|taxa de embarque|preco total da reserva)\b", re.I)
    block_lines = []
    for line in lines[transfer_start:]:
        if block_lines and stop_re.search(normalize_for_compare(line)):
            break
        block_lines.append(line)

    description = next(
        (
            line
            for line in block_lines
            if has_real_azul_transfer_anchor(line)
        ),
        block_lines[0] if block_lines else "",
    )

    description = clean_field_line(description)
    return {
        "transferDetected": True,
        "transferIncluded": False,
        "transferIncludedSource": "default",
        "transferDescription": description,
        "transferDescriptionCandidate": description,
        "evidence": "\n".join(block_lines),
    }


def extract_pre_coupon_passengers(text):
    normalized = normalize_label_text(text or "")
    counts = {"adults": 0, "children": 0, "infants": 0}
    patterns = {
        "adults": r"\b(\d+)\s+adulto(?:s|\(s\))?\b",
        "children": r"\b(\d+)\s+(?:crianca|criancas|crianca\(s\)|menor|menores)\b",
        "infants": r"\b(\d+)\s+(?:bebe|bebes|bebe\(s\)|infante|infantes)\b",
    }
    matched = []
    for key, pattern in patterns.items():
        match = re.search(pattern, normalized, re.I)
        if match:
            counts[key] = int(match.group(1))
            matched.append(match.group(0))

    result = passenger_summary(counts["adults"], counts["children"], counts["infants"])
    result["matched_text"] = ", ".join(matched)
    return result


def apply_pre_coupon_pricing(data, coupon_percent=None):
    base_price = data.get("basePackagePrice")
    charges_price = data.get("chargesPrice") or 0
    boarding_tax_price = data.get("boardingTaxPrice") or 0
    original_total_price = data.get("originalTotalPrice")
    percent = number_from_percent(coupon_percent)
    if percent is None:
        percent = number_from_percent(data.get("couponPercent"))

    if original_total_price is None and base_price is not None:
        original_total_price = round_money(base_price + charges_price + boarding_tax_price)
        data["originalTotalPrice"] = original_total_price

    if original_total_price is not None:
        data["dePrice"] = original_total_price

    if base_price is None:
        return data

    if percent is None:
        data["couponPercent"] = data.get("couponPercent")
        if original_total_price is not None:
            data["finalPrice"] = original_total_price
            data["totalPrice"] = format_brl_amount(original_total_price)
        return data

    discount = round_money(Decimal(str(base_price)) * Decimal(str(percent)) / Decimal("100"))
    promotional_base = round_money(Decimal(str(base_price)) - Decimal(str(discount)))
    final_price = round_money(Decimal(str(promotional_base)) + Decimal(str(charges_price)) + Decimal(str(boarding_tax_price)))

    data["couponPercent"] = round_money(percent)
    data["couponDiscountValue"] = discount
    data["promotionalBasePrice"] = promotional_base
    data["finalPrice"] = final_price
    data["porPrice"] = final_price
    data["totalPrice"] = format_brl_amount(final_price)
    data["discountAmount"] = round_money((original_total_price or 0) - final_price) if original_total_price is not None else discount
    data["usedDiscountCoupon"] = True
    data["usedCouponDiscount"] = True

    paying_passengers = int(data.get("adultsCount") or 0) + int(data.get("childrenCount") or 0)
    if paying_passengers > 0:
        data["pricePerPerson"] = round_money(Decimal(str(final_price)) / Decimal(str(paying_passengers)))

    return data


def apply_pre_coupon_pricing_from_text(data, text, events=None):
    if data.get("layout") != "azul_viagens_pre_coupon" and data.get("sourceType") != "azul_viagens_pre_coupon" and data.get("basePackagePrice") is None:
        return data

    percent = extract_coupon_percent(text)
    before_por = data.get("porPrice")
    data = apply_pre_coupon_pricing(data, percent)
    if events is not None and percent is not None:
        events.append(
            {
                "field": "porPrice",
                "source": "azul_viagens_pre_coupon_coupon_percent",
                "previous_value": price_debug_value(before_por),
                "incoming_value": price_debug_value(data.get("porPrice")),
                "decision": "recalculated_from_base_charges_taxes_coupon",
            }
        )
    return data


def parse_azul_viagens_pre_coupon(text, mode="ORÇAMENTO", coupon_percent=None):
    normalized_text = normalize_budget_text(text)
    data = empty_budget(mode)
    data["layout"] = "azul_viagens_pre_coupon"
    data["sourceType"] = "azul_viagens_pre_coupon"
    data["airline"] = "Azul"

    prices = extract_pre_coupon_prices(normalized_text)
    for field in ["basePackagePrice", "chargesPrice", "boardingTaxPrice", "originalTotalPrice"]:
        data[field] = prices.get(field)

    flights = extract_pre_coupon_flights(normalized_text)
    data["outboundFlight"] = flights["outbound"]
    data["returnFlight"] = flights["return"]
    if data["outboundFlight"].get("destination"):
        data["destination"] = airport_to_flight_city(data["outboundFlight"].get("destination", ""))

    lodging = extract_pre_coupon_lodging(normalized_text)
    data["hotel"] = lodging["hotel"]
    data["period"] = lodging["period"] or extract_period(normalized_text)
    data["mealPlan"] = lodging["mealPlan"]

    transfer = extract_pre_coupon_transfer(normalized_text)
    data["transferDetected"] = transfer["transferDetected"]
    data["transferIncluded"] = False
    data["transferIncludedSource"] = "default"
    data["transferDescription"] = transfer["transferDescription"]
    data["transferDescriptionCandidate"] = transfer["transferDescriptionCandidate"]

    passengers = extract_pre_coupon_passengers(normalized_text)
    for field in [
        "adultsCount",
        "childrenCount",
        "infantsCount",
        "passengersTotal",
        "passengersCount",
        "passengersLabel",
        "passengers",
        "carryOnBags",
        "personalItems",
    ]:
        data[field] = passengers[field]

    data = apply_pre_coupon_pricing(data, coupon_percent)
    if not data.get("totalPrice") and data.get("originalTotalPrice") is not None:
        data["totalPrice"] = format_brl_amount(data["originalTotalPrice"])
    data, coupon_summary_financials = apply_coupon_summary_financials(data, normalized_text)
    data, date_reconciliation = reconcile_budget_flight_dates(data, normalized_text)

    return {
        "data": data,
        "flightCandidates": flights["candidates"],
        "preCouponDebug": {
            "prices": prices,
            "couponSummaryFinancials": coupon_summary_financials,
            "dateReconciliation": date_reconciliation,
            "lodging": lodging,
            "transfer": transfer,
            "passengers": passengers.get("matched_text", ""),
        },
    }


def detect_source_type(text: str) -> str:
    normalized = normalize_for_compare(text)

    if is_azul_viagens_coupon_summary_text(text):
        return "azul_viagens_coupon_summary"

    if is_azul_viagens_pre_coupon_text(text):
        return "azul_viagens_pre_coupon"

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


def price_debug_value(value):
    if isinstance(value, (int, float)):
        return format_brl_amount(value)
    return value


def values_are_different(current, incoming):
    if isinstance(current, (int, float)) and isinstance(incoming, (int, float)):
        return round(float(current), 2) != round(float(incoming), 2)

    return current != incoming


def record_commercial_reconciliation_event(
    events,
    field,
    action,
    previous_value=None,
    incoming_value=None,
    source="",
    reason="",
):
    if events is None:
        return

    events.append(
        {
            "field": field,
            "action": action,
            "previous_value": price_debug_value(previous_value),
            "incoming_value": price_debug_value(incoming_value),
            "source": source,
            "reason": reason,
        }
    )


def merge_budget_data(
    base,
    incoming,
    prefer_incoming=False,
    reconciliation_events=None,
    source="",
):
    for key, value in incoming.items():
        if key == "mode":
            continue

        if key in {"outboundFlight", "returnFlight"}:
            base[key] = merge_flight(base.get(key, empty_flight()), value)
            continue

        if isinstance(value, bool):
            base[key] = bool(base.get(key)) or value
            continue

        if (
            key in COMMERCIAL_PRICE_FIELDS
            and budget_has_value(base.get(key))
            and budget_has_value(value)
            and values_are_different(base.get(key), value)
        ):
            record_commercial_reconciliation_event(
                reconciliation_events,
                key,
                "overwritten" if prefer_incoming else "kept_existing",
                previous_value=base.get(key),
                incoming_value=value,
                source=source,
                reason=(
                    "prefer_incoming ativo"
                    if prefer_incoming
                    else "merge preservou primeiro valor preenchido antes da reconciliação final"
                ),
            )

        if prefer_incoming and budget_has_value(value):
            base[key] = value
        elif not budget_has_value(base.get(key)) and budget_has_value(value):
            base[key] = value

    return base


def reconcile_final_commercial_prices(data, commercial_prices, events=None):
    scope = commercial_prices.get("scope", "")
    has_promotional_priority = bool(commercial_prices.get("explicitPromotionalScope"))
    de_price = commercial_prices.get("dePrice")
    por_price = commercial_prices.get("porPrice")

    for key, incoming_value in [("dePrice", de_price), ("porPrice", por_price)]:
        current_value = data.get(key)

        if incoming_value is not None:
            if budget_has_value(current_value) and values_are_different(current_value, incoming_value):
                record_commercial_reconciliation_event(
                    events,
                    key,
                    "overwritten_by_promotional_block",
                    previous_value=current_value,
                    incoming_value=incoming_value,
                    source=scope,
                    reason="valor explícito do bloco promocional tem prioridade sobre candidatos anteriores",
                )
            else:
                record_commercial_reconciliation_event(
                    events,
                    key,
                    "preserved_from_promotional_block",
                    previous_value=current_value,
                    incoming_value=incoming_value,
                    source=scope,
                    reason="valor vencedor veio do bloco promocional",
                )

            data[key] = incoming_value
            continue

        if (
            key == "dePrice"
            and has_promotional_priority
            and por_price is not None
            and budget_has_value(current_value)
        ):
            record_commercial_reconciliation_event(
                events,
                key,
                "cleared_non_promotional_candidate",
                previous_value=current_value,
                incoming_value=None,
                source=scope,
                reason="De não foi localizado no bloco promocional; candidato anterior foi descartado",
            )
            data[key] = None

    if por_price is not None and not data.get("totalPrice"):
        data["totalPrice"] = format_brl_amount(por_price)

    if data.get("dePrice") is not None and data.get("porPrice") is not None:
        if data["dePrice"] > data["porPrice"]:
            data["discountAmount"] = round(data["dePrice"] - data["porPrice"], 2)

    return data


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
        "azul_viagens_pre_coupon": parse_azul_viagens_pre_coupon,
        "azul_viagens_coupon_summary": parse_azul_viagens_package,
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


def budget_item_source_type(item):
    if not isinstance(item, dict):
        return "unknown"

    return item.get("parser_source_type") or item.get("source_type") or "unknown"


def budget_source_label(source_type):
    return {
        "azul_viagens_pre_coupon": "Azul Viagens pre-cupom",
        "azul_viagens_coupon_summary": "Azul Viagens com cupom aplicado",
        "azul_viagens_package": "Azul Viagens",
        "smiles_gol_flight": "Smiles/GOL",
        "azul_airline_flight": "Azul Linhas Aéreas",
        "latam_flight": "LATAM",
        "manual_text": "texto colado pelo usuário",
        "ocr_image": "OCR de imagem",
        "pdf_text": "PDF",
        "uploaded_file": "arquivo enviado",
        "unknown": "Origem não identificada",
    }.get(source_type or "", source_type or "")


def source_types_from_budget_items(raw_texts):
    source_types = []

    for item in raw_texts or []:
        source_type = budget_item_source_type(item)
        if source_type not in source_types:
            source_types.append(source_type)

    return source_types


def detected_layout_from_budget_items(raw_texts):
    for item in raw_texts or []:
        if isinstance(item, dict) and item.get("layout"):
            return item.get("layout")

    return ""


def budget_trace_item(
    label,
    value,
    matched_text,
    strategy,
    source_type,
    failure_reason="",
):
    found = budget_has_value(value)
    raw_present = bool(matched_text)
    status = "found" if found else "missed_by_parser" if raw_present else "ocr_miss"

    return {
        "label": label,
        "status": status,
        "error_type": None if found else status.upper(),
        "value": value if found else "",
        "matched_text": matched_text if found else "",
        "candidate_text": "" if found else matched_text,
        "source_type": source_type if found else "",
        "source_label": budget_source_label(source_type) if found else "",
        "raw_present": raw_present,
        "parser_found": found,
        "frontend_received": found,
        "attempted_strategy": strategy,
        "failure_reason": "" if found else failure_reason,
    }


def build_budget_field_trace(text, data, raw_texts=None):
    source_types = source_types_from_budget_items(raw_texts or [])
    source_type = source_types[0] if source_types else detect_source_type(text)
    passenger_data = extract_passengers(text)
    commercial_prices = extract_commercial_prices(text)
    coupon_data = extract_discount_coupon(text)
    passenger_strategy = passenger_data.get(
        "strategy",
        "Contagem de Adulto/Criança/Bebê N na seção inicial do pacote.",
    )
    bag_strategy = "Derivado de adultos + crianças."

    return {
        "adultsCount": budget_trace_item(
            "Adultos",
            data.get("adultsCount"),
            passenger_data.get("adult_matched_text", "") or passenger_data.get("matched_text", ""),
            "Contagem de Adulto N na seção de passageiros.",
            source_type,
            "Não foi localizada contagem segura de adultos.",
        ),
        "childrenCount": budget_trace_item(
            "Crianças",
            data.get("childrenCount"),
            passenger_data.get("children_matched_text", ""),
            "Contagem de Criança N na seção de passageiros.",
            source_type,
            "Não foi localizada contagem segura de crianças.",
        ),
        "infantsCount": budget_trace_item(
            "Bebês",
            data.get("infantsCount"),
            passenger_data.get("infants_matched_text", ""),
            "Contagem de Bebê/Infante N na seção de passageiros.",
            source_type,
            "Não foi localizada contagem segura de bebês.",
        ),
        "passengers": budget_trace_item(
            "Passageiros",
            data.get("passengersLabel") or data.get("passengers"),
            passenger_data.get("matched_text", ""),
            passenger_strategy,
            source_type,
            "Não foi localizada composição segura de passageiros.",
        ),
        "carryOnBags": budget_trace_item(
            "Bagagem de mão",
            data.get("carryOnBags"),
            passenger_data.get("matched_text", ""),
            bag_strategy,
            source_type,
            "Quantidade de passageiros indisponível para derivar bagagem de mão.",
        ),
        "personalItems": budget_trace_item(
            "Mochila ou bolsa",
            data.get("personalItems"),
            passenger_data.get("matched_text", ""),
            bag_strategy,
            source_type,
            "Quantidade de passageiros indisponível para derivar mochila ou bolsa.",
        ),
        "usedDiscountCoupon": budget_trace_item(
            "Cupom usado",
            data.get("usedDiscountCoupon"),
            coupon_data.get("couponCode", "") or ("Código promocional/desconto" if coupon_data.get("usedDiscountCoupon") else ""),
            "Detectado bloco de código promocional/desconto.",
            source_type,
            "Nenhum bloco de código promocional/desconto foi localizado.",
        ),
        "couponCode": budget_trace_item(
            "Código do cupom",
            data.get("couponCode"),
            coupon_data.get("couponCode", ""),
            "Código localizado junto ao bloco promocional.",
            source_type,
            "Código de cupom não localizado com segurança.",
        ),
        "dePrice": budget_trace_item(
            "Valor original / De",
            format_brl_amount(data.get("dePrice")),
            commercial_prices.get("deMatchedText", ""),
            "Extraído do rótulo PREÇO TOTAL DA RESERVA no bloco promocional inferior.",
            source_type,
            "Bloco PREÇO TOTAL DA RESERVA não localizado com valor seguro.",
        ),
        "porPrice": budget_trace_item(
            "Valor promocional / Por",
            format_brl_amount(data.get("porPrice")),
            commercial_prices.get("porMatchedText", ""),
            "Extraído do rótulo PREÇO DE RESERVA COM CÓDIGOS PROMOCIONAIS APLICADA no bloco promocional inferior.",
            source_type,
            "Bloco promocional aplicado não localizado com valor seguro.",
        ),
    }


def build_budget_debug_blocks(text):
    normalized_text = normalize_budget_text(text)
    ida_section = get_between_sections(normalized_text, "Ida", "Volta")
    volta_section = get_between_sections(normalized_text, "Volta")
    commercial_prices = extract_commercial_prices(normalized_text)
    summary = "\n".join(
        part
        for part in [
            commercial_prices.get("deMatchedText", ""),
            commercial_prices.get("porMatchedText", ""),
        ]
        if part
    )

    return {
        "summary": summary,
        "outbound": ida_section[:1600],
        "return": volta_section[:1600],
    }


def build_budget_semantic_dom(raw_text):
    try:
        return build_azul_viagens_semantic_dom(raw_text or "")
    except Exception as exc:
        return {
            "enabled": False,
            "sourceType": "azul_viagens",
            "warnings": [f"semantic_dom_error: {exc}"],
            "blocksBuilt": [],
            "fieldsExtracted": [],
            "fieldsFromFallback": [],
            "discardedCandidates": [],
            "confidenceByField": {},
        }


def semantic_budget_block(dom, role):
    if hasattr(dom, "get_block"):
        return dom.get_block(role)
    return None


def fill_budget_field_from_semantic(data, field, value, events, source_block):
    if budget_has_value(data.get(field)):
        return
    if not budget_has_value(value):
        return
    data[field] = value
    events.append(
        {
            "field": field,
            "source": f"semantic_dom.{source_block}",
            "incoming_value": price_debug_value(value),
            "decision": "filled_empty_field",
        }
    )


def fill_budget_flight_from_semantic(data, flight_key, fields, events, source_block):
    flight = data.get(flight_key) or empty_flight()
    changed = False
    for field in ["date", "airline", "origin", "originTime", "destination", "destinationTime", "stops", "flightNumber"]:
        value = fields.get(field)
        if budget_has_value(flight.get(field)) or not budget_has_value(value):
            continue
        flight[field] = value
        changed = True
        events.append(
            {
                "field": f"{flight_key}.{field}",
                "source": f"semantic_dom.{source_block}",
                "incoming_value": price_debug_value(value),
                "decision": "filled_empty_nested_field",
            }
        )
    if changed:
        data[flight_key] = flight


def apply_budget_semantic_fallbacks(data, semantic_dom, events):
    if not hasattr(semantic_dom, "get_block"):
        return data

    passenger_block = semantic_budget_block(semantic_dom, "passenger_block") or semantic_budget_block(
        semantic_dom, "passenger_summary_block"
    )
    if passenger_block and passenger_block.fields and not data.get("passengersTotal"):
        for field in [
            "adultsCount",
            "childrenCount",
            "infantsCount",
            "passengersTotal",
            "passengersCount",
            "passengersLabel",
            "carryOnBags",
            "personalItems",
        ]:
            if field in passenger_block.fields:
                data[field] = passenger_block.fields[field]
        data["passengers"] = passenger_block.fields.get("passengersLabel", data.get("passengers", ""))
        events.append(
            {
                "field": "passengers",
                "source": "semantic_dom.passenger_block",
                "incoming_value": data.get("passengersLabel", ""),
                "decision": "recomposed_passenger_summary",
            }
        )

    header_block = semantic_budget_block(semantic_dom, "package_header_block")
    if header_block:
        fill_budget_field_from_semantic(
            data,
            "period",
            header_block.fields.get("period"),
            events,
            "package_header_block",
        )

    lodging_block = semantic_budget_block(semantic_dom, "lodging_block") or semantic_budget_block(
        semantic_dom, "lodging_summary_block"
    )
    if lodging_block:
        fill_budget_field_from_semantic(data, "hotel", lodging_block.fields.get("hotel"), events, "lodging_block")
        fill_budget_field_from_semantic(data, "room", lodging_block.fields.get("room"), events, "lodging_block")
        fill_budget_field_from_semantic(data, "mealPlan", lodging_block.fields.get("mealPlan"), events, "lodging_block")
        fill_budget_field_from_semantic(data, "period", lodging_block.fields.get("period"), events, "lodging_block")

    flight_block = semantic_budget_block(semantic_dom, "flight_block")
    if flight_block:
        outbound_block = flight_block.get_child("outbound_flight_block")
        return_block = flight_block.get_child("return_flight_block")
        if outbound_block:
            fill_budget_flight_from_semantic(data, "outboundFlight", outbound_block.fields, events, "outbound_flight_block")
        if return_block:
            fill_budget_flight_from_semantic(data, "returnFlight", return_block.fields, events, "return_flight_block")

    flight_summary_block = semantic_budget_block(semantic_dom, "flight_summary_block")
    if flight_summary_block:
        outbound_block = flight_summary_block.get_child("outbound_flight_block")
        return_block = flight_summary_block.get_child("return_flight_block")
        if outbound_block:
            fill_budget_flight_from_semantic(data, "outboundFlight", outbound_block.fields, events, "outbound_flight_block")
        if return_block:
            fill_budget_flight_from_semantic(data, "returnFlight", return_block.fields, events, "return_flight_block")

    price_block = semantic_budget_block(semantic_dom, "price_block")
    coupon_block = semantic_budget_block(semantic_dom, "coupon_block")
    if price_block:
        fill_budget_field_from_semantic(data, "dePrice", price_block.fields.get("dePrice"), events, "price_block")
        fill_budget_field_from_semantic(data, "porPrice", price_block.fields.get("porPrice"), events, "price_block")
        fill_budget_field_from_semantic(data, "totalPrice", price_block.fields.get("finalPrice"), events, "price_block")

    pre_coupon_price_block = semantic_budget_block(semantic_dom, "pre_coupon_price_block")
    if pre_coupon_price_block:
        for field in [
            "basePackagePrice",
            "chargesPrice",
            "boardingTaxPrice",
            "originalTotalPrice",
        ]:
            fill_budget_field_from_semantic(
                data,
                field,
                pre_coupon_price_block.fields.get(field),
                events,
                "pre_coupon_price_block",
            )
        if data.get("layout") != "azul_viagens_pre_coupon":
            data["layout"] = "azul_viagens_pre_coupon"
            data["sourceType"] = "azul_viagens_pre_coupon"
    if coupon_block and coupon_block.fields.get("usedCouponDiscount"):
        data["usedCouponDiscount"] = True
        data["usedDiscountCoupon"] = True
        if coupon_block.fields.get("couponCode") and not data.get("couponCode"):
            data["couponCode"] = coupon_block.fields["couponCode"]

    transfer_block = semantic_budget_block(semantic_dom, "transfer_block") or semantic_budget_block(
        semantic_dom, "transfer_summary_block"
    )
    transfer_detected = bool(
        transfer_block
        and (
            transfer_block.fields.get("transferDetected")
            or transfer_block.fields.get("transferDescription")
            or transfer_block.fields.get("transferDescriptionCandidate")
        )
    )
    if transfer_detected:
        data["transferDetected"] = True
        data["transferIncluded"] = False
        data["transferIncludedSource"] = "default"
        description = transfer_block.fields.get("transferDescription") or transfer_block.fields.get(
            "transferDescriptionCandidate"
        )
        if description:
            if not data.get("transferDescription"):
                data["transferDescription"] = description
            if not data.get("transferDescriptionCandidate"):
                data["transferDescriptionCandidate"] = description
        events.append(
            {
                "field": "transferDetected",
                "source": "semantic_dom.transfer_block",
                "incoming_value": True,
                "decision": "detected_without_auto_include",
            }
        )

    return data


def build_budget_debug(
    raw_text,
    data,
    raw_texts=None,
    commercial_prices=None,
    reconciliation_events=None,
    date_reconciliation=None,
    financial_debug=None,
):
    source_types = source_types_from_budget_items(raw_texts or [])
    regions = region_debug_from_items(raw_texts or [])
    source_type = (
        data.get("sourceType")
        or data.get("layout")
        or next((item for item in source_types if item != "unknown"), "")
        or detect_source_type(raw_text)
    )
    commercial_prices = commercial_prices or extract_commercial_prices(raw_text or "")
    reconciliation_events = reconciliation_events or []
    date_reconciliation = date_reconciliation or {"enabled": True, "invalidDatesFound": [], "evidenceUsed": [], "corrections": []}
    financial_debug = financial_debug or extract_coupon_summary_financials(raw_text or "")
    transfer_debug = azul_transfer_candidate_debug(raw_text or "")
    semantic_dom = build_budget_semantic_dom(raw_text or "")

    return {
        "source_type": source_type,
        "source_types": source_types,
        "source_labels": [budget_source_label(item) for item in source_types],
        "detected_layout": detected_layout_from_budget_items(raw_texts or []),
        "regions": regions,
        "regional_strategy": "regional_ocr" if regions else "full_ocr",
        "detected_airline": data.get("airline", ""),
        "raw_text_original": raw_text or "",
        "normalized_text": normalize_budget_text(raw_text or ""),
        "semanticDom": semantic_dom.to_dict() if hasattr(semantic_dom, "to_dict") else semantic_dom,
        "dateReconciliation": date_reconciliation,
        "transferDebug": transfer_debug,
        "financialDebug": {
            "layout": financial_debug.get("layout", ""),
            "packageBasePrice": financial_debug.get("basePackagePrice"),
            "couponCode": financial_debug.get("couponCode", ""),
            "discountAmount": financial_debug.get("discountAmount"),
            "chargesPrice": financial_debug.get("chargesPrice"),
            "boardingTaxPrice": financial_debug.get("boardingTaxPrice"),
            "originalTotalPrice": financial_debug.get("originalTotalPrice"),
            "finalPrice": financial_debug.get("finalPrice"),
            "dePrice": financial_debug.get("dePrice"),
            "porPrice": financial_debug.get("porPrice"),
            "evidence": financial_debug.get("evidence", {}),
        },
        "blocks": build_budget_debug_blocks(raw_text or ""),
        "field_trace": build_budget_field_trace(raw_text or "", data, raw_texts=raw_texts),
        "parser_debug": {
            "commercial_price_scope": commercial_prices.get("scope", ""),
            "de_price_source": commercial_prices.get("deSource", ""),
            "por_price_source": commercial_prices.get("porSource", ""),
            "commercial_price_winner": {
                "dePrice": format_brl_amount(data.get("dePrice")),
                "porPrice": format_brl_amount(data.get("porPrice")),
                "scope": commercial_prices.get("scope", ""),
                "deMatchedText": commercial_prices.get("deMatchedText", ""),
                "porMatchedText": commercial_prices.get("porMatchedText", ""),
            },
            "commercial_price_reconciliation_events": reconciliation_events,
            "discarded_de_candidate": (
                "Candidato descartado para De: preço total da reserva do resumo financeiro, "
                "pois a prioridade do campo De pertence ao bloco promocional."
                if commercial_prices.get("discardedDeMatchedText")
                else ""
            ),
            "discarded_de_candidate_text": commercial_prices.get(
                "discardedDeMatchedText",
                "",
            ),
        },
    }


def parse_budget_multisource(raw_texts, message="", mode="ORÇAMENTO"):
    data = empty_budget(mode)
    all_candidates = []
    reconciliation_events = []
    combined_text_for_airline = "\n".join(
        [
            item.get("raw_text", "") if isinstance(item, dict) else str(item or "")
            for item in raw_texts
        ]
        + [message or ""]
    )
    combined_text_for_debug = "\n".join(
        [parser_text_for_item(item, order=BUDGET_REGION_ORDER) for item in raw_texts]
        + [message or ""]
    )

    for item in raw_texts:
        text = (
            parser_text_for_item(item, order=BUDGET_REGION_ORDER)
            if isinstance(item, dict)
            else str(item or "")
        )
        source_type = ""
        if isinstance(item, dict):
            source_type = item.get("parser_source_type", "")
            if not source_type and item.get("source_type") not in {
                "manual_text",
                "ocr_image",
                "pdf_text",
                "uploaded_file",
            }:
                source_type = item.get("source_type", "")

        source_type = source_type or detect_source_type(text)
        parser = parser_for_source(source_type)

        if source_type in {"azul_viagens_pre_coupon", "azul_viagens_coupon_summary", "azul_viagens_package", "unknown"}:
            parsed = parser(text, mode)
        else:
            parsed = parser(text)

        parsed_data = parsed.get("data", empty_budget(mode))
        candidates = parsed.get("flightCandidates", [])
        all_candidates.extend(candidates)
        data = merge_budget_data(
            data,
            parsed_data,
            reconciliation_events=reconciliation_events,
            source=source_type,
        )

        for candidate in candidates:
            assign_flight_candidate(data, candidate)

    if message.strip():
        parsed_message = parse_generic_flight_text(message, mode)
        data = merge_budget_data(
            data,
            parsed_message.get("data", {}),
            prefer_incoming=True,
            reconciliation_events=reconciliation_events,
            source="manual_message",
        )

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
    final_commercial_prices = extract_commercial_prices(combined_text_for_debug)
    data = reconcile_final_commercial_prices(
        data,
        final_commercial_prices,
        events=reconciliation_events,
    )
    final_coupon = extract_discount_coupon(combined_text_for_debug)
    if (
        final_coupon["usedDiscountCoupon"]
        or (
            final_commercial_prices.get("dePrice") is not None
            and final_commercial_prices.get("porPrice") is not None
        )
    ):
        data["usedDiscountCoupon"] = True
        data["usedCouponDiscount"] = True
    if final_coupon["couponCode"]:
        data["couponCode"] = final_coupon["couponCode"]
    semantic_dom = build_budget_semantic_dom(combined_text_for_debug)
    data = apply_budget_semantic_fallbacks(
        data,
        semantic_dom,
        reconciliation_events,
    )
    data = apply_pre_coupon_pricing_from_text(
        data,
        combined_text_for_debug,
        events=reconciliation_events,
    )
    data, coupon_summary_financials = apply_coupon_summary_financials(
        data,
        combined_text_for_debug,
        events=reconciliation_events,
    )
    data, date_reconciliation = reconcile_budget_flight_dates(
        data,
        combined_text_for_debug,
    )
    data["_debug"] = build_budget_debug(
        combined_text_for_debug,
        data,
        raw_texts=raw_texts,
        commercial_prices=final_commercial_prices,
        reconciliation_events=reconciliation_events,
        date_reconciliation=date_reconciliation,
        financial_debug=coupon_summary_financials,
    )
    return data


def parse_budget_text(text, mode="ORÇAMENTO"):
    text = normalize_budget_text(text)
    data = empty_budget(mode)

    if not text:
        return data

    passenger_data = extract_passengers(text)
    commercial_prices = extract_commercial_prices(text)
    coupon_data = extract_discount_coupon(text)
    discount_amount = extract_discount_amount(
        text,
        commercial_prices.get("dePrice"),
        commercial_prices.get("porPrice"),
    )
    ida_section = get_between_sections(text, "Ida", "Volta")
    volta_section = get_between_sections(text, "Volta")
    all_flights = find_all_flight_lines(text)
    outbound = all_flights[0] if len(all_flights) >= 1 else parse_flight_from_section(ida_section)
    return_flight = (
        all_flights[1] if len(all_flights) >= 2 else parse_flight_from_section(volta_section)
    )

    data["period"] = extract_period(text)
    data["airline"] = extract_airline(text)
    data["passengers"] = passenger_data["passengers"]
    data["passengersCount"] = passenger_data["passengersCount"]
    data["passengersLabel"] = passenger_data["passengersLabel"]
    data["adultsCount"] = passenger_data["adultsCount"]
    data["childrenCount"] = passenger_data["childrenCount"]
    data["infantsCount"] = passenger_data["infantsCount"]
    data["passengersTotal"] = passenger_data["passengersTotal"]
    data["carryOnBags"] = passenger_data["carryOnBags"]
    data["personalItems"] = passenger_data["personalItems"]
    data["outboundFlight"] = outbound
    data["returnFlight"] = return_flight
    data["hotel"] = extract_hotel(text)
    data["mealPlan"] = extract_meal_plan(text)
    data["room"] = extract_room(text)
    data["transferDetected"] = extract_transfer_included(text)
    data["transferIncluded"] = False
    data["transferIncludedSource"] = "default"
    data["totalPrice"] = extract_total_price(text)
    if commercial_prices.get("porPrice") is not None and not data["totalPrice"]:
        data["totalPrice"] = format_brl_amount(commercial_prices["porPrice"])
    data["dePrice"] = commercial_prices.get("dePrice")
    data["porPrice"] = commercial_prices.get("porPrice")
    data["discountAmount"] = discount_amount
    data["usedDiscountCoupon"] = bool(
        coupon_data["usedDiscountCoupon"]
        or (
            commercial_prices.get("dePrice") is not None
            and commercial_prices.get("porPrice") is not None
        )
    )
    data["usedCouponDiscount"] = data["usedDiscountCoupon"]
    data["couponCode"] = coupon_data["couponCode"]
    data["postDate"] = extract_post_date(text, mode)
    data["destination"] = extract_destination(text, outbound)
    data, _coupon_summary_financials = apply_coupon_summary_financials(data, text)
    data, _date_reconciliation = reconcile_budget_flight_dates(data, text)

    return data
