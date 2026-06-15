import re
import unicodedata
from decimal import Decimal, InvalidOperation

from utils.passengers import passenger_summary
from utils.text import normalize_spaces, normalize_time

from .layout_blocks import (
    FLIGHT_BLOCK,
    LODGING_BLOCK,
    OUTBOUND_FLIGHT,
    POLICY_BLOCK,
    PRICE_BLOCK,
    RETURN_FLIGHT,
    ROUTE,
    TRANSFER_BLOCK,
)
from .ocr_tokens import normalize_ocr_tokens
from .semantic_dom import SemanticBlock, SemanticLayoutDom


MONTHS = {
    "jan": "01",
    "janeiro": "01",
    "fev": "02",
    "fevereiro": "02",
    "mar": "03",
    "marco": "03",
    "marco": "03",
    "abr": "04",
    "abril": "04",
    "mai": "05",
    "maio": "05",
    "jun": "06",
    "junho": "06",
    "jul": "07",
    "julho": "07",
    "ago": "08",
    "aga": "08",
    "agosto": "08",
    "set": "09",
    "setembro": "09",
    "out": "10",
    "outubro": "10",
    "nov": "11",
    "novembro": "11",
    "dez": "12",
    "dezembro": "12",
}

TEXT_DATE_RE = re.compile(
    r"(?:(?:seg|ter|qua|qui|sex|sab|s[aá]b|dom)\.?,?\s*)?"
    r"(\d{1,2})(?:\s+de)?\s+([A-Za-zÀ-ÿçÇ]{3,9})\.?(?:\s+de)?\s*(20\d{2})?",
    re.I,
)
NUMERIC_DATE_RE = re.compile(r"\b(\d{1,2})/(\d{1,2})(?:/(\d{2,4}))?\b")


def _strip_accents(value):
    normalized = unicodedata.normalize("NFD", value or "")
    return "".join(char for char in normalized if unicodedata.category(char) != "Mn")


def _compare(value):
    value = _strip_accents(value or "").lower()
    value = re.sub(r"[^a-z0-9]+", " ", value)
    return normalize_spaces(value)


def _clean_line(value):
    return normalize_spaces(str(value or "").strip(" -:|"))


def clean_hotel_name(value):
    tokens = []
    for token in normalize_spaces(value or "").split():
        normalized = _compare(token)
        if re.fullmatch(r"\d+", normalized):
            continue
        if normalized in {"xk", "kk", "kkk", "kkkk", "kkkkk", "kak", "a"}:
            continue
        if re.fullmatch(r"k{2,5}|xk|kak|[*★â˜…]{1,5}", normalized):
            continue
        tokens.append(token)
    cleaned = normalize_spaces(" ".join(tokens))
    cleaned = re.sub(r"(?i)\b(?:ver|over)\s+mapa\b.*$", "", cleaned).strip()
    return normalize_spaces(cleaned)


def _lines(text):
    return [_clean_line(line) for line in (text or "").splitlines() if _clean_line(line)]


def _month(value):
    return MONTHS.get(_compare(value).split(" ")[0], "")


def _year(value):
    if not value:
        return ""
    value = str(value)
    return f"20{value}" if len(value) == 2 else value


def _date_from_match(match, fallback_year=""):
    month = _month(match.group(2))
    year = _year(match.group(3) or fallback_year)
    if not month or not year:
        return ""
    return f"{int(match.group(1)):02d}/{month}/{year}"


def normalize_date(value, fallback_year=""):
    numeric = NUMERIC_DATE_RE.search(value or "")
    if numeric:
        year = _year(numeric.group(3) or fallback_year)
        if year:
            return f"{int(numeric.group(1)):02d}/{int(numeric.group(2)):02d}/{year}"
    textual = TEXT_DATE_RE.search(value or "")
    return _date_from_match(textual, fallback_year) if textual else ""


def extract_dates(value, fallback_year=""):
    dates = []
    for numeric in NUMERIC_DATE_RE.finditer(value or ""):
        year = _year(numeric.group(3) or fallback_year)
        if year:
            dates.append(f"{int(numeric.group(1)):02d}/{int(numeric.group(2)):02d}/{year}")
    if dates:
        return dates
    for textual in TEXT_DATE_RE.finditer(value or ""):
        date = _date_from_match(textual, fallback_year)
        if date:
            dates.append(date)
    return dates


def extract_year(text):
    match = re.search(r"\b(20\d{2})\b", text or "")
    return match.group(1) if match else ""


def parse_money(value):
    value = re.sub(r"(?i)(?:r\s*\$|rs)", "", value or "")
    value = re.sub(r"[^\d,.]", "", value)
    if not value:
        return None
    if "," in value:
        integer, decimal = value.rsplit(",", 1)
        integer = re.sub(r"\D", "", integer) or "0"
        decimal = re.sub(r"\D", "", decimal)[:2].ljust(2, "0")
    else:
        integer = re.sub(r"\D", "", value)
        decimal = "00"
    try:
        return Decimal(f"{integer}.{decimal}")
    except InvalidOperation:
        return None


def price_candidates_from_line(value):
    candidates = []
    money_patterns = [
        r"(?:r\s*\$|rs)\s*\d{1,3}(?:[.\s]\d{3})+(?:,\d{2})?",
        r"(?:r\s*\$|rs)\s*\d+(?:,\d{2})?",
        r"\b\d{1,3}(?:[.\s]\d{3})+(?:,\d{2})?\b",
    ]
    for pattern in money_patterns:
        for match in re.finditer(pattern, value or "", re.I):
            parsed = parse_money(match.group(0))
            if parsed is not None:
                candidates.append((parsed, match.group(0)))
    return candidates


def normalize_airline(value):
    normalized = _compare(value)
    if "latam" in normalized:
        return "LATAM"
    if "gol" in normalized or "smiles" in normalized:
        return "GOL"
    if "azul" in normalized:
        return "Azul"
    return ""


def normalize_stops(value):
    raw_value = value or ""
    normalized = _compare(value)
    count_match = re.search(r"\b(\d+)\s*(?:escala|escalas|parada|paradas|conexao|conexoes)\b", normalized)
    if count_match:
        count = count_match.group(1)
        noun = "ESCALA" if "escala" in count_match.group(0) or "conex" in count_match.group(0) else "PARADA"
        if count != "1":
            noun += "S"
        return f"{count} {noun}"
    if (
        "direto" in normalized
        or "sem escala" in normalized
        or re.search(r"\b(?:diet|dueto|bueto|beto|dieto)\b", normalized)
    ):
        return "DIRETO"
    if re.search(r"\b(?:t|l|i)?escala\b|\b(?:\+|1)\s*escala\b", normalized):
        return "1 ESCALA"
    if re.search(r"\b[A-Z]{3}\b[^\n]{0,40}\b(?:4|1|l|i|t)\s+la\b[^\n]{0,40}\b[A-Z]{3}\b", raw_value):
        return "1 ESCALA"
    if "escala" in normalized or "parada" in normalized or "conex" in normalized:
        return "1 ESCALA"
    return ""


def extract_iatas(lines):
    codes = []
    for line in lines:
        for code in re.findall(r"\b[A-Z]{3}\b", line):
            if code in {"GOL", "TAP"} and normalize_airline(line):
                continue
            codes.append(code)
    return codes


def valid_time(value):
    match = re.fullmatch(r"(\d{1,2}):(\d{2})", value or "")
    if not match:
        return ""
    hour = int(match.group(1))
    minute = int(match.group(2))
    if hour > 23 or minute > 59:
        return ""
    return normalize_time(value)


def extract_times(lines):
    times = []
    for line in lines:
        for time in re.findall(r"\b\d{1,2}:\d{2}\b", line):
            normalized = valid_time(time)
            if normalized:
                times.append(normalized)
    return times


def first_index(lines, predicate, start=0):
    for index in range(start, len(lines)):
        if predicate(lines[index]):
            return index
    return -1


def route_from_lines(lines):
    for line in lines:
        if _compare(line) in {"ida", "volta"}:
            break
        parts = re.split(r"\s+-\s+", line, maxsplit=1)
        if len(parts) != 2:
            continue
        if re.search(r"\d|r\s*\$|total|tarifa|comissao|aeroporto|pousada|hotel", _compare(line), re.I):
            continue
        origin, destination = [_clean_line(part) for part in parts]
        if origin and destination:
            return origin, destination, line
    return "", "", ""


SAFE_CITY_IATA = {
    "belo horizonte": "CNF",
    "confins": "CNF",
    "porto alegre": "POA",
    "recife": "REC",
    "florianopolis": "FLN",
    "brasilia": "BSB",
    "maceio": "MCZ",
    "porto seguro": "BPS",
    "navegantes": "NVT",
    "uberlandia": "UDI",
}


def city_to_safe_iata(value):
    normalized = _compare(value)
    for city, iata in SAFE_CITY_IATA.items():
        if city in normalized:
            return iata
    return ""


def correct_iata_from_route(code, city):
    normalized_code = (code or "").upper()
    expected = city_to_safe_iata(city)
    if not expected:
        return normalized_code
    if normalized_code in {expected, ""}:
        return expected
    if expected == "CNF" and normalized_code in {"CHE", "CHF", "CNE", "ENF", "OENF"}:
        return "CNF"
    return normalized_code


def block_text(lines, start, end=None):
    if start < 0:
        return ""
    return "\n".join(lines[start:end if end is not None else len(lines)])


def build_price_block(lines):
    total_index = first_index(lines, lambda line: "total" in _compare(line))
    if total_index < 0:
        return None
    end_index = first_index(
        lines,
        lambda line: _compare(line).startswith("tarifa")
        or _compare(line).startswith("comissao")
        or _compare(line).startswith("detalhe da compra"),
        total_index + 1,
    )
    if end_index < 0:
        end_index = min(len(lines), total_index + 3)
    elif "detalhe da compra" not in _compare(lines[end_index]):
        end_index += 1
    window = lines[max(0, total_index - 1): end_index]
    ranked = []
    for index, line in enumerate(window):
        normalized = _compare(line)
        if any(term in normalized for term in ["impostos", "taxas", "encargos", "desconto", "comissao"]):
            penalty = -2
        else:
            penalty = 0
        absolute_index = max(0, total_index - 1) + index
        for parsed, raw in price_candidates_from_line(line):
            distance = abs(absolute_index - total_index)
            score = 100 - (distance * 10) + penalty
            if absolute_index == total_index:
                score += 25
            if absolute_index > total_index:
                score += 12
            if Decimal("100") <= parsed <= Decimal("100000"):
                score += 8
            ranked.append((score, parsed, line, raw))
    ranked = sorted(ranked, key=lambda item: item[0], reverse=True)
    value = ranked[0][1] if ranked else None
    evidence = [ranked[0][2]] if ranked else []
    fields = {}
    if value is not None:
        fields["totalPrice"] = float(value)
    return SemanticBlock(
        role=PRICE_BLOCK,
        text="\n".join(window),
        confidence=0.95 if value is not None else 0.65,
        fields=fields,
        evidence={"totalPrice": evidence} if evidence else {},
    )


def build_flight_block(lines, fallback_year):
    ida_index = first_index(lines, lambda line: _compare(line) == "ida")
    volta_index = first_index(lines, lambda line: _compare(line) == "volta", ida_index + 1 if ida_index >= 0 else 0)
    if ida_index < 0 or volta_index <= ida_index:
        return None

    lodging_start = first_index(
        lines,
        lambda line: re.match(r"^(?:pousada|hotel|resort)\b", _compare(line)) or "check in" in _compare(line),
        volta_index + 1,
    )
    flight_lines = lines[:lodging_start if lodging_start >= 0 else len(lines)]
    origin_commercial, destination_commercial, route_evidence = route_from_lines(flight_lines)
    outbound_lines = lines[ida_index + 1:volta_index]
    return_lines = lines[volta_index + 1:lodging_start if lodging_start >= 0 else len(lines)]

    outbound = parse_flight_segment(outbound_lines, fallback_year)
    inbound = parse_flight_segment(return_lines, fallback_year)
    if origin_commercial:
        outbound["origin"] = correct_iata_from_route(outbound.get("origin", ""), origin_commercial)
        inbound["destination"] = correct_iata_from_route(inbound.get("destination", ""), origin_commercial)
    if destination_commercial:
        outbound["destination"] = correct_iata_from_route(outbound.get("destination", ""), destination_commercial)
        inbound["origin"] = correct_iata_from_route(inbound.get("origin", ""), destination_commercial)
    has_flight_evidence = bool(
        (origin_commercial and destination_commercial)
        or outbound.get("airline")
        or inbound.get("airline")
        or (outbound.get("origin") and outbound.get("destination"))
        or (inbound.get("origin") and inbound.get("destination"))
    )
    if not has_flight_evidence:
        return None
    if outbound.get("stops") and not inbound.get("stops") and outbound["stops"] != "DIRETO":
        inbound["stops"] = outbound["stops"]
    elif inbound.get("stops") and not outbound.get("stops") and inbound["stops"] != "DIRETO":
        outbound["stops"] = inbound["stops"]

    children = []
    if origin_commercial or destination_commercial:
        children.append(
            SemanticBlock(
                role=ROUTE,
                fields={
                    "originCommercial": origin_commercial,
                    "destinationCommercial": destination_commercial,
                },
                confidence=0.95,
                evidence={"route": [route_evidence]},
            )
        )
    children.append(SemanticBlock(role=OUTBOUND_FLIGHT, text="\n".join(outbound_lines), fields=outbound, confidence=0.92))
    children.append(SemanticBlock(role=RETURN_FLIGHT, text="\n".join(return_lines), fields=inbound, confidence=0.92))
    return SemanticBlock(
        role=FLIGHT_BLOCK,
        text="\n".join(flight_lines),
        confidence=0.92,
        children=children,
    )


def parse_flight_segment(lines, fallback_year):
    iatas = extract_iatas(lines)
    times = extract_times(lines)
    fields = {
        "date": "",
        "airline": "",
        "origin": "",
        "departureTime": "",
        "destination": "",
        "arrivalTime": "",
        "stops": "",
    }
    for line in lines:
        if not fields["date"]:
            fields["date"] = normalize_date(line, fallback_year)
        if not fields["airline"]:
            fields["airline"] = normalize_airline(line)
        if not fields["stops"]:
            fields["stops"] = normalize_stops(line)
    if iatas:
        fields["origin"] = iatas[0]
    if len(iatas) > 1:
        fields["destination"] = iatas[1]
    if times:
        fields["departureTime"] = times[0]
    if len(times) > 1:
        fields["arrivalTime"] = times[1]
    return {key: value for key, value in fields.items() if value}


def build_lodging_block(lines, fallback_year):
    start = first_index(lines, lambda line: re.match(r"^(?:pousada|hotel|resort|flat|apart)\b", _compare(line)))
    checkin_index = first_index(lines, lambda line: "check in" in _compare(line))
    cancellation_index = first_index(lines, lambda line: "cancelar gratis" in _compare(line))
    if cancellation_index >= 0:
        for index in range(max(0, cancellation_index - 5), cancellation_index):
            normalized = _compare(lines[index])
            if not normalized or re.fullmatch(r"\d+", normalized):
                continue
            if any(
                blocked in normalized
                for blocked in [
                    "detalhe da compra",
                    "cancelamento gratuito",
                    "ver condicoes",
                    "ver mapa",
                ]
            ):
                continue
            if re.search(r"\b(?:hotel|pousada|resort|flat|apart|inn|suites|suite|praia)\b", normalized):
                start = index
                break
    if start < 0 and checkin_index < 0:
        return None
    if start < 0:
        start = max(0, checkin_index - 1)
    transfer_index = first_index(lines, lambda line: "do aeroporto" in _compare(line) or _compare(line).startswith("traslado"), start)
    lodging_lines = lines[start:transfer_index if transfer_index >= 0 else len(lines)]

    fields = {}
    if lodging_lines:
        hotel_lines = []
        for line in lodging_lines:
            normalized = _compare(line)
            if "cancelar gratis" in normalized or "check in" in normalized or "ver mapa" in normalized:
                break
            if re.fullmatch(r"\d+", normalized):
                continue
            if hotel_lines and re.fullmatch(r"xk|k{2,5}|kak|[*★â˜…]{1,5}|a", normalized):
                break
            if re.search(r"\d", line) and hotel_lines:
                break
            hotel_lines.append(line)
            if len(hotel_lines) >= 3:
                break
        if hotel_lines:
            fields["hotel"] = clean_hotel_name(" ".join(hotel_lines))

    dates = []
    times = []
    for line in lodging_lines:
        dates.extend(extract_dates(line, fallback_year))
        times.extend(extract_times([line]))
    if len(dates) >= 2:
        fields["checkIn"] = dates[-2] if "cancelar gratis" in _compare("\n".join(lodging_lines[:3])) else dates[0]
        fields["checkOut"] = dates[-1] if fields["checkIn"] != dates[0] else dates[1]
    if len(times) >= 2:
        fields["checkInTime"] = times[0]
        fields["checkOutTime"] = times[1]

    for line in lodging_lines:
        nights_match = re.search(r"\b(\d+)\s+noites?\b", _compare(line))
        if nights_match:
            fields["nights"] = int(nights_match.group(1))
            counts = passenger_summary_from_text(line)
            fields.update(counts)
        if "quarto" in _compare(line) or "suite" in _compare(line) or "apartamento" in _compare(line):
            fields.setdefault("room", _clean_line(line))
        meal = meal_from_line(line)
        if meal:
            fields.setdefault("mealPlan", meal)
    return SemanticBlock(role=LODGING_BLOCK, text="\n".join(lodging_lines), confidence=0.9, fields=fields)


def passenger_summary_from_text(text):
    normalized = _compare(text)
    adults = int(re.search(r"(\d+)\s+adultos?", normalized).group(1)) if re.search(r"(\d+)\s+adultos?", normalized) else 0
    children = int(re.search(r"(\d+)\s+criancas?", normalized).group(1)) if re.search(r"(\d+)\s+criancas?", normalized) else 0
    infants = int(re.search(r"(\d+)\s+bebes?", normalized).group(1)) if re.search(r"(\d+)\s+bebes?", normalized) else 0
    if not adults and not children and not infants:
        return {}
    summary = passenger_summary(adults, children, infants)
    return {
        "adultsCount": adults,
        "childrenCount": children,
        "infantsCount": infants,
        "passengersTotal": summary["passengersTotal"],
        "passengersCount": summary["passengersTotal"],
        "passengersLabel": summary["passengersLabel"],
    }


def meal_from_line(line):
    normalized = _compare(line)
    if "buffet" in normalized and "cafe da manha" in normalized:
        return "Buffet de café da manhã"
    if "cafe da manha" in normalized:
        return "Café da manhã"
    return ""


def build_transfer_block(lines, fallback_year):
    start = first_index(lines, lambda line: "do aeroporto" in _compare(line) or _compare(line).startswith("traslado"))
    if start < 0:
        return None
    end = first_index(lines, lambda line: _compare(line).startswith("ver detalhes"), start + 1)
    transfer_lines = lines[start:end if end >= 0 else len(lines)]
    fields = {
        "detected": True,
        "included": False,
        "includedSource": "default",
    }

    dates = []
    times = []
    description_lines = []
    in_description = False
    for line in transfer_lines:
        dates.extend(extract_dates(line, fallback_year))
        times.extend(extract_times([line]))
        if _compare(line).startswith("traslado") or _compare(line).startswith("transfer"):
            in_description = True
        if in_description:
            description_lines.append(line)
    if len(dates) >= 2:
        fields["outboundDate"] = dates[0]
        fields["returnDate"] = dates[1]
    if len(times) >= 2:
        fields["outboundTime"] = times[0]
        fields["returnTime"] = times[1]
    if description_lines:
        fields["description"] = normalize_spaces(" ".join(description_lines))
        fields["descriptionCandidate"] = fields["description"]
    return SemanticBlock(
        role=TRANSFER_BLOCK,
        text="\n".join(transfer_lines),
        confidence=0.92,
        fields=fields,
        evidence={"description": description_lines},
    )


def build_policy_block(lines):
    policy_index = first_index(lines, lambda line: "politica" in _compare(line) or "cancelar gratis" in _compare(line))
    if policy_index < 0:
        return None
    return SemanticBlock(role=POLICY_BLOCK, text=lines[policy_index], confidence=0.7)


def build_hotel_do_semantic_dom(raw_text, tokens=None, regions=None):
    tokens = normalize_ocr_tokens(tokens)
    text = raw_text or ""
    if not text and regions:
        text = "\n".join(str(value or "") for value in regions.values())
    lines = _lines(text)
    fallback_year = extract_year(text)
    blocks = []
    for block in [
        build_price_block(lines),
        build_flight_block(lines, fallback_year),
        build_lodging_block(lines, fallback_year),
        build_transfer_block(lines, fallback_year),
        build_policy_block(lines),
    ]:
        if block:
            blocks.append(block)
    confidence = {block.role: block.confidence for block in blocks}
    return SemanticLayoutDom(
        source_type="hotel_do",
        blocks=blocks,
        enabled=bool(blocks),
        confidence=confidence,
        fallback_used=[],
    )
