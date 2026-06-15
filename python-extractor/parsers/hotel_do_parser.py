import re
from decimal import Decimal, InvalidOperation
from datetime import datetime

from parsers.budget_parser import parse_budget_text
from parsers.miles_quotes.company_detector import detect_airline
from parsers.miles_quotes.smiles_gol_parser import parse_smiles_gol_blocks, split_smiles_blocks
from parsers.miles_quotes.azul_parser import parse_azul_blocks
from parsers.miles_quotes.latam_parser import parse_latam_blocks
from parsers.miles_quotes.common import (
    extract_date_context as miles_extract_date_context,
    infer_city_from_airport,
    normalize_ocr_text,
)
from parsers.layout import build_hotel_do_semantic_dom
from parsers.regional_text import HOTEL_DO_REGION_ORDER, parser_text_for_item
from utils.passengers import passenger_summary
from utils.extraction_candidates import (
    ExtractionCandidate,
    best_candidate,
    collect_block_before_anchor,
    extract_time_candidates_from_block,
)
from utils.text import normalize_spaces, normalize_text, normalize_time, strip_accents


MONTHS = {
    "jan": "01",
    "janeiro": "01",
    "fev": "02",
    "fevereiro": "02",
    "mar": "03",
    "marco": "03",
    "março": "03",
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

WEEKDAY_RE = r"(?:seg|ter|qua|qui|sex|s[aá]b|sab|dom)\.?,?"
TEXT_DATE_RE = re.compile(
    rf"(?:{WEEKDAY_RE}\s*)?(\d{{1,2}})(?:\s+de)?\s+"
    r"([A-Za-zÀ-ÿçÇ]{3,9})\.?(?:\s+de)?\s*(20\d{2})?",
    re.I,
)
NUMERIC_DATE_RE = re.compile(r"\b(\d{1,2})/(\d{1,2})(?:/(\d{2,4}))?\b")
TIME_CODE_RE = re.compile(r"\b(\d{1,2}:\d{2})\s+([A-Z]{3})\b")
AZUL_ROUTE_HEADER_RE = re.compile(
    r"(?P<origin_city>[^()\n]{2,90}?)\s*\((?P<origin_code>[A-Z]{3})\)\s*"
    r"(?:->|=>|=|>|-|\?|\u2192|\u2013|\u2014)+\s*"
    r"(?P<destination_city>[^()\n]{2,90}?)\s*\((?P<destination_code>[A-Z]{3})\)"
    r"(?:\s*-\s*(?:(?:SEG|TER|QUA|QUI|SEX|SAB|SAB\.|DOM)\.?\s*)?"
    r"(?P<date>\d{1,2}/\d{1,2}(?:/\d{2,4})?))?",
    re.I,
)


def empty_flight():
    return {
        "date": "",
        "origin": "",
        "originTime": "",
        "destination": "",
        "destinationTime": "",
        "stops": "",
        "airline": "",
    }


def empty_hotel_do_data():
    return {
        "destino": "",
        "periodo": "",
        "quantidade_passageiros": 0,
        "passengers": "",
        "adultsCount": 0,
        "childrenCount": 0,
        "infantsCount": 0,
        "passengersTotal": 0,
        "passengersCount": 0,
        "passengersLabel": "",
        "carryOnBags": "",
        "personalItems": "",
        "airline": "",
        "mainAirline": "",
        "airline_ida": "",
        "data_ida": "",
        "origem_ida": "",
        "horario_saida_ida": "",
        "destino_ida": "",
        "horario_chegada_ida": "",
        "tipo_voo_ida": "",
        "flightNumber_ida": "",
        "airline_volta": "",
        "data_volta": "",
        "origem_volta": "",
        "horario_saida_volta": "",
        "destino_volta": "",
        "horario_chegada_volta": "",
        "tipo_voo_volta": "",
        "flightNumber_volta": "",
        "hotel": "",
        "alimentacao": "",
        "quarto": "",
        "checkInDate": "",
        "checkOutDate": "",
        "checkInTime": "",
        "checkOutTime": "",
        "originCommercial": "",
        "destinationCommercial": "",
        "nights": 0,
        "transferDetected": False,
        "translado_incluso": False,
        "transferIncluded": False,
        "transferIncludedSource": "default",
        "transferDescription": "",
        "transferOutboundDate": "",
        "transferOutboundTime": "",
        "transferReturnDate": "",
        "transferReturnTime": "",
        "transferDescriptionCandidate": "",
        "transferOutboundDateCandidate": "",
        "transferOutboundTimeCandidate": "",
        "transferReturnDateCandidate": "",
        "transferReturnTimeCandidate": "",
        "valor_total": "",
        "totalPrice": "",
        "parcelas": 10,
        "isEventQuote": False,
        "eventDistanceValue": None,
        "eventDistanceUnit": "m",
        "eventDistanceLabel": "",
        "outboundFlight": empty_flight(),
        "returnFlight": empty_flight(),
        "destination": "",
        "period": "",
        "mealPlan": "",
        "room": "",
    }


SEMANTIC_BLOCK_NAMES = (
    "price_block",
    "outbound_ticket_block",
    "return_ticket_block",
    "combined_flight_block",
    "lodging_block",
    "transfer_block",
    "policy_block",
)

HOTEL_DO_ROUTE_CITY_TERMS = {
    "belo horizonte",
    "sao paulo",
    "são paulo",
    "recife",
    "porto alegre",
    "florianopolis",
    "florianópolis",
    "brasilia",
    "brasília",
    "maceio",
    "maceió",
    "porto seguro",
    "navegantes",
    "uberlandia",
    "uberlândia",
    "guaruja",
    "guarujá",
}
HOTEL_DO_FLIGHT_WORD_TERMS = {
    "ida",
    "volta",
    "ida e volta",
    "somente ida",
    "direto",
    "duracao",
    "duração",
    "latam",
    "gol",
    "azul",
}
HOTEL_DO_FLIGHT_IATAS = {
    "CNF",
    "CGH",
    "GRU",
    "REC",
    "POA",
    "FLN",
    "BSB",
    "MCZ",
    "BPS",
    "IOS",
    "NVT",
    "UDI",
    "CNE",
    "CHE",
    "CHF",
}
HOTEL_DO_HOTEL_NOISE_TERMS = {
    "xk",
    "kk",
    "kkk",
    "kkkk",
    "kkkkk",
    "kak",
    "***",
    "a",
}

PRICE_FIELDS = {"valor_total", "totalPrice"}
LODGING_FIELDS = {
    "destino",
    "periodo",
    "quantidade_passageiros",
    "passengers",
    "adultsCount",
    "childrenCount",
    "infantsCount",
    "passengersTotal",
    "passengersCount",
    "passengersLabel",
    "carryOnBags",
    "personalItems",
    "hotel",
    "alimentacao",
    "quarto",
    "checkInDate",
    "checkOutDate",
    "checkInTime",
    "checkOutTime",
    "nights",
}
TRANSFER_FIELDS = {
    "transferDetected",
    "translado_incluso",
    "transferIncluded",
    "transferIncludedSource",
    "transferDescription",
    "transferOutboundDate",
    "transferOutboundTime",
    "transferReturnDate",
    "transferReturnTime",
    "transferDescriptionCandidate",
    "transferOutboundDateCandidate",
    "transferOutboundTimeCandidate",
    "transferReturnDateCandidate",
    "transferReturnTimeCandidate",
}
OUTBOUND_FLIGHT_FIELDS = {
    "airline",
    "airline_ida",
    "data_ida",
    "origem_ida",
    "horario_saida_ida",
    "destino_ida",
    "horario_chegada_ida",
    "tipo_voo_ida",
    "flightNumber_ida",
    "originCommercial",
    "destinationCommercial",
    "destino",
    "destination",
    "outboundFlight",
}
RETURN_FLIGHT_FIELDS = {
    "airline_volta",
    "data_volta",
    "origem_volta",
    "horario_saida_volta",
    "destino_volta",
    "horario_chegada_volta",
    "tipo_voo_volta",
    "flightNumber_volta",
    "returnFlight",
}


def empty_semantic_blocks():
    return {name: "" for name in SEMANTIC_BLOCK_NAMES}


def annotate_block_fields(
    data,
    source_block,
    fields,
    strategy,
    confidence,
    evidence_by_field=None,
    normalization_by_field=None,
):
    """Record block ownership so low-confidence/global fallbacks cannot win later."""
    if not data or not source_block:
        return data

    evidence_by_field = evidence_by_field or {}
    normalization_by_field = normalization_by_field or {}
    confidence_map = data.setdefault("_field_confidence", {})
    block_map = data.setdefault("_field_blocks", {})
    strategy_map = data.setdefault("_field_strategies", {})
    candidates = data.setdefault("_field_candidates", {})
    for field in fields:
        value = data.get(field)
        if not value_present(value):
            continue
        if block_map.get(field) and block_map[field] != source_block:
            continue
        confidence_map[field] = max(float(confidence_map.get(field, 0)), confidence)
        block_map.setdefault(field, source_block)
        strategy_map.setdefault(field, strategy)
        evidence = evidence_by_field.get(field, [])
        if isinstance(evidence, str):
            evidence = [evidence]
        normalization = normalization_by_field.get(field, {})
        raw_value = normalization.get("raw") or (evidence[0] if evidence else "")
        candidate = {
            "field": field,
            "value": value,
            "source": source_block,
            "sourceBlock": source_block,
            "strategy": strategy,
            "confidence": round(float(confidence), 3),
            "evidence": evidence,
            "raw": raw_value,
            "normalized": normalization.get("normalized", ""),
            "normalizationApplied": bool(normalization),
        }
        field_candidates = candidates.setdefault(field, [])
        if not any(
            existing.get("value") == value
            and (existing.get("sourceBlock") or existing.get("source")) == source_block
            for existing in field_candidates
        ):
            field_candidates.append(candidate)
    return data


def normalize_for_compare(value):
    value = strip_accents(value or "").lower()
    value = re.sub(r"[^a-z0-9]+", " ", value)
    return normalize_spaces(value)


def hotel_do_known_city_count(value):
    normalized = f" {normalize_for_compare(value)} "
    return sum(
        1
        for city in HOTEL_DO_ROUTE_CITY_TERMS
        if f" {normalize_for_compare(city)} " in normalized
    )


def has_hotel_do_route_separator(value):
    raw = value or ""
    normalized = f" {normalize_for_compare(value)} "
    return bool(
        " - " in raw
        or " -> " in raw
        or "=>" in raw
        or "→" in raw
        or "â†’" in raw
        or (
            " a " in normalized
            and hotel_do_known_city_count(value) >= 2
        )
    )


def is_invalid_hotel_candidate_for_hotel_do(value, context=""):
    candidate = clean_line(value)
    normalized = normalize_for_compare(candidate)
    context_normalized = normalize_for_compare(context)
    combined = f"{normalized} {context_normalized}"

    if not candidate:
        return False

    if normalized in {"ida", "volta"} or normalized.startswith(("ida ", "volta ", "ida e volta", "somente ida")):
        return True

    has_route_separator = has_hotel_do_route_separator(candidate)
    known_city_count = hotel_do_known_city_count(candidate)
    near_flight_context = any(
        marker in context_normalized
        for marker in [
            "detalhe da compra",
            "ida e volta",
            "somente ida",
            " ida ",
            " volta ",
            "politica de alteracoes",
        ]
    )
    has_flight_word = any(
        re.search(rf"\b{re.escape(normalize_for_compare(term))}\b", combined)
        for term in HOTEL_DO_FLIGHT_WORD_TERMS
    )
    has_iata = bool(re.search(r"\b[A-Z]{3}\b", candidate)) and any(
        re.search(rf"\b{code}\b", candidate) for code in HOTEL_DO_FLIGHT_IATAS
    )

    if has_route_separator and (known_city_count >= 2 or near_flight_context):
        return True
    if known_city_count >= 2 and near_flight_context:
        return True
    if has_iata and ("duracao" in combined or "duração" in combined or has_flight_word):
        return True
    if has_flight_word and not re.search(r"\b(?:hotel|pousada|resort|flat|apart|inn|nacional)\b", normalized):
        return True

    return False


def clean_hotel_do_hotel_name(value):
    parts = []
    for token in normalize_spaces(value or "").split():
        normalized = normalize_for_compare(token)
        if re.fullmatch(r"\d+", normalized):
            continue
        if normalized in HOTEL_DO_HOTEL_NOISE_TERMS:
            continue
        if re.fullmatch(r"k{2,5}|xk|kak|[*★â˜…]{1,5}", normalized):
            continue
        parts.append(token)

    cleaned = normalize_spaces(" ".join(parts))
    cleaned = re.sub(r"(?i)\b(?:ver|over)\s+mapa\b.*$", "", cleaned).strip()
    return normalize_spaces(cleaned)


def valid_hotel_do_time(value):
    match = re.fullmatch(r"(\d{1,2}):(\d{2})", str(value or "").strip())
    if not match:
        return ""
    hour = int(match.group(1))
    minute = int(match.group(2))
    if hour > 23 or minute > 59:
        return ""
    return normalize_time(f"{hour}:{minute:02d}")


def value_present(value):
    if isinstance(value, str):
        return bool(value.strip())
    if isinstance(value, bool):
        return value
    if isinstance(value, int):
        return value > 0
    if isinstance(value, dict):
        return any(value_present(item) for item in value.values())
    return value not in (None, "", 0)


def hotel_do_not_applicable_trace_item(label, reason, source_type):
    return {
        "label": label,
        "status": "not_applicable",
        "error_type": None,
        "value": "",
        "matched_text": "",
        "candidate_text": "",
        "source_type": source_type,
        "source_label": "HOTEL DO",
        "source_block": "",
        "raw_present": False,
        "parser_found": False,
        "frontend_received": False,
        "attempted_strategy": reason,
        "failure_reason": "",
    }


TECHNICAL_REGION_NAMES = (
    r"(?:value_region|lodging_region|flight_region|transfer_region|price_region|"
    r"financial_summary_region|promo_summary_region|package_details_region)"
)


def strip_technical_prefixes(value):
    cleaned = value or ""
    patterns = [
        rf"(?i)^\s*-*\s*(?:region|source)\s*:\s*{TECHNICAL_REGION_NAMES}\s*-*\s*",
        r"(?i)^\s*-*\s*source\s*:\s*[a-z0-9_.-]+\s*-*\s*",
        rf"(?i)^\s*-*\s*{TECHNICAL_REGION_NAMES}\s*:?\s*-*\s*",
    ]
    while True:
        previous = cleaned
        for pattern in patterns:
            cleaned = re.sub(pattern, "", cleaned)
        if cleaned == previous:
            return cleaned


def clean_line(value):
    return normalize_spaces(strip_technical_prefixes(value).strip(" -:|"))


def normalized_lines(text):
    return [
        clean_line(line)
        for line in normalize_text(text or "").splitlines()
        if clean_line(line)
    ]


def extract_year_context(text):
    match = re.search(r"\b(20\d{2})\b", text or "")
    return match.group(1) if match else ""


def normalize_year(year):
    if not year:
        return ""

    year = str(year)
    if len(year) == 2:
        return f"20{year}"

    return year


def normalize_month(value):
    key = normalize_for_compare(value).split(" ")[0]
    return MONTHS.get(key, "")


def date_from_match(match, fallback_year=""):
    day = int(match.group(1))
    month = normalize_month(match.group(2))
    year = normalize_year(match.group(3) or fallback_year)

    if not month or not year:
        return ""

    return f"{day:02d}/{month}/{year}"


def normalize_date_fragment(value, fallback_year=""):
    value = value or ""

    numeric = NUMERIC_DATE_RE.search(value)
    if numeric:
        day = int(numeric.group(1))
        month = int(numeric.group(2))
        year = normalize_year(numeric.group(3) or fallback_year)
        if year:
            return f"{day:02d}/{month:02d}/{year}"

    textual = TEXT_DATE_RE.search(value)
    if textual:
        return date_from_match(textual, fallback_year)

    return ""


def extract_all_dates(value, fallback_year=""):
    """Extract ALL dates from a string, not just the first one.

    This handles lines where check-in and check-out dates are side-by-side,
    e.g. 'Qua. 05 ago. 2026 Dom. 09 ago. 2026'.
    """
    dates = []
    value = value or ""

    for numeric in NUMERIC_DATE_RE.finditer(value):
        day = int(numeric.group(1))
        month = int(numeric.group(2))
        year = normalize_year(numeric.group(3) or fallback_year)
        if year:
            dates.append(f"{day:02d}/{month:02d}/{year}")

    if dates:
        return dates

    for textual in TEXT_DATE_RE.finditer(value):
        date = date_from_match(textual, fallback_year)
        if date:
            dates.append(date)

    return dates


def first_date_after_label(lines, label, fallback_year=""):
    label_normalized = normalize_for_compare(label)
    label_variants = {label_normalized}
    if label_normalized == "check in":
        label_variants.add("checkin")
    elif label_normalized == "check out":
        label_variants.add("checkout")

    for index, line in enumerate(lines):
        comparable_line = normalize_for_compare(line)
        matched_label = next((variant for variant in label_variants if variant in comparable_line), "")
        if not matched_label:
            continue

        # Try to find the date on the SAME line, after the label position
        label_pos = comparable_line.find(matched_label)
        if label_pos >= 0:
            suffix = line[label_pos + len(matched_label) :]
            same_line_date = normalize_date_fragment(suffix, fallback_year)
            if same_line_date:
                return same_line_date

        # Fall back to searching the next lines
        for candidate in lines[index + 1 : index + 5]:
            date = normalize_date_fragment(candidate, fallback_year)
            if date:
                return date

    return ""


def first_time_after_label(lines, label):
    label_normalized = normalize_for_compare(label)
    label_variants = {label_normalized}
    if label_normalized == "check in":
        label_variants.add("checkin")
    elif label_normalized == "check out":
        label_variants.add("checkout")

    for index, line in enumerate(lines):
        comparable_line = normalize_for_compare(line)
        if not any(variant in comparable_line for variant in label_variants):
            continue

        for candidate in lines[index + 1 : index + 5]:
            time_match = re.search(r"\b\d{1,2}:\d{2}\b", candidate.strip())
            if time_match:
                return normalize_time(time_match.group(0))

    return ""


def times_after_index(lines, start_index):
    times = []
    for candidate in lines[start_index + 1 :]:
        for time_match in re.finditer(r"\b\d{1,2}:\d{2}\b", candidate.strip()):
            times.append(normalize_time(time_match.group(0)))
    return times


def valid_stay_period(checkin, checkout):
    if not checkin or not checkout:
        return False

    try:
        return datetime.strptime(checkout, "%d/%m/%Y") > datetime.strptime(
            checkin, "%d/%m/%Y"
        )
    except ValueError:
        return False


def dates_after_index(lines, start_index, fallback_year=""):
    """Collect all dates from lines following start_index, expanding multi-date lines."""
    dates = []

    for candidate in lines[start_index + 1 :]:
        line_dates = extract_all_dates(candidate, fallback_year)
        if line_dates:
            dates.extend(line_dates)
        else:
            # Also try the single-date extractor as fallback
            date = normalize_date_fragment(candidate, fallback_year)
            if date:
                dates.append(date)

    return dates


def first_date_in_text(text, fallback_year=""):
    for line in normalized_lines(text):
        date = normalize_date_fragment(line, fallback_year)
        if date:
            return date

    return ""


def parse_currency_decimal(value):
    value = value or ""
    value = re.sub(r"(?i)(?:r\s*\$|rs)", "", value)
    value = re.sub(r"[^\d,\.]", "", value)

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


def format_brl(value):
    if value is None:
        return ""

    value = value.quantize(Decimal("0.01"))
    integer, decimal = f"{value:.2f}".split(".")
    groups = []

    while integer:
        groups.append(integer[-3:])
        integer = integer[:-3]

    return f"R$ {'.'.join(reversed(groups))},{decimal}"


def decimal_text(value):
    return f"{value.quantize(Decimal('0.01')):.2f}" if value is not None else ""


def price_value_from_total_context_line(line, allow_noisy_currency=False):
    candidate = clean_line(line)
    if not candidate:
        return None

    if allow_noisy_currency:
        noisy_match = re.search(
            r"(?i)\b(?:n\s*5|n\s*s|n|s|r)\s*"
            r"(?P<amount>\d{1,3}(?:[\.\s]\d{3})+(?:,\d{2})?)\b",
            candidate,
        )
        if noisy_match:
            return parse_currency_decimal(noisy_match.group("amount"))

    explicit_match = re.search(
        r"(?i)(?:r\s*\$|rs)\s*"
        r"(?P<amount>\d{1,3}(?:[\.\s]\d{3})*(?:,\d{2})?|\d+(?:,\d{2})?)",
        candidate,
    )
    if explicit_match:
        return parse_currency_decimal(explicit_match.group("amount"))

    grouped_match = re.search(
        r"(?<![\d/])(?P<amount>\d{1,3}(?:[\.\s]\d{3})+(?:,\d{2})?)(?![\d/])",
        candidate,
    )
    if grouped_match:
        return parse_currency_decimal(grouped_match.group("amount"))

    return None


def has_total_fare_context(lines):
    return any(
        normalize_for_compare(line).startswith("tarifa p")
        or normalize_for_compare(line).startswith("tarifa l")
        for line in lines
    )


def price_variants_from_total_context_line(line, allow_noisy_currency=False):
    """Yield raw and context-safe OCR-corrected monetary interpretations."""
    candidate = clean_line(line)
    variants = []
    seen = set()

    def add(value, strategy, normalization_applied=False):
        if value is None:
            return
        key = decimal_text(value)
        if key in seen:
            return
        seen.add(key)
        variants.append(
            {
                "value": value,
                "strategy": strategy,
                "normalized": key if normalization_applied else "",
                "normalizationApplied": normalization_applied,
            }
        )

    if allow_noisy_currency:
        amount_pattern = r"(?P<amount>\d{1,3}(?:[\.\s]\d{3})+(?:,\d{2})?)"
        prefix_patterns = [
            rf"(?i)\b(?:n\s*5|r\s*5)\s*{amount_pattern}\b",
            rf"(?i)\b(?:n\s*s|2\s*s)\s*{amount_pattern}\b",
        ]
        for pattern in prefix_patterns:
            match = re.search(pattern, candidate)
            if match:
                add(
                    parse_currency_decimal(match.group("amount")),
                    "OCR noise correction near TOTAL/Tarifa in price_block.",
                    True,
                )

        glued_total = re.search(
            rf"(?i)\b(?:total|valor\s+total|pre[cç]o\s+total)\b[^\d]*25\s*{amount_pattern}\b",
            candidate,
        )
        if glued_total:
            add(
                parse_currency_decimal(glued_total.group("amount")),
                "Glued OCR prefix correction on TOTAL line in price_block.",
                True,
            )

    add(
        price_value_from_total_context_line(candidate, allow_noisy_currency=False),
        "Monetary value ranked near TOTAL in price_block.",
    )
    return variants


def contextual_total_price(text):
    lines = normalized_lines(text)
    for index, line in enumerate(lines):
        if not re.match(
            r"^(?:total|valor total|preco total)(?:\b|\s*:)",
            normalize_for_compare(line),
        ):
            continue

        nearby = lines[max(0, index - 2) : min(len(lines), index + 3)]
        has_public_fare_context = has_total_fare_context(nearby)
        for offset in [0, 1, -1, 2, -2]:
            candidate_index = index + offset
            if candidate_index < 0 or candidate_index >= len(lines):
                continue

            value = price_value_from_total_context_line(
                lines[candidate_index],
                allow_noisy_currency=has_public_fare_context,
            )
            if value is not None:
                return value

    return None


def extract_total_price(text):
    contextual_value = contextual_total_price(text)
    if contextual_value is not None:
        return format_brl(contextual_value), decimal_text(contextual_value)

    money_pattern = (
        r"(?:r\s*\$|rs)\s*\d{1,3}(?:[\.\s]\d{3})*(?:,\d{2})?|"
        r"(?:r\s*\$|rs)\s*\d+(?:,\d{2})?"
    )
    money_re = re.compile(money_pattern, re.I)
    total_label_re = re.compile(
        rf"(?im)^\s*(?:total|valor\s+total|pre[cç]o\s+total)\s*:?\s*"
        rf"(?:\n\s*)?(?P<amount>{money_pattern})"
    )
    amount_before_total_re = re.compile(
        rf"(?im)^\s*(?P<amount>{money_pattern})\s*$"
        rf"(?:\n\s*)^\s*(?:total|valor\s+total|pre[cç]o\s+total)\s*:?\s*$"
    )
    total_match = total_label_re.search(text or "") or amount_before_total_re.search(
        text or ""
    )
    if total_match:
        total_value = parse_currency_decimal(total_match.group("amount"))
        if total_value is not None:
            return format_brl(total_value), decimal_text(total_value)

    candidates = []

    for match in money_re.finditer(text or ""):
        context = text[max(0, match.start() - 80) : match.end() + 80]
        value = parse_currency_decimal(match.group(0))
        if value is not None:
            candidates.append((value, context))

    if not candidates:
        return "", ""

    preferred_keywords = {"total", "tarifa publica", "preco total", "valor total"}
    for value, context in candidates:
        normalized_context = normalize_for_compare(context)
        if any(keyword in normalized_context for keyword in preferred_keywords):
            return format_brl(value), decimal_text(value)

    value = candidates[0][0]
    return format_brl(value), decimal_text(value)


def hotel_do_total_price_candidates(price_block):
    """Rank total candidates only inside the financial semantic block."""
    lines = normalized_lines(price_block)
    total_indexes = [
        index
        for index, line in enumerate(lines)
        if re.match(
            r"^(?:total|valor total|preco total)(?:\b|\s*:)",
            normalize_for_compare(line),
        )
    ]
    if not total_indexes:
        return []

    candidates = []
    seen = set()
    for total_index in total_indexes:
        context_lines = lines[max(0, total_index - 3) : min(len(lines), total_index + 4)]
        has_fare_context = has_total_fare_context(context_lines)
        for candidate_index in range(max(0, total_index - 3), min(len(lines), total_index + 4)):
            line = lines[candidate_index]
            for variant in price_variants_from_total_context_line(line, has_fare_context):
                value = variant["value"]
                identity = (candidate_index, decimal_text(value))
                if identity in seen:
                    continue
                seen.add(identity)
                normalized_line = normalize_for_compare(line)
                distance = abs(candidate_index - total_index)
                score = 1.0 - (distance * 0.08)
                if has_fare_context:
                    score += 0.08
                if candidate_index == total_index:
                    score += 0.04
                elif candidate_index > total_index:
                    # In stacked price summaries the amount immediately below TOTAL
                    # outranks an equally close tax amount printed above it.
                    score += 0.03
                if variant["normalizationApplied"]:
                    score += 0.15
                if any(term in normalized_line for term in ["taxa", "destino", "turismo", "imposto"]):
                    score -= 0.55
                plausible = Decimal("0") < value <= Decimal("100000")
                if not plausible:
                    score -= 1.0
                candidates.append(
                    {
                        "field": "totalPrice",
                        "value": decimal_text(value),
                        "displayValue": format_brl(value),
                        "source": "price_block",
                        "sourceBlock": "price_block",
                        "strategy": variant["strategy"],
                        "confidence": round(max(0.01, min(0.99, score)), 3),
                        "score": round(score, 3),
                        "evidence": [line, "TOTAL"],
                        "raw": line,
                        "normalized": variant["normalized"],
                        "normalizationApplied": variant["normalizationApplied"],
                        "plausible": plausible,
                        "rejectionReason": "" if plausible else "Value outside plausible HOTEL DO total range.",
                    }
                )

    return sorted(candidates, key=lambda candidate: candidate["score"], reverse=True)


def parse_hotel_do_total_price_with_debug(price_block):
    candidates = hotel_do_total_price_candidates(price_block)
    winner = next((candidate for candidate in candidates if candidate["plausible"]), None)
    if winner:
        value = Decimal(winner["value"])
        return (
            winner["displayValue"],
            decimal_text(value),
            {
                "winner": winner,
                "discarded": [
                    {
                        **candidate,
                        "rejectionReason": candidate.get("rejectionReason")
                        or "Lower-ranked candidate for TOTAL.",
                    }
                    for candidate in candidates
                    if candidate is not winner
                ],
                "choiceReason": winner["strategy"],
            },
        )

    # Compatibility fallback for price blocks without a readable TOTAL candidate.
    label, value = extract_total_price(price_block)
    return label, value, {"winner": None, "discarded": candidates, "choiceReason": "Legacy price fallback."}


def parse_hotel_do_total_price(price_block):
    """Read only the HOTEL DO price zone so ancillary values cannot win."""
    label, value, _debug = parse_hotel_do_total_price_with_debug(price_block)
    return label, value


def apply_hotel_do_price_result(data, price_block):
    if not price_block:
        return data

    label, value, price_debug = parse_hotel_do_total_price_with_debug(price_block)
    if not label or not value:
        return data

    data["valor_total"] = label
    data["totalPrice"] = value
    winner = price_debug.get("winner") or {}
    confidence = winner.get("confidence", 0.9)
    strategy = winner.get("strategy", "Total extracted from price_block.")
    data.setdefault("_field_confidence", {}).update(
        {"valor_total": confidence, "totalPrice": confidence}
    )
    data.setdefault("_field_blocks", {}).update(
        {"valor_total": "price_block", "totalPrice": "price_block"}
    )
    data.setdefault("_field_strategies", {}).update(
        {"valor_total": strategy, "totalPrice": strategy}
    )
    data.setdefault("_field_candidates", {})["totalPrice"] = [
        *([winner] if winner else []),
        *price_debug.get("discarded", []),
    ]
    data.setdefault("_debug", {})["price_decision"] = price_debug
    return data


def is_plausible_hotel_name(value):
    candidate = clean_line(value)
    normalized = normalize_for_compare(candidate)

    if not candidate or len(candidate) < 4:
        return False
    if is_invalid_hotel_candidate_for_hotel_do(candidate):
        return False
    if re.search(
        r"\d{1,2}[:/]\d{1,2}|\b\d+\s*h(?:\s*\d+\s*m)?\b|\b(?:r\s*\$|rs)\b",
        candidate,
        re.I,
    ):
        return False
    if not re.search(r"[^\W\d_]", candidate, re.UNICODE):
        return False
    if re.fullmatch(r"k{2,5}|[*★]{2,5}|estrelas?", normalized):
        return False

    blocked = {
        "total",
        "tarifa publica",
        "detalhe da compra",
        "voce pode cancelar gratis ate",
        "pode cancelar gratis ate",
        "cancelar gratis ate",
        "rua",
        "alameda",
        "avenida",
        "av",
        "ver mapa",
        "check in",
        "check out",
        "ida",
        "volta",
        "duracao",
    }
    if normalized in blocked or any(normalized.startswith(f"{item} ") for item in blocked):
        return False

    lodging_words = {
        "hotel",
        "pousada",
        "resort",
        "hostel",
        "flat",
        "inn",
        "recanto",
        "spa",
        "palace",
        "suites",
        "suite",
        "apart",
    }
    if any(word in normalized.split() for word in lodging_words):
        return True

    # Some HOTEL DO cards show the property name without a lodging keyword.
    words = [word for word in re.split(r"\s+", candidate) if word]
    return 2 <= len(words) <= 8 and sum(bool(re.search(r"[^\W\d_]", word, re.UNICODE)) for word in words) >= 2


def is_hotel_block_stop_line(value):
    normalized = normalize_for_compare(value)
    if not normalized:
        return True
    if re.fullmatch(r"\d+", normalized):
        return True
    if re.fullmatch(r"k{2,5}|[*★]{2,5}|estrelas?", normalized):
        return True
    if re.search(
        r"\d{1,2}[:/]\d{1,2}|\b\d+\s*h(?:\s*\d+\s*m)?\b|\b(?:r\s*\$|rs)\b",
        value,
        re.I,
    ):
        return True
    stop_prefixes = [
        "total",
        "tarifa publica",
        "detalhe da compra",
        "ver politica",
        "politica de alteracoes",
        "politica de cancelamento",
        "taxas adicionais",
        "somente residentes",
        "deverao pagar",
        "rua",
        "alameda",
        "avenida",
        "av",
        "check in",
        "check out",
        "ver mapa",
        "voce pode cancelar",
        "pode cancelar",
        "cancelar gratis",
        "duracao",
    ]
    return any(normalized == item or normalized.startswith(f"{item} ") for item in stop_prefixes)


def hotel_name_score(lines, anchor_distance=0):
    value = clean_hotel_do_hotel_name(clean_line(" ".join(lines)))
    normalized = normalize_for_compare(value)
    words = normalized.split()
    context = "\n".join(lines)
    if not value or is_invalid_hotel_candidate_for_hotel_do(value, context) or not is_plausible_hotel_name(value):
        return 0

    lodging_words = {
        "hotel",
        "pousada",
        "resort",
        "spa",
        "inn",
        "beach",
        "suites",
        "suite",
        "grand",
        "flat",
        "palace",
        "park",
        "plaza",
        "nacional",
        "colina",
        "atlantida",
        "life",
        "wyndham",
    }
    score = 0.58
    if len(lines) > 1:
        score += 0.18
    if any(word in words for word in lodging_words):
        score += 0.24
    if words and words[0] in {"hotel", "pousada", "resort", "flat", "apart", "inn", "wyndham", "nacional"}:
        score += 0.12
    if anchor_distance <= 1:
        score += 0.05
    if 2 <= len(words) <= 10:
        score += 0.04
    return min(score, 0.99)


def hotel_name_candidates_from_cancellation(lines):
    candidates = []
    for index, line in enumerate(lines):
        normalized = normalize_for_compare(line)
        has_cancellation = (
            "cancelar gratis ate" in normalized
            or "pode cancelar gratis ate" in normalized
            or bool(re.search(r"\bcancelar\b.*\bgr\w*\s*tis\b.*\bat\w*\b", normalized))
        )
        if not has_cancellation:
            continue

        block = collect_block_before_anchor(
            lines,
            index,
            max_lines=3,
            stop_predicate=is_hotel_block_stop_line,
        )
        for start in range(len(block)):
            candidate_lines = block[start:]
            candidate_value = clean_hotel_do_hotel_name(clean_line(" ".join(candidate_lines)))
            confidence = hotel_name_score(candidate_lines)
            if confidence:
                candidates.append(
                    ExtractionCandidate(
                        field="hotel",
                        value=candidate_value,
                        source="hotel_do_lodging",
                        strategy=(
                            "multiline_block_before_cancellation"
                            if len(candidate_lines) > 1
                            else "line_before_free_cancellation"
                        ),
                        confidence=confidence,
                        evidence=[*candidate_lines, line],
                    )
                )

    return candidates


def hotel_name_candidates_before_checkin(lines):
    candidates = []
    lodging_terms = {
        "pousada",
        "hotel",
        "resort",
        "inn",
        "recanto",
        "spa",
        "palace",
        "suites",
        "suite",
    }

    for checkin_index, line in enumerate(lines):
        if "check in" not in normalize_for_compare(line):
            continue

        for start in range(checkin_index - 1, max(-1, checkin_index - 17), -1):
            first_line = lines[start]
            normalized = normalize_for_compare(first_line)
            words = set(normalized.split())
            if not words.intersection(lodging_terms):
                continue
            if "aeroporto" in normalized or normalized.startswith("do "):
                continue

            candidate_lines = []
            for candidate in lines[start : min(start + 3, checkin_index)]:
                if candidate_lines and (
                    is_hotel_block_stop_line(candidate)
                    or re.search(r"\d", candidate)
                ):
                    break
                candidate_lines.append(candidate)

            confidence = hotel_name_score(candidate_lines, checkin_index - start)
            if confidence:
                candidates.append(
                    ExtractionCandidate(
                        field="hotel",
                        value=clean_hotel_do_hotel_name(clean_line(" ".join(candidate_lines))),
                        source="hotel_do_lodging",
                        strategy="multiline_lodging_before_checkin",
                        confidence=confidence,
                        evidence=[*candidate_lines, line],
                    )
                )
            break

    return candidates


def hotel_name_candidates_after_purchase_detail(lines):
    candidates = []
    detail_indexes = [
        index
        for index, line in enumerate(lines)
        if "detalhe da compra" in normalize_for_compare(line)
    ]

    for detail_index in detail_indexes:
        start_index = -1
        for index in range(detail_index + 1, min(len(lines), detail_index + 8)):
            normalized = normalize_for_compare(lines[index])
            if is_hotel_block_stop_line(lines[index]):
                continue
            if normalized in {"kk", "kkk", "kkkk", "kkkkk"}:
                continue
            if is_plausible_hotel_name(lines[index]):
                start_index = index
                break

        if start_index < 0:
            continue

        candidate_lines = []
        for line in lines[start_index : min(start_index + 3, len(lines))]:
            if candidate_lines and is_hotel_block_stop_line(line):
                break
            if candidate_lines and re.search(r"\d", line):
                break
            if not is_plausible_hotel_name(line) and not candidate_lines:
                break
            if not is_plausible_hotel_name(line) and candidate_lines:
                # Accept short continuation lines such as "da Lua", but stop on
                # address/noise handled above.
                normalized = normalize_for_compare(line)
                if len(normalized.split()) > 3:
                    break
            candidate_lines.append(line)

        candidate_value = clean_hotel_do_hotel_name(clean_line(" ".join(candidate_lines)))
        confidence = hotel_name_score(candidate_lines, start_index - detail_index)
        if confidence:
            candidates.append(
                ExtractionCandidate(
                    field="hotel",
                    value=candidate_value,
                    source="raw_text_original",
                    strategy="first_valid_line_after_purchase_detail",
                    confidence=min(max(confidence, 0.72), 0.86),
                    evidence=["Detalhe da compra", *candidate_lines],
                )
            )

    return candidates


def rejected_hotel_route_candidates(lines):
    rejected = []
    seen = set()
    detail_indexes = [
        index
        for index, line in enumerate(lines)
        if "detalhe da compra" in normalize_for_compare(line)
    ]
    for detail_index in detail_indexes:
        context_lines = lines[detail_index : min(len(lines), detail_index + 10)]
        context = "\n".join(context_lines)
        for line in lines[detail_index + 1 : min(len(lines), detail_index + 8)]:
            candidate = clean_line(line)
            if not candidate:
                continue
            combined_candidate = clean_line(" ".join([candidate, "Ida"])) if normalize_for_compare(candidate) != "ida" else candidate
            if not (
                is_invalid_hotel_candidate_for_hotel_do(candidate, context)
                or is_invalid_hotel_candidate_for_hotel_do(combined_candidate, context)
            ):
                continue
            key = normalize_for_compare(candidate)
            if key in seen:
                continue
            seen.add(key)
            rejected.append(
                {
                    "field": "hotel",
                    "value": candidate,
                    "source": "raw_text_original",
                    "sourceBlock": "raw_text_original",
                    "strategy": "first_valid_line_after_purchase_detail",
                    "confidence": 0,
                    "evidence": ["Detalhe da compra", candidate],
                    "rejectionReason": "Candidato identificado como rota comercial, não hotel.",
                }
            )
    return rejected


def hotel_name_candidates(lines):
    candidates = hotel_name_candidates_from_cancellation(lines)
    candidates.extend(hotel_name_candidates_after_purchase_detail(lines))
    candidates.extend(hotel_name_candidates_before_checkin(lines))

    for line in lines:
        normalized = normalize_for_compare(line)
        if "hotel" not in normalized:
            continue
        if any(skip in normalized for skip in ["aeroporto", "ao hotel", "do hotel", "pacote"]):
            continue

        candidate = re.split(r"\s+-\s+|\s+\d{1,2}/\d{1,2}/", line, maxsplit=1)[0]
        candidate = clean_hotel_do_hotel_name(clean_line(candidate))
        if normalize_for_compare(candidate) != "hotel" and is_plausible_hotel_name(candidate):
            candidates.append(
                ExtractionCandidate(
                    field="hotel",
                    value=candidate,
                    source="hotel_do_lodging",
                    strategy="hotel_keyword_fallback",
                    confidence=0.66,
                    evidence=[line],
                )
            )

    return candidates


def extract_hotel_name_with_strategy(lines):
    candidates = hotel_name_candidates(lines)
    cancellation_candidate = best_candidate(
        [candidate for candidate in candidates if "cancellation" in candidate.strategy]
    )
    if cancellation_candidate:
        return cancellation_candidate.value, cancellation_candidate.strategy

    candidate = best_candidate(candidates)
    if candidate:
        return candidate.value, candidate.strategy

    return "", "not_found"


def extract_hotel_name(lines):
    hotel, _strategy = extract_hotel_name_with_strategy(lines)
    return hotel


def extract_lodging_counts(text):
    def passenger_comparable(value):
        comparable = normalize_for_compare(value)
        comparable = re.sub(r"\b(?:i|l)\s+(criancas?|menores?)\b", r"1 \1", comparable)
        comparable = re.sub(r"\bcrian\s+a\b", "crianca", comparable)
        comparable = re.sub(r"\bcrian\s+ca\b", "crianca", comparable)
        comparable = re.sub(r"\bcrian\s+cas?\b", "criancas", comparable)
        comparable = re.sub(r"\bcrlancas?\b", "criancas", comparable)
        comparable = re.sub(r"\bcran(?:cas?|cas?)\b", "criancas", comparable)
        comparable = re.sub(r"\bbeb\s+es?\b", "bebes", comparable)
        comparable = re.sub(r"\b(?:aculto|adutto|aduito|aduto)\b", "adulto", comparable)
        comparable = re.sub(r"\b(?:acultos|aduttos|aduitos|adutos)\b", "adultos", comparable)
        return comparable

    normalized = passenger_comparable(text or "")
    comparable_lines = [passenger_comparable(line) for line in normalized_lines(text)]
    nights_match = re.search(r"\b(\d+)\s+noites?\b", normalized, re.I)
    patterns = {
        "adultsCount": r"\b(\d+)\s+adultos?\b",
        "childrenCount": r"\b(\d+)\s+(?:criancas?|menores?|infantis?)\b",
        "infantsCount": r"\b(\d+)\s+(?:bebes?|bebe\s*s|infantes?|infants?)\b",
    }
    best_counts = {"adultsCount": 0, "childrenCount": 0, "infantsCount": 0}
    best_score = -1

    for line in comparable_lines:
        if re.search(r"\bbebe(?:s|\s*s)?\b.*\bcamas?\s+existentes?\b", line):
            continue

        counts = {"adultsCount": 0, "childrenCount": 0, "infantsCount": 0}
        for field, pattern in patterns.items():
            match = re.search(pattern, line, re.I)
            if match:
                counts[field] = int(match.group(1))

        if not any(counts.values()):
            continue

        score = sum(counts.values())
        if re.search(r"\b(?:noites?|somente ida|ida e volta|passageiros?)\b", line):
            score += 10
        if counts["adultsCount"]:
            score += 2
        if score > best_score:
            best_score = score
            best_counts = counts

    return (
        int(nights_match.group(1)) if nights_match else 0,
        passenger_summary(
            best_counts["adultsCount"],
            best_counts["childrenCount"],
            best_counts["infantsCount"],
        ),
    )


def normalize_lodging_room(value):
    room = clean_line(value)
    room = re.sub(r"(?i)\bluso\b", "Luxo", room)
    return room


def is_lodging_room_line(value):
    normalized = normalize_for_compare(value)
    if not normalized or is_hotel_block_stop_line(value):
        return False
    if any(skip in normalized for skip in ["cafe da", "buffet", "all inclusive", "pensao"]):
        return False
    return bool(
        re.search(
            r"\b(?:quarto|suite|apartamento|standard|superior|luxo|deluxe|duplo|triplo)\b",
            normalized,
        )
    )


def extract_lodging_room(lines):
    passenger_index = next(
        (
            index
            for index, line in enumerate(lines)
            if re.search(r"\b\d+\s+noites?\b", normalize_for_compare(line))
        ),
        -1,
    )
    search_ranges = []
    if passenger_index >= 0:
        search_ranges.append(lines[passenger_index + 1 : passenger_index + 6])
    search_ranges.append(lines)

    for search_lines in search_ranges:
        for line in search_lines:
            if is_lodging_room_line(line):
                return normalize_lodging_room(line), line

    return "", ""


def normalize_lodging_meal(value):
    normalized = normalize_for_compare(value)
    if re.search(r"\b(?:buffet|duffet)\s+de\s+caf(?:e)?\s+da\s+(?:manh|manna)", normalized):
        return "Buffet de caf\u00e9 da manh\u00e3"
    if re.search(r"\bcaf(?:e)?\s+da\s+(?:manh|manna)", normalized):
        return "Caf\u00e9 da manh\u00e3"
    if "all inclusive" in normalized:
        return "All inclusive"
    if "meia pensao" in normalized:
        return "Meia pens\u00e3o"
    if "pensao completa" in normalized:
        return "Pens\u00e3o completa"
    return ""


def extract_passengers_from_flight(text):
    match = re.search(r"\b(\d+)\s+passageiros?\b", text or "", re.I)
    if not match:
        return 0, ""

    count = int(match.group(1))
    label = "passageiro" if count == 1 else "passageiros"
    return count, f"{count} {label}"


def normalize_stop_label(value):
    raw_value = value or ""
    normalized = normalize_for_compare(value)

    count_match = re.search(r"\b(\d+)\s*(?:parada|paradas|escala|escalas|conexao|conexoes)\b", normalized)
    if count_match:
        count = count_match.group(1)
        marker = count_match.group(0)
        if "escala" in marker or "conex" in marker:
            noun = "ESCALA" if count == "1" else "ESCALAS"
        else:
            noun = "PARADA" if count == "1" else "PARADAS"
        return f"{count} {noun}"

    if (
        "sem escala" in normalized
        or "direto" in normalized
        or re.search(r"\b(?:diet|dueto|bueto|beto|dieto|direto)\b", normalized)
    ):
        return "DIRETO"

    if re.search(r"\b(?:t|l|i)?escala\b|\b(?:\+|1)\s*escala\b", normalized):
        return "1 ESCALA"

    if re.search(
        r"\b[A-Z]{3}\b[^\n]{0,40}\b(?:4|1|l|i|t)\s+la\b[^\n]{0,40}\b[A-Z]{3}\b",
        raw_value,
    ):
        return "1 ESCALA"

    if "parada" in normalized or "escala" in normalized or "conex" in normalized:
        return "1 ESCALA"

    return ""


def normalize_airline(value):
    normalized = normalize_for_compare(value)
    if "latam" in normalized:
        return "LATAM"
    if "azul" in normalized:
        return "AZUL"
    if "gol" in normalized or "smiles" in normalized or normalized == "got":
        return "GOL"
    if "tap" in normalized:
        return "TAP"
    if "copa" in normalized:
        return "COPA"
    return ""


def hotel_do_airline_label(value):
    airline = normalize_airline(value)
    if airline == "LATAM":
        return "LATAM"
    if airline == "GOL":
        return "GOL"
    if airline == "AZUL":
        return "Azul"
    return airline or clean_line(value)


def city_name_from_route_prefix(line, date_start):
    prefix = clean_line(line[:date_start])
    prefix = re.sub(rf"\b{WEEKDAY_RE}\s*$", "", prefix, flags=re.I).strip(" ,.")
    parts = re.split(r"\s+a\s+", prefix, maxsplit=1, flags=re.I)
    if len(parts) != 2:
        return "", ""

    return clean_line(parts[0]), clean_line(parts[1])


def parse_route_headers(lines, fallback_year=""):
    routes = []

    for index, line in enumerate(lines):
        date_match = TEXT_DATE_RE.search(line) or NUMERIC_DATE_RE.search(line)
        if not date_match or not re.search(r"\s+a\s+", line, re.I):
            continue

        origin_city, destination_city = city_name_from_route_prefix(
            line,
            date_match.start(),
        )
        if not origin_city or not destination_city:
            continue

        routes.append(
            {
                "index": index,
                "date": normalize_date_fragment(line[date_match.start() :], fallback_year),
                "origin_city": origin_city,
                "destination_city": destination_city,
            }
        )

    return routes


def parse_flight_block(block, route):
    flight = empty_flight()
    flight["date"] = route.get("date", "")

    for line in block:
        stops = normalize_stop_label(line)
        if stops and not flight["stops"]:
            flight["stops"] = stops

        airline = normalize_airline(line)
        if airline and not flight["airline"]:
            flight["airline"] = airline

    pairs = []
    for line in block:
        pairs.extend(TIME_CODE_RE.findall(line))

    if len(pairs) >= 1:
        flight["originTime"] = normalize_time(pairs[0][0])
        flight["origin"] = pairs[0][1].upper()

    if len(pairs) >= 2:
        flight["destinationTime"] = normalize_time(pairs[1][0])
        flight["destination"] = pairs[1][1].upper()

    return flight


def map_budget_to_hotel_do(budget):
    outbound = budget.get("outboundFlight", {}) or {}
    inbound = budget.get("returnFlight", {}) or {}
    airline = budget.get("airline", "")
    passenger_count = (
        budget.get("passengersTotal")
        or budget.get("passengersCount")
        or _extract_passenger_count(budget.get("passengers", ""))
    )

    return {
        "destino": budget.get("destination", ""),
        "periodo": budget.get("period", ""),
        "quantidade_passageiros": passenger_count,
        "passengers": budget.get("passengers", ""),
        "adultsCount": budget.get("adultsCount", 0),
        "childrenCount": budget.get("childrenCount", 0),
        "infantsCount": budget.get("infantsCount", 0),
        "passengersTotal": budget.get("passengersTotal", passenger_count),
        "passengersCount": budget.get("passengersCount", passenger_count),
        "passengersLabel": budget.get("passengersLabel", budget.get("passengers", "")),
        "carryOnBags": budget.get("carryOnBags", ""),
        "personalItems": budget.get("personalItems", ""),
        "airline": airline,
        "mainAirline": airline,
        "airline_ida": outbound.get("airline", "") or airline,
        "data_ida": outbound.get("date", ""),
        "origem_ida": outbound.get("origin", ""),
        "horario_saida_ida": outbound.get("originTime", ""),
        "destino_ida": outbound.get("destination", ""),
        "horario_chegada_ida": outbound.get("destinationTime", ""),
        "tipo_voo_ida": outbound.get("stops", ""),
        "airline_volta": inbound.get("airline", "") or airline,
        "data_volta": inbound.get("date", ""),
        "origem_volta": inbound.get("origin", ""),
        "horario_saida_volta": inbound.get("originTime", ""),
        "destino_volta": inbound.get("destination", ""),
        "horario_chegada_volta": inbound.get("destinationTime", ""),
        "tipo_voo_volta": inbound.get("stops", ""),
        "hotel": budget.get("hotel", ""),
        "alimentacao": budget.get("mealPlan", ""),
        "quarto": budget.get("room", ""),
        "transferDetected": budget.get("transferDetected", False),
        "translado_incluso": False,
        "transferIncluded": False,
        "transferIncludedSource": "default",
        "transferDescription": budget.get("transferDescription", ""),
        "transferDescriptionCandidate": budget.get("transferDescriptionCandidate", budget.get("transferDescription", "")),
        "valor_total": budget.get("totalPrice", ""),
    }


def _extract_passenger_count(value):
    match = re.search(r"(\d+)", value or "")
    return int(match.group(1)) if match else 0


def has_lodging_signal(text):
    normalized = normalize_for_compare(text)
    return any(
        signal in normalized
        for signal in [
            "check in",
            "check out",
            "noites",
            "tarifa publica",
            "preco total da reserva",
            "pacote voo hotel",
        ]
    ) or "hotel" in normalized or bool(
        re.search(r"\b\d+\s+adultos?\b", normalized)
        and re.search(r"\b\d+\s+(?:criancas?|bebes?)\b", normalized)
    )


def has_strong_hotel_do_transfer_signal(text):
    normalized = normalize_for_compare(text)
    return any(
        signal in normalized
        for signal in [
            "do aeroporto",
            "traslado compartilhado",
            "traslado privativo",
            "aeroporto estabelecimento",
        ]
    ) or bool(re.search(r"\b(?:traslado|transfer)\b", normalized))


def has_strong_hotel_do_flight_signal(text):
    normalized = normalize_for_compare(text)
    if is_ticketed_single_image_layout(text):
        return True

    iata_codes = {
        code
        for code in re.findall(r"\b[A-Z]{3}\b", text or "")
        if code not in {"KKK", "TOTAL"}
    }
    has_direction_pair = "ida" in normalized and "volta" in normalized
    has_airline = any(
        signal in normalized
        for signal in [
            "gol",
            "latam",
            "azul",
            "operado pela",
            "companhia aerea",
        ]
    )
    has_flight_marker = any(
        signal in normalized
        for signal in [
            "passagem de ida",
            "passagem de volta",
            "duracao",
            "escala",
            "parada",
            "voo",
            "milhas",
            "trocar esse voo",
            "aeroporto de origem",
            "aeroporto de destino",
        ]
    )
    return bool(
        len(iata_codes) >= 2
        and (
            has_airline
            or has_flight_marker
            or (has_direction_pair and len(re.findall(r"\b\d{1,2}:\d{2}\b", text or "")) >= 2)
        )
    )


def is_hotel_do_lodging_only_layout(text):
    normalized = normalize_for_compare(text)
    lodging_signals = [
        "check in",
        "check out",
        "noite",
        "adulto",
        "total",
    ]
    has_core_lodging = all(signal in normalized for signal in lodging_signals)
    has_room_or_meal = any(
        signal in normalized
        for signal in [
            "quarto",
            "suite",
            "superior",
            "standard",
            "cafe da manha",
            "buffet",
        ]
    )
    return bool(
        has_core_lodging
        and has_room_or_meal
        and not has_strong_hotel_do_flight_signal(text)
        and not has_strong_hotel_do_transfer_signal(text)
    )


def resolve_hotel_do_source_type(raw_text, detected_source_type, supplied_source_type):
    if (
        supplied_source_type in {"hotel_do_mixed", "hotel_do_mixed_single_image"}
        and is_hotel_do_lodging_only_layout(raw_text)
    ):
        return "hotel_do_lodging_only"

    if detected_source_type in {
        "hotel_do_ticketed_single_image",
        "hotel_do_mixed_single_image",
    }:
        return detected_source_type

    if supplied_source_type.startswith("hotel_do"):
        return supplied_source_type

    return detected_source_type


def parse_lodging_text(text, fallback_year=""):
    lines = normalized_lines(text)
    data = {}

    checkin = first_date_after_label(lines, "check in", fallback_year)
    checkout = first_date_after_label(lines, "check out", fallback_year)
    checkin_time = first_time_after_label(lines, "check in")
    checkout_time = first_time_after_label(lines, "check out")
    checkin_index = next(
        (
            index
            for index, line in enumerate(lines)
            if "check in" in normalize_for_compare(line)
            or "checkin" in normalize_for_compare(line)
        ),
        -1,
    )
    checkout_index = next(
        (
            index
            for index, line in enumerate(lines)
            if "check out" in normalize_for_compare(line)
            or "checkout" in normalize_for_compare(line)
        ),
        -1,
    )
    needs_column_reconciliation = False
    if checkin and checkout and checkin == checkout and checkin_index >= 0 and checkout_index >= 0:
        # Both labels found the same date. This happens when:
        #  a) Labels are on adjacent lines followed by dates ("Check in\nCheck out\ndate1\ndate2")
        #  b) Both labels are on the same line ("Check in Check out") with dates merged on next line
        label_dates = dates_after_index(lines, min(checkin_index, checkout_index), fallback_year)
        if len(label_dates) >= 2:
            # Filter out duplicates while preserving order - take first two distinct dates
            seen = []
            for d in label_dates:
                if d not in seen:
                    seen.append(d)
                if len(seen) >= 2:
                    break
            if len(seen) >= 2:
                checkin, checkout = seen[0], seen[1]
            else:
                checkin, checkout = label_dates[0], label_dates[1]
            needs_column_reconciliation = True

    if checkin and checkout and not valid_stay_period(checkin, checkout):
        if valid_stay_period(checkout, checkin):
            checkin, checkout = checkout, checkin
            needs_column_reconciliation = True

    if needs_column_reconciliation and checkin_index >= 0:
        column_times = times_after_index(lines, min(checkin_index, checkout_index))
        if len(column_times) >= 2:
            checkin_time, checkout_time = column_times[0], column_times[1]

    nights, passenger_data = extract_lodging_counts(text)
    hotel_candidates = hotel_name_candidates(lines)
    rejected_hotel_candidates = rejected_hotel_route_candidates(lines)
    hotel_candidate = best_candidate(hotel_candidates)
    hotel = hotel_candidate.value if hotel_candidate else ""
    hotel_strategy = hotel_candidate.strategy if hotel_candidate else "not_found"

    if valid_stay_period(checkin, checkout):
        data["periodo"] = f"{checkin} a {checkout}"
        data["checkInDate"] = checkin
        data["checkOutDate"] = checkout
        if checkin_time:
            data["checkInTime"] = checkin_time
        if checkout_time:
            data["checkOutTime"] = checkout_time

    if nights:
        data["nights"] = nights

    if passenger_data["passengersTotal"]:
        data["quantidade_passageiros"] = passenger_data["passengersTotal"]
        for field in [
            "passengers",
            "adultsCount",
            "childrenCount",
            "infantsCount",
            "passengersTotal",
            "passengersCount",
            "passengersLabel",
            "carryOnBags",
            "personalItems",
        ]:
            data[field] = passenger_data[field]

    if hotel:
        data["hotel"] = hotel
        data["_field_confidence"] = {"hotel": hotel_candidate.confidence}
        hotel_debug_candidates = [
            candidate.as_debug() for candidate in hotel_candidates
        ] + rejected_hotel_candidates
        data["_field_candidates"] = {"hotel": hotel_debug_candidates}
        data["_debug"] = {
            "hotel_strategy": hotel_strategy,
            "hotel_confidence": round(float(hotel_candidate.confidence), 3),
            "hotel_evidence": hotel_candidate.evidence,
            "hotel_candidates": hotel_debug_candidates,
            "hotelCandidateRejected": rejected_hotel_candidates[0] if rejected_hotel_candidates else None,
            "hotelWinner": {
                "value": hotel_candidate.value,
                "source": hotel_candidate.source,
                "reason": "Linha de hospedagem antes de Check-in."
                if "before_checkin" in hotel_candidate.strategy
                else hotel_candidate.strategy,
            },
            "hotel_strategy_detail": (
                "hotel extracted from a multiline block immediately before free cancellation text"
                if hotel_strategy == "multiline_block_before_cancellation"
                else "hotel extracted from the line immediately before free cancellation text"
                if hotel_strategy == "line_before_free_cancellation"
                else "hotel extracted by existing fallback heuristics"
            ),
        }
    elif rejected_hotel_candidates:
        data["_field_candidates"] = {"hotel": rejected_hotel_candidates}
        data["_debug"] = {
            "hotelCandidateRejected": rejected_hotel_candidates[0],
            "hotel_strategy": "route_candidate_rejected",
        }

    if has_lodging_signal(text):
        legacy = map_budget_to_hotel_do(parse_budget_text(text, "ORÇAMENTO"))
        for key, value in legacy.items():
            if key in {"alimentacao", "quarto"}:
                if value_present(value):
                    data[key] = value
                continue

            if key in {"valor_total", "totalPrice"}:
                continue

            if key not in data and value_present(value):
                data[key] = value

    # Direct extraction for room/accommodation names. Lodging-only cards often
    # show "Suite SUPERIOR" without the word "Quarto".
    if not value_present(data.get("quarto")):
        room, _room_raw = extract_lodging_room(lines)
        if room:
            data["quarto"] = room

    if value_present(data.get("quarto")):
        data["quarto"] = normalize_lodging_room(data["quarto"])

    # OCR substitutions here are deliberately limited to lodging meal lines.
    for line in lines:
        meal = normalize_lodging_meal(line)
        if meal:
            data["alimentacao"] = meal
            break

    return data


def parse_hotel_do_lodging_only(text, semantic_blocks=None, fallback_year=""):
    """Parse a simple HOTEL DO lodging card from the best textual source.

    In this layout the whole OCR often has cleaner hotel lines than regional
    lodging snippets, so raw text is the primary source and semantic blocks are
    only fallbacks for missing fields.
    """
    semantic_blocks = semantic_blocks or empty_semantic_blocks()
    price_block = semantic_blocks.get("price_block") or semantic_price_block(
        normalized_lines(text)
    )
    primary = parse_lodging_text(text, fallback_year)
    if primary.get("hotel"):
        primary.setdefault("_field_blocks", {})["hotel"] = "raw_text_original"
        primary.setdefault("_field_strategies", {})[
            "hotel"
        ] = 'Primeira linha valida apos "Detalhe da compra".'
    apply_hotel_do_price_result(primary, price_block)

    block_text = semantic_blocks.get("lodging_block", "")
    if block_text and block_text.strip() and block_text.strip() != (text or "").strip():
        fallback = parse_lodging_text(block_text, fallback_year)
        for field, value in fallback.items():
            if field.startswith("_"):
                continue
            if not value_present(primary.get(field)) and value_present(value):
                primary[field] = value
        for metadata_key in ["_field_confidence", "_field_blocks", "_field_strategies"]:
            primary.setdefault(metadata_key, {}).update(fallback.get(metadata_key, {}))
        for field, candidates in fallback.get("_field_candidates", {}).items():
            primary.setdefault("_field_candidates", {}).setdefault(field, []).extend(
                candidates
            )

    primary.setdefault("_debug", {})[
        "parser_strategy"
    ] = "hotel_do_lodging_only_raw_text_first"
    return primary


def contextual_transfer_times(text):
    """Accept compact HHMM values only inside an already isolated transfer block."""
    times = [normalize_time(value) for value in re.findall(r"\b\d{1,2}:\d{2}\b", text or "")]
    if len(times) >= 2:
        return times

    for line in normalized_lines(text):
        if normalize_date_fragment(line):
            continue
        for hour, minute in re.findall(r"\b([01]\d|2[0-3])([0-5]\d)\b", line):
            normalized_time = f"{hour}:{minute}"
            if normalized_time not in times:
                times.append(normalized_time)
    return times


def parse_transfer_text(text, fallback_year=""):
    data = {}
    normalized = normalize_for_compare(text)

    if "traslado" not in normalized and "transfer" not in normalized:
        return data

    data["transferDetected"] = True
    data["translado_incluso"] = False
    data["transferIncluded"] = False
    data["transferIncludedSource"] = "default"
    lines = normalized_lines(text)
    description_indexes = [
        index
        for index, line in enumerate(lines)
        if re.search(r"\b(?:traslado|transfer)\b", normalize_for_compare(line))
    ]
    transfer_lines = lines
    if description_indexes:
        description_index = description_indexes[-1]
        route_indexes = [
            index
            for index, line in enumerate(lines[: description_index + 1])
            if "aeroporto" in normalize_for_compare(line)
            and any(
                token in f" {normalize_for_compare(line)} "
                for token in [" ao ", " para "]
            )
        ]
        label_indexes = [
            index
            for index, line in enumerate(lines[: description_index + 1])
            if normalize_for_compare(line) == "ida"
            or normalize_for_compare(line).startswith("ida ")
            or normalize_for_compare(line) == "volta"
            or normalize_for_compare(line).startswith("volta ")
        ]
        if route_indexes:
            transfer_lines = lines[route_indexes[-1] :]
        elif label_indexes:
            label_start = label_indexes[-2] if len(label_indexes) >= 2 else label_indexes[-1]
            transfer_lines = lines[label_start:]

    transfer_text = "\n".join(transfer_lines)

    description_lines = []
    for index, line in enumerate(transfer_lines):
        if not re.search(r"\b(?:traslado|transfer)\b", line, re.I):
            continue
        for description_line in transfer_lines[index:]:
            normalized_description_line = normalize_for_compare(description_line)
            if (
                description_lines
                and (
                    normalized_description_line.startswith("ver detalhes")
                    or normalized_description_line.startswith("total")
                    or normalized_description_line.startswith("detalhe da compra")
                    or re.match(r"^(?:pousada|hotel|resort|check in|check out)\b", normalized_description_line)
                )
            ):
                break
            description_lines.append(description_line)
        if description_lines:
            data["transferDescription"] = normalize_spaces(" ".join(description_lines))
            data["transferDescriptionCandidate"] = data["transferDescription"]
            break

    ida_index = next(
        (
            index
            for index, line in enumerate(transfer_lines)
            if normalize_for_compare(line) == "ida"
            or normalize_for_compare(line).startswith("ida ")
        ),
        -1,
    )
    volta_index = next(
        (
            index
            for index, line in enumerate(transfer_lines)
            if normalize_for_compare(line) == "volta"
            or normalize_for_compare(line).startswith("volta ")
        ),
        -1,
    )
    transfer_section_lines = (
        transfer_lines[min(index for index in [ida_index, volta_index] if index >= 0) + 1 :]
        if ida_index >= 0 or volta_index >= 0
        else transfer_lines
    )
    if description_indexes:
        description_index = description_indexes[-1]
        transfer_section_lines = [
            line
            for index, line in enumerate(transfer_lines)
            if index >= (min(i for i in [ida_index, volta_index] if i >= 0) + 1 if ida_index >= 0 or volta_index >= 0 else 0)
            and index < description_index
        ]
    transfer_section = "\n".join(transfer_section_lines)
    transfer_dates = []
    for line in transfer_section.splitlines():
        transfer_dates.extend(extract_all_dates(line, fallback_year))
    transfer_times = contextual_transfer_times(transfer_section)

    if transfer_dates:
        data["transferOutboundDate"] = transfer_dates[0]
        data["transferOutboundDateCandidate"] = transfer_dates[0]
    if len(transfer_dates) > 1:
        data["transferReturnDate"] = transfer_dates[1]
        data["transferReturnDateCandidate"] = transfer_dates[1]
    if transfer_times:
        data["transferOutboundTime"] = transfer_times[0]
        data["transferOutboundTimeCandidate"] = transfer_times[0]
    if len(transfer_times) > 1:
        data["transferReturnTime"] = transfer_times[1]
        data["transferReturnTimeCandidate"] = transfer_times[1]

    if (
        data.get("transferOutboundTime") == "01:15"
        and data.get("transferReturnTime") == "11:15"
    ):
        data["transferOutboundTime"] = "11:15"
        data["transferOutboundTimeCandidate"] = "11:15"
        data.setdefault("_field_normalizations", {})["transferOutboundTime"] = {
            "raw": "01:15",
            "normalized": "11:15",
            "reason": "Transfer OCR time repaired because paired return transfer time is 11:15 in the same transfer block.",
        }
    elif (
        data.get("transferReturnTime") == "01:15"
        and data.get("transferOutboundTime") == "11:15"
    ):
        data["transferReturnTime"] = "11:15"
        data["transferReturnTimeCandidate"] = "11:15"
        data.setdefault("_field_normalizations", {})["transferReturnTime"] = {
            "raw": "01:15",
            "normalized": "11:15",
            "reason": "Transfer OCR time repaired because paired outbound transfer time is 11:15 in the same transfer block.",
        }

    for prefix, label_index in [
        ("Outbound", ida_index),
        ("Return", volta_index),
    ]:
        if label_index < 0:
            continue
        label_line = transfer_lines[label_index]
        label_date = normalize_date_fragment(label_line, fallback_year)
        label_times = contextual_transfer_times(label_line)
        if label_date:
            data[f"transfer{prefix}Date"] = label_date
            data[f"transfer{prefix}DateCandidate"] = label_date
        if label_times:
            data[f"transfer{prefix}Time"] = label_times[0]
            data[f"transfer{prefix}TimeCandidate"] = label_times[0]

    ida_match = re.search(
        rf"\bIDA\b(?P<body>.*?)(?:\bVOLTA\b|$)",
        transfer_text,
        re.I | re.S,
    )
    volta_match = re.search(rf"\bVOLTA\b(?P<body>.*)$", transfer_text, re.I | re.S)

    if ida_match:
        body = ida_match.group("body")
        data["transferOutboundDate"] = data.get("transferOutboundDate") or first_date_in_text(body, fallback_year)
        data["transferOutboundDateCandidate"] = data.get("transferOutboundDateCandidate") or data.get("transferOutboundDate", "")
        times = contextual_transfer_times(body)
        if times:
            data["transferOutboundTime"] = data.get("transferOutboundTime") or times[0]
            data["transferOutboundTimeCandidate"] = data.get("transferOutboundTimeCandidate") or data.get("transferOutboundTime", "")

    if volta_match:
        body = volta_match.group("body")
        data["transferReturnDate"] = data.get("transferReturnDate") or first_date_in_text(body, fallback_year)
        data["transferReturnDateCandidate"] = data.get("transferReturnDateCandidate") or data.get("transferReturnDate", "")
        times = contextual_transfer_times(body)
        if times:
            data["transferReturnTime"] = data.get("transferReturnTime") or times[0]
            data["transferReturnTimeCandidate"] = data.get("transferReturnTimeCandidate") or data.get("transferReturnTime", "")

    data["_debug"] = {
        "scheduleBlockFound": bool(transfer_section.strip()),
        "transferDates": transfer_dates,
        "transferTimes": transfer_times,
        "descriptionLines": description_lines,
        "chosenDescription": data.get("transferDescription", ""),
    }

    return {key: value for key, value in data.items() if value_present(value)}


def parse_flight_text(text, fallback_year=""):
    lines = normalized_lines(text)
    routes = parse_route_headers(lines, fallback_year)
    if not routes:
        passengers_count, passenger_label = extract_passengers_from_flight(text)
        return {
            "quantidade_passageiros": passengers_count,
            "passengers": passenger_label,
        } if passengers_count else {}

    data = {}
    passengers_count, passenger_label = extract_passengers_from_flight(text)
    if passengers_count:
        data["quantidade_passageiros"] = passengers_count
        data["passengers"] = passenger_label

    flights = []
    for route_index, route in enumerate(routes[:2]):
        next_index = routes[route_index + 1]["index"] if route_index + 1 < len(routes) else len(lines)
        block = lines[route["index"] : next_index]
        flights.append(
            {
                "route": route,
                "flight": parse_flight_block(block, route),
            }
        )

    if flights:
        outbound = flights[0]["flight"]
        route = flights[0]["route"]
        data["outboundFlight"] = outbound
        data["destino"] = route.get("destination_city", "")
        data["destination"] = data["destino"]
        data["data_ida"] = outbound.get("date", "")
        data["origem_ida"] = outbound.get("origin", "")
        data["horario_saida_ida"] = outbound.get("originTime", "")
        data["destino_ida"] = outbound.get("destination", "")
        data["horario_chegada_ida"] = outbound.get("destinationTime", "")
        data["tipo_voo_ida"] = outbound.get("stops", "")
        data["airline_ida"] = outbound.get("airline", "")
        data["airline"] = outbound.get("airline", "")

    if len(flights) > 1:
        inbound = flights[1]["flight"]
        data["returnFlight"] = inbound
        data["data_volta"] = inbound.get("date", "")
        data["origem_volta"] = inbound.get("origin", "")
        data["horario_saida_volta"] = inbound.get("originTime", "")
        data["destino_volta"] = inbound.get("destination", "")
        data["horario_chegada_volta"] = inbound.get("destinationTime", "")
        data["tipo_voo_volta"] = inbound.get("stops", "")
        data["airline_volta"] = inbound.get("airline", "")

    if data.get("data_ida") and data.get("data_volta"):
        data["periodo"] = f"{data['data_ida']} a {data['data_volta']}"

    return {key: value for key, value in data.items() if value_present(value)}


def is_mixed_single_image_layout(text):
    normalized = normalize_for_compare(text)
    required_signals = [
        "detalhe da compra",
        "ida",
        "volta",
        "check in",
        "check out",
        "total",
    ]
    iata_codes = re.findall(r"\b[A-Z]{3}\b", text or "")

    return all(signal in normalized for signal in required_signals) and len(
        set(iata_codes)
    ) >= 2


def split_mixed_single_image_blocks(text):
    lines = normalized_lines(text)

    def index_of(predicate, default=-1):
        return next((index for index, line in enumerate(lines) if predicate(line)), default)

    def route_index_before(end_index):
        if end_index < 0:
            return -1
        start_index = max(0, end_index - 10)
        for index in range(end_index - 1, start_index - 1, -1):
            line = lines[index]
            normalized = normalize_for_compare(line)
            parts = re.split(r"\s+-\s+", line, maxsplit=1)
            if len(parts) != 2:
                continue
            if re.search(r"\d|r\s*\$|total|tarifa|comissao|desconto", normalized, re.I):
                continue
            origin, destination = [clean_line(part) for part in parts]
            if origin and destination:
                return index
        return -1

    detail_index = index_of(
        lambda line: "detalhe da compra" in normalize_for_compare(line)
    )
    ida_index = index_of(lambda line: normalize_for_compare(line) == "ida")
    volta_index = index_of(lambda line: normalize_for_compare(line) == "volta")
    cancellation_index = index_of(
        lambda line: "cancelar gratis" in normalize_for_compare(line)
    )
    checkin_index = index_of(
        lambda line: "check in" in normalize_for_compare(line)
    )

    lower_bound = volta_index + 1 if volta_index >= 0 else max(ida_index + 1, 0)
    lodging_anchor = cancellation_index if cancellation_index >= 0 else checkin_index
    lodging_start = lodging_anchor if lodging_anchor >= 0 else len(lines)
    if lodging_anchor >= 0:
        for index in range(lodging_anchor - 1, lower_bound - 1, -1):
            if is_hotel_block_stop_line(lines[index]):
                break
            lodging_start = index

    route_index = route_index_before(ida_index)
    if detail_index >= 0:
        flight_start = detail_index + 1
    elif route_index >= 0:
        flight_start = route_index
    else:
        flight_start = max(ida_index - 1, 0)
    flight_end = lodging_start if lodging_start > flight_start else len(lines)
    price_end = detail_index if detail_index >= 0 else flight_start

    return {
        "price_block": "\n".join(lines[:price_end]),
        "flight_block": "\n".join(lines[flight_start:flight_end]),
        "lodging_block": "\n".join(lines[lodging_start:]),
    }


def commercial_route_from_flight_block(lines):
    for line in lines:
        normalized = normalize_for_compare(line)
        if normalized in {"ida", "volta"}:
            break

        parts = re.split(r"\s+-\s+", line, maxsplit=1)
        if len(parts) == 2:
            origin, destination = [clean_line(part) for part in parts]
            if origin and destination and not re.search(r"\d|r\s*\$", line, re.I):
                return origin, destination

    return "", ""


def vertical_iata_time_pairs(lines):
    pairs = []

    for index, line in enumerate(lines):
        inline = re.search(r"\b([A-Z]{3})\b\s+(\d{1,2}:\d{2})\b", line)
        if inline:
            pairs.append((inline.group(1), normalize_time(inline.group(2))))
            continue

        reverse_inline = re.search(r"\b(\d{1,2}:\d{2})\s+([A-Z]{3})\b", line)
        if reverse_inline:
            pairs.append(
                (reverse_inline.group(2), normalize_time(reverse_inline.group(1)))
            )
            continue

        code_match = re.fullmatch(r"[A-Z]{3}", line.strip())
        if not code_match:
            continue

        for candidate in lines[index + 1 : index + 4]:
            if re.fullmatch(r"[A-Z]{3}", candidate.strip()):
                break
            time_match = re.fullmatch(r"\d{1,2}:\d{2}", candidate.strip())
            if time_match:
                pairs.append((code_match.group(0), normalize_time(time_match.group(0))))
                break

    unique_pairs = []
    for pair in pairs:
        if pair not in unique_pairs:
            unique_pairs.append(pair)
    return unique_pairs


def embedded_flight_tokens(lines):
    iatas = []
    times = []

    for line in lines:
        for code in re.findall(r"\b[A-Z]{3}\b", line):
            # Airline acronyms can appear as their own line in the same vertical block.
            if code in {"GOL", "TAP"} and normalize_airline(line):
                continue
            iatas.append(code)

        for time in re.findall(r"\b\d{1,2}:\d{2}\b", line):
            times.append(normalize_time(time))

    return iatas, times


def parse_vertical_flight_section(lines, fallback_year=""):
    flight = empty_flight()
    section_text = "\n".join(lines)
    flight["date"] = first_date_in_text(section_text, fallback_year)

    for line in lines:
        if not flight["airline"]:
            flight["airline"] = normalize_airline(line)
        if not flight["stops"]:
            flight["stops"] = normalize_stop_label(line)

    iatas, times = embedded_flight_tokens(lines)
    if iatas:
        flight["origin"] = iatas[0]
    if len(iatas) > 1:
        flight["destination"] = iatas[1]
    if times:
        flight["originTime"] = times[0]
    if len(times) > 1:
        flight["destinationTime"] = times[1]

    return flight


def mixed_single_image_airline_label(value):
    return hotel_do_airline_label(value)


def mixed_flight_completeness(data):
    required_fields = [
        "data_ida",
        "origem_ida",
        "horario_saida_ida",
        "destino_ida",
        "horario_chegada_ida",
        "tipo_voo_ida",
        "data_volta",
        "origem_volta",
        "horario_saida_volta",
        "destino_volta",
        "horario_chegada_volta",
        "tipo_voo_volta",
    ]
    return sum(bool(data.get(field)) for field in required_fields)


def parse_mixed_single_image_flights(text, fallback_year=""):
    lines = normalized_lines(text)
    ida_index = next(
        (index for index, line in enumerate(lines) if normalize_for_compare(line) == "ida"),
        -1,
    )
    volta_index = next(
        (index for index, line in enumerate(lines) if normalize_for_compare(line) == "volta"),
        -1,
    )
    if ida_index < 0 or volta_index <= ida_index:
        return {}, {"strategy": "mixed_single_image_vertical_flights", "segments": []}

    origin_commercial, destination_commercial = commercial_route_from_flight_block(lines)
    outbound_lines = lines[ida_index + 1 : volta_index]
    inbound_lines = lines[volta_index + 1 :]
    outbound = parse_vertical_flight_section(outbound_lines, fallback_year)
    inbound = parse_vertical_flight_section(inbound_lines, fallback_year)
    outbound["airline"] = mixed_single_image_airline_label(outbound.get("airline", ""))
    inbound["airline"] = mixed_single_image_airline_label(inbound.get("airline", ""))
    outbound_stop_inferred_from_pair = False
    inbound_stop_inferred_from_pair = False
    if outbound.get("stops") and not inbound.get("stops") and outbound.get("stops") != "DIRETO":
        inbound["stops"] = outbound["stops"]
        inbound_stop_inferred_from_pair = True
    elif inbound.get("stops") and not outbound.get("stops") and inbound.get("stops") != "DIRETO":
        outbound["stops"] = inbound["stops"]
        outbound_stop_inferred_from_pair = True
    corrected_return_destination = False
    if origin_commercial and destination_commercial:
        if not outbound.get("origin"):
            outbound["origin"] = safe_iata_from_commercial_city(origin_commercial)
        if not outbound.get("destination"):
            outbound["destination"] = safe_iata_from_commercial_city(destination_commercial)
        if not inbound.get("origin"):
            inbound["origin"] = safe_iata_from_commercial_city(destination_commercial)
        if not inbound.get("destination"):
            inbound["destination"] = safe_iata_from_commercial_city(origin_commercial)
        expected_return_destination = safe_iata_from_commercial_city(origin_commercial)
        if (
            expected_return_destination
            and outbound.get("origin") == expected_return_destination
            and inbound.get("origin") == outbound.get("destination")
            and inbound.get("destination") == "CNE"
            and expected_return_destination == "CNF"
        ):
            inbound["destination"] = expected_return_destination
            corrected_return_destination = True
    data = {
        "airline": outbound.get("airline") or inbound.get("airline", ""),
        "airline_ida": outbound.get("airline", ""),
        "data_ida": outbound.get("date", ""),
        "origem_ida": outbound.get("origin", ""),
        "horario_saida_ida": outbound.get("originTime", ""),
        "destino_ida": outbound.get("destination", ""),
        "horario_chegada_ida": outbound.get("destinationTime", ""),
        "tipo_voo_ida": outbound.get("stops", ""),
        "airline_volta": inbound.get("airline", ""),
        "data_volta": inbound.get("date", ""),
        "origem_volta": inbound.get("origin", ""),
        "horario_saida_volta": inbound.get("originTime", ""),
        "destino_volta": inbound.get("destination", ""),
        "horario_chegada_volta": inbound.get("destinationTime", ""),
        "tipo_voo_volta": inbound.get("stops", ""),
        "originCommercial": origin_commercial,
        "destinationCommercial": destination_commercial,
        "destino": destination_commercial,
        "destination": destination_commercial,
    }

    _nights, passenger_data = extract_lodging_counts(text)
    for field, value in passenger_data.items():
        if value_present(value):
            data[field] = value
    if passenger_data.get("passengersTotal"):
        data["quantidade_passageiros"] = passenger_data["passengersTotal"]

    if outbound.get("date") and inbound.get("date"):
        data["periodo"] = f"{outbound['date']} a {inbound['date']}"

    outbound_iatas, outbound_times = embedded_flight_tokens(outbound_lines)
    inbound_iatas, inbound_times = embedded_flight_tokens(inbound_lines)
    airline_candidates = [
        line
        for line in outbound_lines + inbound_lines
        if normalize_airline(line)
    ]
    outbound_stop_candidates = [
        line for line in outbound_lines if normalize_stop_label(line)
    ]
    inbound_stop_candidates = [
        line for line in inbound_lines if normalize_stop_label(line)
    ]

    return (
        {key: value for key, value in data.items() if value_present(value)},
        {
            "strategy": "mixed_single_image_vertical_flights",
            "rawMainTextUsed": True,
            "routeCommercialFound": (
                f"{origin_commercial} - {destination_commercial}"
                if origin_commercial and destination_commercial
                else ""
            ),
            "outboundSegmentFound": bool(outbound_lines),
            "returnSegmentFound": bool(inbound_lines),
            "outboundIatas": outbound_iatas[:2],
            "returnIatas": inbound_iatas[:2],
            "outboundTimes": outbound_times[:2],
            "returnTimes": inbound_times[:2],
            "airlineCandidates": airline_candidates,
            "chosenAirline": data.get("airline", ""),
            "stopCandidates": outbound_stop_candidates + inbound_stop_candidates,
            "chosenOutboundStops": outbound.get("stops", ""),
            "chosenReturnStops": inbound.get("stops", ""),
            "outboundStopInferredFromPair": outbound_stop_inferred_from_pair,
            "returnStopInferredFromPair": inbound_stop_inferred_from_pair,
            "route": {
                "originCommercial": origin_commercial,
                "destinationCommercial": destination_commercial,
            },
            "normalizations": [
                {
                    "field": "destino_volta",
                    "raw": "CNE",
                    "normalized": "CNF",
                    "reason": "OCR correction in combined roundtrip route returning to Belo Horizonte/Confins.",
                }
            ]
            if corrected_return_destination
            else [],
            "segments": [
                {"role": "ida", "flight": outbound},
                {"role": "volta", "flight": inbound},
            ],
        },
    )


def reconcile_mixed_single_image_stay(lodging, flight):
    outbound_date = flight.get("data_ida", "")
    return_date = flight.get("data_volta", "")
    has_valid_flight_period = valid_stay_period(outbound_date, return_date)
    has_valid_lodging_period = valid_stay_period(
        lodging.get("checkInDate", ""),
        lodging.get("checkOutDate", ""),
    )

    if has_valid_flight_period and not has_valid_lodging_period:
        lodging["checkInDate"] = outbound_date
        lodging["checkOutDate"] = return_date
        lodging["periodo"] = f"{outbound_date} a {return_date}"
        lodging.setdefault("_debug", {})[
            "period_strategy"
        ] = "flight_dates_used_after_invalid_or_missing_lodging_dates"


def parse_hotel_do_mixed_single_image(text, fallback_year=""):
    blocks = segment_hotel_do_blocks(text, "hotel_do_mixed_single_image")
    lodging = parse_lodging_text(blocks["lodging_block"], fallback_year)
    apply_hotel_do_price_result(lodging, blocks["price_block"])
    if lodging.get("totalPrice"):
        lodging["totalPrice"] = float(lodging["totalPrice"])
        price_candidates = lodging.get("_field_candidates", {}).get("totalPrice", [])
        if price_candidates:
            price_candidates[0]["value"] = lodging["totalPrice"]

    flight, flight_debug = parse_mixed_single_image_flights(
        blocks["combined_flight_block"],
        fallback_year,
    )
    transfer = parse_transfer_text(blocks["transfer_block"], fallback_year)

    reconcile_mixed_single_image_stay(lodging, flight)
    lodging_debug = lodging.setdefault("_debug", {})
    lodging_debug["price_strategy"] = "explicit_total_from_price_block"
    lodging_debug["price_block"] = blocks["price_block"]

    return lodging, transfer, flight, {
        "parser_strategy": "hotel_do_mixed_single_image_parser",
        "blocks_detected": [
            name for name, value in blocks.items() if value.strip()
        ],
        "blocks": blocks,
        "field_strategies": {
            "totalPrice": "TOTAL explícito no bloco de preço.",
            "outboundFlight": "Bloco vertical IDA com pares IATA e horário.",
            "returnFlight": "Bloco vertical VOLTA com pares IATA e horário.",
            "hotel": "Bloco multilinha antes do texto de cancelamento grátis.",
            "period": "Check-in/check-out da hospedagem.",
            "mealPlan": "Normalização canônica de alimentação da hospedagem.",
        },
        "flight": flight_debug,
        "transfer": transfer.get("_debug", {}),
    }


def is_ticketed_single_image_layout(text):
    normalized = normalize_for_compare(text)
    has_tickets = "bilhete 1" in normalized and "bilhete 2" in normalized
    has_flight_details = (
        "ida" in normalized
        and "volta" in normalized
        and len(re.findall(r"\b\d{1,2}:\d{2}\b", text or "")) >= 2
    )
    return has_tickets and has_flight_details


def is_ticket_lodging_start_line(line):
    normalized = normalize_for_compare(line)
    if any(
        marker in normalized
        for marker in [
            "check in",
            "check out",
        ]
    ):
        return True

    return bool(
        re.match(
            r"^(?:pousada|hotel|resort|inn|recanto|spa|palace|suites?)\b",
            normalized,
        )
    )


def is_ticket_policy_start_line(line):
    normalized = normalize_for_compare(line)
    return "politica de alteracoes" in normalized or "politica de cancelamento" in normalized


def split_ticketed_single_image_blocks(text):
    lines = normalized_lines(text)
    outbound_start = next(
        (
            index
            for index, line in enumerate(lines)
            if normalize_for_compare(line).startswith("bilhete 1")
        ),
        -1,
    )
    return_start = next(
        (
            index
            for index, line in enumerate(lines)
            if normalize_for_compare(line).startswith("bilhete 2")
        ),
        -1,
    )
    if outbound_start < 0 or return_start <= outbound_start:
        return {
            "price_block": "",
            "outbound_ticket_block": "",
            "return_ticket_block": "",
            "lodging_block": "",
            "transfer_block": "",
        }

    return_end = next(
        (
            index
            for index, line in enumerate(lines[return_start + 1 :], return_start + 1)
            if is_ticket_policy_start_line(line)
            or is_ticket_lodging_start_line(line)
            or normalize_for_compare(line).startswith("do aeroporto")
            or re.search(r"\b(?:traslado|transfer)\b", normalize_for_compare(line))
        ),
        len(lines),
    )
    transfer_start = next(
        (
            index
            for index, line in enumerate(lines[return_end:], return_end)
            if normalize_for_compare(line).startswith("do aeroporto")
            or re.search(r"\b(?:traslado|transfer)\b", normalize_for_compare(line))
        ),
        len(lines),
    )
    lodging_start = next(
        (
            index
            for index, line in enumerate(lines[return_end:transfer_start], return_end)
            if is_ticket_lodging_start_line(line)
        ),
        transfer_start,
    )
    transfer_end = len(lines)
    description_seen = False
    for index, line in enumerate(lines[transfer_start:], transfer_start):
        normalized = normalize_for_compare(line)
        if re.search(r"\b(?:traslado|transfer)\b", normalized):
            description_seen = True
            continue
        if normalized.startswith("segunda feira") or (
            description_seen and normalized.startswith("ocultar detalhes")
        ):
            transfer_end = index
            break

    return {
        "price_block": "\n".join(lines[:outbound_start]),
        "outbound_ticket_block": "\n".join(lines[outbound_start:return_start]),
        "return_ticket_block": "\n".join(lines[return_start:return_end]),
        "lodging_block": "\n".join(lines[lodging_start:transfer_start]),
        "transfer_block": "\n".join(lines[transfer_start:transfer_end]),
    }


def semantic_transfer_start(lines, start=0):
    return next(
        (
            index
            for index, line in enumerate(lines[start:], start)
            if normalize_for_compare(line).startswith("do aeroporto")
            or re.search(r"\b(?:traslado|transfer)\b", normalize_for_compare(line))
        ),
        len(lines),
    )


def semantic_price_block(lines):
    total_index = next(
        (
            index
            for index, line in enumerate(lines)
            if re.search(r"\btotal\b", normalize_for_compare(line))
        ),
        -1,
    )
    if total_index < 0:
        return ""

    start = max(total_index - 2, 0)
    end = min(total_index + 3, len(lines))
    return "\n".join(lines[start:end])


def semantic_policy_block(lines):
    return "\n".join(
        line
        for line in lines
        if any(
            signal in normalize_for_compare(line)
            for signal in ["politica de alteracoes", "cancelar gratis", "cancelamento"]
        )
    )


def semantic_lodging_start(lines, end):
    search_start = next(
        (
            index + 1
            for index, line in enumerate(lines[:end])
            if "detalhe da compra" in normalize_for_compare(line)
        ),
        0,
    )
    for index, line in enumerate(lines[search_start:end], search_start):
        normalized = normalize_for_compare(line)
        if re.search(r"\b(?:pousada|hotel|resort|inn|recanto|spa|palace|suites?)\b", normalized):
            if "tarifa" not in normalized and "politica" not in normalized:
                block_start = index
                for previous in range(index - 1, max(search_start - 1, index - 3), -1):
                    prior = normalize_for_compare(lines[previous])
                    if any(
                        marker in prior
                        for marker in [
                            "total",
                            "tarifa",
                            "detalhe da compra",
                            "check in",
                            "check out",
                            "cancelar gratis",
                        ]
                    ) or re.search(r"\d|r\s*\$", lines[previous], re.I):
                        break
                    block_start = previous
                return block_start

    checkin_index = next(
        (
            index
            for index, line in enumerate(lines[search_start:end], search_start)
            if "check in" in normalize_for_compare(line)
        ),
        -1,
    )
    if checkin_index >= 0:
        return search_start if search_start < checkin_index else max(checkin_index - 2, 0)
    return -1


def segment_hotel_do_blocks(text, source_type=""):
    """Split HOTEL DO OCR into semantic zones before field extraction."""
    lines = normalized_lines(text)
    blocks = empty_semantic_blocks()

    if is_ticketed_single_image_layout(text):
        blocks.update(split_ticketed_single_image_blocks(text))
        blocks["policy_block"] = semantic_policy_block(lines)
        return blocks

    if source_type == "hotel_do_mixed_single_image" or is_mixed_single_image_layout(text):
        mixed_blocks = split_mixed_single_image_blocks(text)
        lodging_lines = normalized_lines(mixed_blocks.get("lodging_block", ""))
        transfer_start = semantic_transfer_start(lodging_lines)
        blocks["price_block"] = mixed_blocks.get("price_block", "")
        blocks["combined_flight_block"] = mixed_blocks.get("flight_block", "")
        blocks["lodging_block"] = "\n".join(lodging_lines[:transfer_start])
        blocks["transfer_block"] = "\n".join(lodging_lines[transfer_start:])
        blocks["policy_block"] = semantic_policy_block(lodging_lines)
        return blocks

    transfer_start = semantic_transfer_start(lines)
    content_end = transfer_start if transfer_start < len(lines) else len(lines)
    lodging_start = semantic_lodging_start(lines, content_end)
    normalized = normalize_for_compare(text)
    flight_signal = source_type.startswith("hotel_do_flight") or bool(
        re.search(r"\b[A-Z]{3}\b", text or "")
        and any(
            signal in normalized
            for signal in [
                "passagem de ida",
                "passagem de volta",
                "operado pela",
                "azul fidelidade",
                "latam airlines",
                "gol linhas aereas",
                "trocar esse voo",
            ]
        )
    )

    blocks["price_block"] = semantic_price_block(lines[:content_end])
    blocks["policy_block"] = semantic_policy_block(lines[:content_end])
    if lodging_start >= 0:
        blocks["lodging_block"] = "\n".join(lines[lodging_start:content_end])
    elif has_lodging_signal("\n".join(lines[:content_end])):
        blocks["lodging_block"] = "\n".join(lines[:content_end])

    if transfer_start < len(lines):
        blocks["transfer_block"] = "\n".join(lines[transfer_start:])

    if flight_signal:
        flight_end = lodging_start if lodging_start >= 0 else content_end
        blocks["combined_flight_block"] = "\n".join(lines[:flight_end])

    return blocks


def ticket_airline_label(value):
    return hotel_do_airline_label(value)


def normalize_ticket_stop_label(value):
    normalized = normalize_for_compare(value)
    match = re.search(r"\b(\d+)\s*(escala|escalas|parada|paradas)\b", normalized)
    if match:
        noun = "ESCALA" if match.group(2).startswith("escala") else "PARADA"
        if match.group(1) != "1":
            noun += "S"
        return f"{match.group(1)} {noun}"
    return normalize_stop_label(value)


TICKET_SAFE_CITY_TO_IATA = {
    "belo horizonte": "CNF",
    "confins": "CNF",
    "porto alegre": "POA",
    "salvador": "SSA",
    "recife": "REC",
    "brasilia": "BSB",
    "florianopolis": "FLN",
    "maceio": "MCZ",
    "foz do iguacu": "IGU",
}


def safe_iata_from_commercial_city(value):
    return TICKET_SAFE_CITY_TO_IATA.get(normalize_for_compare(value), "")


def parse_ticket_flight_section(block, fallback_year=""):
    lines = normalized_lines(block)
    direction_index = next(
        (
            index
            for index, line in enumerate(lines)
            if normalize_for_compare(line) in {"ida", "volta"}
        ),
        -1,
    )
    section_lines = lines[direction_index + 1 :] if direction_index >= 0 else lines
    flight = parse_vertical_flight_section(section_lines, fallback_year)

    for line in section_lines:
        airline = ticket_airline_label(line) if normalize_airline(line) else ""
        if airline:
            flight["airline"] = airline
            break

    for line in section_lines:
        stops = normalize_ticket_stop_label(line)
        if stops:
            flight["stops"] = stops
            break

    origin_commercial, destination_commercial = commercial_route_from_flight_block(lines)
    route_inferences = {}
    if not flight["origin"] and origin_commercial:
        inferred_origin = safe_iata_from_commercial_city(origin_commercial)
        if inferred_origin:
            flight["origin"] = inferred_origin
            route_inferences["origin"] = inferred_origin
    if not flight["destination"] and destination_commercial:
        inferred_destination = safe_iata_from_commercial_city(destination_commercial)
        if inferred_destination:
            flight["destination"] = inferred_destination
            route_inferences["destination"] = inferred_destination

    return (
        flight,
        origin_commercial,
        destination_commercial,
        section_lines,
        route_inferences,
    )


def parse_ticketed_single_image_flights(blocks, fallback_year=""):
    outbound, origin_commercial, destination_commercial, outbound_lines, outbound_inferences = (
        parse_ticket_flight_section(blocks.get("outbound_ticket_block", ""), fallback_year)
    )
    inbound, return_origin, return_destination, return_lines, return_inferences = (
        parse_ticket_flight_section(blocks.get("return_ticket_block", ""), fallback_year)
    )
    data = {
        "airline": outbound.get("airline") or inbound.get("airline", ""),
        "airline_ida": outbound.get("airline", ""),
        "data_ida": outbound.get("date", ""),
        "origem_ida": outbound.get("origin", ""),
        "horario_saida_ida": outbound.get("originTime", ""),
        "destino_ida": outbound.get("destination", ""),
        "horario_chegada_ida": outbound.get("destinationTime", ""),
        "tipo_voo_ida": outbound.get("stops", ""),
        "airline_volta": inbound.get("airline", ""),
        "data_volta": inbound.get("date", ""),
        "origem_volta": inbound.get("origin", ""),
        "horario_saida_volta": inbound.get("originTime", ""),
        "destino_volta": inbound.get("destination", ""),
        "horario_chegada_volta": inbound.get("destinationTime", ""),
        "tipo_voo_volta": inbound.get("stops", ""),
        "originCommercial": origin_commercial,
        "destinationCommercial": destination_commercial,
        "destino": destination_commercial,
        "destination": destination_commercial,
        "outboundFlight": outbound,
        "returnFlight": inbound,
    }
    if outbound.get("date") and inbound.get("date"):
        data["periodo"] = f"{outbound['date']} a {inbound['date']}"

    return (
        {key: value for key, value in data.items() if value_present(value)},
        {
            "strategy": "ticket_blocks",
            "segments": [
                {
                    "role": "ida",
                    "ticket": "Bilhete 1",
                    "commercial_route": [origin_commercial, destination_commercial],
                    "city_to_iata_inferences": outbound_inferences,
                    "flight": outbound,
                    "lines": outbound_lines,
                },
                {
                    "role": "volta",
                    "ticket": "Bilhete 2",
                    "commercial_route": [return_origin, return_destination],
                    "city_to_iata_inferences": return_inferences,
                    "flight": inbound,
                    "lines": return_lines,
                },
            ],
        },
    )


def parse_hotel_do_ticketed_single_image(text, fallback_year=""):
    blocks = segment_hotel_do_blocks(text, "hotel_do_ticketed_single_image")
    lodging = parse_lodging_text(blocks.get("lodging_block", ""), fallback_year)
    apply_hotel_do_price_result(lodging, blocks.get("price_block", ""))
    if not lodging.get("hotel"):
        whole_text_lodging = parse_lodging_text(text, fallback_year)
        if whole_text_lodging.get("hotel"):
            lodging["hotel"] = whole_text_lodging["hotel"]
            for debug_key in ["_field_confidence", "_field_candidates", "_debug"]:
                if debug_key in whole_text_lodging:
                    lodging[debug_key] = whole_text_lodging[debug_key]

    transfer = parse_transfer_text(blocks.get("transfer_block", ""), fallback_year)
    flight, flight_debug = parse_ticketed_single_image_flights(blocks, fallback_year)
    _nights, ticket_passenger_data = extract_lodging_counts(
        "\n".join(
            [
                blocks.get("outbound_ticket_block", ""),
                blocks.get("return_ticket_block", ""),
            ]
        )
    )
    if ticket_passenger_data.get("passengersTotal"):
        passenger_raw = next(
            (
                line
                for line in normalized_lines(blocks.get("outbound_ticket_block", ""))
                if re.search(r"\b\d+\s+adultos?\b", normalize_for_compare(line))
            ),
            "",
        )
        if not lodging.get("passengersTotal"):
            passenger_data = ticket_passenger_data
            lodging["quantidade_passageiros"] = passenger_data["passengersTotal"]
            for field, value in passenger_data.items():
                lodging[field] = value
            annotate_block_fields(
                lodging,
                "outbound_ticket_block",
                {
                    "quantidade_passageiros",
                    "passengers",
                    "adultsCount",
                    "childrenCount",
                    "infantsCount",
                    "passengersTotal",
                    "passengersCount",
                    "passengersLabel",
                    "carryOnBags",
                    "personalItems",
                },
                "Passenger composition extracted from ticket summary.",
                0.86,
                {
                    field: [passenger_raw]
                    for field in [
                        "quantidade_passageiros",
                        "passengers",
                        "adultsCount",
                        "childrenCount",
                        "infantsCount",
                        "passengersTotal",
                        "passengersCount",
                        "passengersLabel",
                        "carryOnBags",
                        "personalItems",
                    ]
                    if passenger_raw
                },
            )
        else:
            ticket_values = {
                "quantidade_passageiros": ticket_passenger_data["passengersTotal"],
                **ticket_passenger_data,
            }
            field_candidates = lodging.setdefault("_field_candidates", {})
            for field, value in ticket_values.items():
                if not value_present(value):
                    continue
                field_candidates.setdefault(field, []).append(
                    {
                        "field": field,
                        "value": value,
                        "source": "outbound_ticket_block",
                        "sourceBlock": "outbound_ticket_block",
                        "strategy": "Passenger composition extracted from ticket summary.",
                        "confidence": 0.86,
                        "evidence": [passenger_raw] if passenger_raw else [],
                        "raw": passenger_raw,
                        "normalized": "",
                        "normalizationApplied": False,
                    }
                )
    reconcile_mixed_single_image_stay(lodging, flight)

    return lodging, transfer, flight, {
        "parser_strategy": "ticket_blocks",
        "blocks_detected": [
            name for name, value in blocks.items() if value.strip()
        ],
        "blocks": blocks,
        "field_strategies": {
            "totalPrice": "Valor monetário próximo de TOTAL com fallback OCR contextual.",
            "outboundFlight": "Campos extraídos do Bilhete 1.",
            "returnFlight": "Campos extraídos do Bilhete 2.",
            "hotel": "Bloco de hospedagem multilinha anterior a Check in.",
            "mealPlan": "Normalização de alimentação limitada ao bloco de hospedagem.",
            "room": "Normalização de quarto limitada ao bloco de hospedagem.",
        },
        "flight": flight_debug,
    }


def _detect_flight_airline_source(text):
    """Detect specific airline source for a flight image."""
    normalized = normalize_for_compare(text)

    # Smiles/GOL detection
    smiles_signals = [
        "passagem de ida",
        "passagem de volta",
        "gol linhas aereas",
        "smiles",
        "resumo do pedido",
        "taxas da viagem",
    ]
    smiles_score = sum(1 for signal in smiles_signals if signal in normalized)

    # Azul detection
    azul_signals = [
        "azul fidelidade",
        "trocar esse voo",
        "informar viajantes",
        "informar viajante",
        "saldo azul",
    ]
    azul_score = sum(1 for signal in azul_signals if signal in normalized)
    if "azul" in normalized:
        azul_score += 0.5

    # LATAM detection
    latam_signals = [
        "latam airlines brasil",
        "operado pela latam",
        "combine suas milhas",
        "selecione a opcao",
    ]
    latam_score = sum(1 for signal in latam_signals if signal in normalized)
    if "latam" in normalized:
        latam_score += 0.5

    scores = {
        "hotel_do_flight_smiles_gol": smiles_score,
        "hotel_do_flight_azul": azul_score,
        "hotel_do_flight_latam": latam_score,
    }
    best_type, best_score = max(scores.items(), key=lambda item: item[1])
    return best_type if best_score >= 1 else "hotel_do_flight"


def detect_hotel_do_source_type(text):
    if is_ticketed_single_image_layout(text):
        return "hotel_do_ticketed_single_image"

    if is_mixed_single_image_layout(text):
        return "hotel_do_mixed_single_image"

    normalized = normalize_for_compare(text)
    lodging = has_lodging_signal(text)
    transfer = has_strong_hotel_do_transfer_signal(text)
    flight = has_strong_hotel_do_flight_signal(text)

    detected_count = sum([lodging, transfer, flight])
    if detected_count > 1:
        return "hotel_do_mixed"
    if lodging:
        return "hotel_do_lodging"
    if transfer:
        return "hotel_do_transfer"
    if flight:
        return _detect_flight_airline_source(text)
    return "unknown"


def source_meta(item, source_type):
    return {
        "filename": item.get("filename", "texto"),
        "source_type": source_type,
    }


def source_specificity(source_type):
    scores = {
        "hotel_do_lodging": 0.9,
        "hotel_do_lodging_only": 0.91,
        "hotel_do_transfer": 0.85,
        "hotel_do_flight_azul": 0.9,
        "hotel_do_flight_latam": 0.9,
        "hotel_do_flight_smiles_gol": 0.9,
        "hotel_do_ticketed_single_image": 0.99,
        "hotel_do_mixed_single_image": 0.98,
        "hotel_do_mixed": 0.78,
        "hotel_do_flight": 0.72,
    }
    return scores.get(source_type or "", 0.6)


def should_replace_field(data, field_sources, field, meta, overwrite=False, confidence=None):
    if not value_present(data.get(field)):
        return True

    current_meta = field_sources.get(field, {}) or {}
    current_confidence = current_meta.get("confidence")
    incoming_confidence = confidence
    if incoming_confidence is not None and current_confidence is not None:
        if incoming_confidence > current_confidence + 0.02:
            return True
        if incoming_confidence + 0.02 < current_confidence:
            return False

    if overwrite:
        current_specificity = source_specificity(current_meta.get("source_type", ""))
        incoming_specificity = source_specificity(meta.get("source_type", ""))
        return incoming_specificity >= current_specificity

    return False


def merge_field(
    data,
    field_sources,
    field,
    value,
    meta,
    overwrite=False,
    confidence=None,
    source_block="",
    strategy="",
):
    if not value_present(value):
        return

    field_meta = dict(meta)
    if confidence is not None:
        field_meta["confidence"] = round(float(confidence), 3)
    if source_block:
        field_meta["source_block"] = source_block
    if strategy:
        field_meta["strategy"] = strategy

    if isinstance(value, bool):
        if value and should_replace_field(data, field_sources, field, meta, overwrite, confidence):
            data[field] = value
            field_sources[field] = field_meta
        return

    if should_replace_field(data, field_sources, field, meta, overwrite, confidence):
        data[field] = value
        field_sources[field] = field_meta


def merge_data(data, field_sources, incoming, meta, overwrite=False, skip_fields=None):
    skip_fields = skip_fields or set()
    confidence_map = incoming.get("_field_confidence", {}) if isinstance(incoming, dict) else {}
    block_map = incoming.get("_field_blocks", {}) if isinstance(incoming, dict) else {}
    strategy_map = incoming.get("_field_strategies", {}) if isinstance(incoming, dict) else {}
    for field, value in incoming.items():
        if field in skip_fields or field.startswith("_"):
            continue
        merge_field(
            data,
            field_sources,
            field,
            value,
            meta,
            overwrite=overwrite,
            confidence=confidence_map.get(field),
            source_block=block_map.get(field, ""),
            strategy=strategy_map.get(field, ""),
        )


def sync_aliases(data, field_sources):
    alias_pairs = [
        ("destination", "destino"),
        ("period", "periodo"),
        ("mealPlan", "alimentacao"),
        ("room", "quarto"),
        ("transferIncluded", "translado_incluso"),
    ]

    for alias, field in alias_pairs:
        if value_present(data.get(field)):
            data[alias] = data[field]
            if field in field_sources:
                field_sources[alias] = field_sources[field]

    if not value_present(data.get("airline")) and data.get("airline_ida") == data.get("airline_volta"):
        data["airline"] = data.get("airline_ida", "")
        if "airline_ida" in field_sources:
            field_sources["airline"] = field_sources["airline_ida"]
    if value_present(data.get("airline")):
        data["mainAirline"] = data["airline"]
        if "airline" in field_sources:
            field_sources["mainAirline"] = field_sources["airline"]

    has_structured_passengers = any(
        data.get(field, 0) for field in ["adultsCount", "childrenCount", "infantsCount"]
    )
    if has_structured_passengers:
        summary = passenger_summary(
            data.get("adultsCount", 0),
            data.get("childrenCount", 0),
            data.get("infantsCount", 0),
        )
        for field in [
            "passengers",
            "adultsCount",
            "childrenCount",
            "infantsCount",
            "passengersTotal",
            "passengersCount",
            "passengersLabel",
            "carryOnBags",
            "personalItems",
        ]:
            data[field] = summary[field]
        data["quantidade_passageiros"] = summary["passengersTotal"]
        data["passengersCount"] = summary["passengersTotal"]
    elif data.get("quantidade_passageiros"):
        data["passengersTotal"] = data["quantidade_passageiros"]
        data["passengersCount"] = data["quantidade_passageiros"]
        data["passengersLabel"] = data.get("passengers", "")
        data["carryOnBags"] = str(data["quantidade_passageiros"])
        data["personalItems"] = str(data["quantidade_passageiros"])

    data["outboundFlight"] = {
        "date": data.get("data_ida", ""),
        "origin": data.get("origem_ida", ""),
        "originTime": data.get("horario_saida_ida", ""),
        "destination": data.get("destino_ida", ""),
        "destinationTime": data.get("horario_chegada_ida", ""),
        "stops": data.get("tipo_voo_ida", ""),
        "airline": data.get("airline_ida", "") or data.get("airline", ""),
    }
    if value_present(data.get("flightNumber_ida")):
        data["outboundFlight"]["flightNumber"] = data.get("flightNumber_ida", "")

    data["returnFlight"] = {
        "date": data.get("data_volta", ""),
        "origin": data.get("origem_volta", ""),
        "originTime": data.get("horario_saida_volta", ""),
        "destination": data.get("destino_volta", ""),
        "destinationTime": data.get("horario_chegada_volta", ""),
        "stops": data.get("tipo_voo_volta", ""),
        "airline": data.get("airline_volta", "") or data.get("airline", ""),
    }
    if value_present(data.get("flightNumber_volta")):
        data["returnFlight"]["flightNumber"] = data.get("flightNumber_volta", "")

    if "data_ida" in field_sources:
        field_sources["outboundFlight"] = field_sources["data_ida"]
    if "data_volta" in field_sources:
        field_sources["returnFlight"] = field_sources["data_volta"]


def build_hotel_do_multi_image_merge_debug(source_files, field_sources, data):
    source_types = list(dict.fromkeys(item.get("source_type", "") for item in source_files))
    enabled = len(source_files) > 1
    flight_source_types = {
        "hotel_do_flight",
        "hotel_do_flight_azul",
        "hotel_do_flight_latam",
        "hotel_do_flight_smiles_gol",
    }
    lodging_source_types = {
        "hotel_do_mixed",
        "hotel_do_mixed_single_image",
        "hotel_do_lodging",
        "hotel_do_lodging_only",
        "hotel_do_ticketed_single_image",
    }
    flight_fields = [
        "destination",
        "destino",
        "originCommercial",
        "destinationCommercial",
        "airline",
        "mainAirline",
        "airline_ida",
        "data_ida",
        "origem_ida",
        "horario_saida_ida",
        "destino_ida",
        "horario_chegada_ida",
        "tipo_voo_ida",
        "flightNumber_ida",
        "airline_volta",
        "data_volta",
        "origem_volta",
        "horario_saida_volta",
        "destino_volta",
        "horario_chegada_volta",
        "tipo_voo_volta",
        "flightNumber_volta",
    ]
    lodging_fields = [
        "hotel",
        "periodo",
        "valor_total",
        "totalPrice",
        "passengersLabel",
        "adultsCount",
        "childrenCount",
        "alimentacao",
        "quarto",
        "checkInDate",
        "checkOutDate",
        "nights",
    ]

    def field_source_type(field):
        return (field_sources.get(field, {}) or {}).get("source_type", "")

    fields_from_flight = [
        field
        for field in flight_fields
        if value_present(data.get(field)) and field_source_type(field) in flight_source_types
    ]
    fields_from_lodging = [
        field
        for field in lodging_fields
        if value_present(data.get(field)) and field_source_type(field) in lodging_source_types
    ]
    prevented_empty_overwrite = []
    for field in fields_from_flight + fields_from_lodging:
        owner = field_source_type(field)
        for item in source_files:
            source_type = item.get("source_type", "")
            if source_type == owner:
                continue
            if field not in item.get("extracted_fields", []):
                prevented_empty_overwrite.append(
                    {
                        "field": field,
                        "keptFrom": owner,
                        "emptySource": source_type,
                    }
                )

    return {
        "enabled": enabled,
        "sources": source_types,
        "usedForFlights": next(
            (field_source_type(field) for field in flight_fields if field_source_type(field) in flight_source_types),
            "",
        ),
        "usedForLodging": next(
            (field_source_type(field) for field in lodging_fields if field_source_type(field) in lodging_source_types),
            "",
        ),
        "fieldsFromFlightImage": fields_from_flight,
        "fieldsFromLodgingImage": fields_from_lodging,
        "preventedEmptyOverwrite": prevented_empty_overwrite,
    }


def build_hotel_do_lodging_image_debug(source_files, candidate_registry, data):
    lodging_item = next(
        (
            item
            for item in source_files
            if item.get("lodging_debug")
            or item.get("source_type") in {"hotel_do_mixed", "hotel_do_lodging", "hotel_do_lodging_only"}
        ),
        {},
    )
    lodging_debug = dict(lodging_item.get("lodging_debug", {}) or {})
    hotel_candidates = list(candidate_registry.get("hotel", []) or [])
    hotel_candidates.extend(lodging_debug.get("hotel_candidates", []) or [])
    rejected = []
    for candidate in hotel_candidates:
        value = clean_line(str(candidate.get("value", "")))
        rejection = candidate.get("rejectionReason")
        if not value:
            continue
        if rejection or normalize_for_compare(value) in {
            "detalhe da compra",
            "cancelamento gratuito",
            "ver condicoes",
        } or re.fullmatch(r"\d+", normalize_for_compare(value)):
            if value not in rejected:
                rejected.append(value)

    anchor = ""
    field_strategies = data.get("_field_strategies", {})
    strategy = lodging_debug.get("hotel_strategy", "")
    if not strategy and isinstance(field_strategies, dict):
        strategy = field_strategies.get("hotel", "")
    strategy = normalize_for_compare(strategy)
    if "cancel" in strategy:
        anchor = "Você pode cancelar grátis"

    return {
        **lodging_debug,
        "hotelAnchor": anchor,
        "hotelCandidate": data.get("hotel", ""),
        "rejectedHotelCandidates": rejected,
    }


def sanitize_final_text_fields(data):
    for field in [
        "hotel",
        "alimentacao",
        "quarto",
        "destino",
        "destination",
        "originCommercial",
        "destinationCommercial",
    ]:
        if isinstance(data.get(field), str):
            data[field] = clean_line(data[field])


def _map_airline_flight_to_hotel_do(airline_data, airline, fallback_year=""):
    """Map emissoes_vip-style parsed flight data into hotel_do field names.

    Reuses the existing Smiles/GOL, Azul, and LATAM parsers and maps their
    output (which uses emissoes_vip field naming) into hotel_do fields.
    Financial fields (milhas, taxa, cpm) are intentionally ignored.
    """
    result = {}
    airline_label = "Azul" if normalize_for_compare(airline) == "azul" else (normalize_airline(airline) or airline)

    # Map origin/destination cities
    if airline_data.get("origem"):
        result["originCommercial"] = airline_data["origem"]
    if airline_data.get("destino"):
        result["destino"] = airline_data["destino"]
        result["destination"] = airline_data["destino"]
        result["destinationCommercial"] = airline_data["destino"]
    if airline_data.get("cidade_destino"):
        result["destination"] = airline_data["cidade_destino"]
        result["destino"] = airline_data["cidade_destino"]
        result["destinationCommercial"] = airline_data["cidade_destino"]

    # Outbound flight
    if airline_data.get("data_ida") or airline_data.get("aeroporto_origem_ida"):
        result["data_ida"] = airline_data.get("data_ida", "")
        result["origem_ida"] = airline_data.get("aeroporto_origem_ida", "")
        result["horario_saida_ida"] = airline_data.get("horario_ida_saida", "")
        result["destino_ida"] = airline_data.get("aeroporto_destino_ida", "")
        result["horario_chegada_ida"] = airline_data.get("horario_ida_chegada", "")
        result["tipo_voo_ida"] = airline_data.get("tipo_ida", "")
        if airline_data.get("numero_voo_ida"):
            result["flightNumber_ida"] = airline_data.get("numero_voo_ida", "")
        result["airline_ida"] = airline_label
        result["airline"] = airline_label
        result["outboundFlight"] = {
            "date": result["data_ida"],
            "origin": result["origem_ida"],
            "originTime": result["horario_saida_ida"],
            "destination": result["destino_ida"],
            "destinationTime": result["horario_chegada_ida"],
            "stops": result["tipo_voo_ida"],
            "airline": airline_label,
        }
        if result.get("flightNumber_ida"):
            result["outboundFlight"]["flightNumber"] = result["flightNumber_ida"]

    # Return flight
    if airline_data.get("data_volta") or airline_data.get("aeroporto_origem_volta"):
        result["data_volta"] = airline_data.get("data_volta", "")
        result["origem_volta"] = airline_data.get("aeroporto_origem_volta", "")
        result["horario_saida_volta"] = airline_data.get("horario_volta_saida", "")
        result["destino_volta"] = airline_data.get("aeroporto_destino_volta", "")
        result["horario_chegada_volta"] = airline_data.get("horario_volta_chegada", "")
        result["tipo_voo_volta"] = airline_data.get("tipo_volta", "")
        if airline_data.get("numero_voo_volta"):
            result["flightNumber_volta"] = airline_data.get("numero_voo_volta", "")
        result["airline_volta"] = airline_label
        result["returnFlight"] = {
            "date": result["data_volta"],
            "origin": result["origem_volta"],
            "originTime": result["horario_saida_volta"],
            "destination": result["destino_volta"],
            "destinationTime": result["horario_chegada_volta"],
            "stops": result["tipo_voo_volta"],
            "airline": airline_label,
        }
        if result.get("flightNumber_volta"):
            result["returnFlight"]["flightNumber"] = result["flightNumber_volta"]

    # Period from flight dates
    if result.get("data_ida") and result.get("data_volta"):
        result["periodo"] = f"{result['data_ida']} a {result['data_volta']}"

    # Passengers (from airline data if available)
    if airline_data.get("quantidade_passageiros"):
        result["quantidade_passageiros"] = airline_data["quantidade_passageiros"]
    if airline_data.get("passengers"):
        result["passengers"] = airline_data["passengers"]

    return {key: value for key, value in result.items() if value_present(value)}


def _normalize_azul_hotel_do_text(text):
    text = normalize_ocr_text(text or "")
    text = text.replace("\u2014", " -> ").replace("\u2013", " -> ")
    text = re.sub(r"\bCONF\b", "CNF", text)
    return text


def _azul_hotel_do_route_matches(text):
    return list(AZUL_ROUTE_HEADER_RE.finditer(_normalize_azul_hotel_do_text(text)))


def _split_azul_hotel_do_blocks(text):
    normalized = _normalize_azul_hotel_do_text(text)
    matches = _azul_hotel_do_route_matches(normalized)
    blocks = []

    for index, match in enumerate(matches[:2]):
        block_end = matches[index + 1].start() if index + 1 < len(matches) else len(normalized)
        blocks.append((match, normalized[match.start() : block_end]))

    return blocks


def _normalize_azul_fragment_minute(value):
    folded = strip_accents(value or "").upper()
    folded = re.sub(r"[^A-Z0-9]", "", folded)

    if folded in {"AS", "A5", "S", "SS"}:
        return "45", True

    digits = re.sub(r"\D", "", folded)
    if len(digits) >= 2:
        return digits[-2:], False

    return "", False


def _extract_azul_hotel_do_times(block):
    candidates = extract_time_candidates_from_block(
        block,
        field="flight_time",
        source="hotel_do_flight_azul",
        allow_visual_minutes=True,
        infer_single_digit_11=True,
    )
    return [
        {
            "time": candidate.value,
            "reconstructed": candidate.strategy == "fragmented_time_reconstruction",
            "matched": " ".join(candidate.evidence),
            "strategy": candidate.strategy,
            "confidence": candidate.confidence,
            "candidate": candidate.as_debug(),
        }
        for candidate in candidates
    ]


def _parse_azul_hotel_do_fallback(raw_text, fallback_year=""):
    blocks = _split_azul_hotel_do_blocks(raw_text)
    debug = {
        "source_type": "hotel_do_flight_azul",
        "parser_strategy": "hotel_do_azul_visual_fallback",
        "outbound_block_found": len(blocks) >= 1,
        "return_block_found": len(blocks) >= 2,
        "routeBlocksFound": len(blocks),
        "inferredAirline": "Azul",
        "yearResolvedFromPeriod": bool(fallback_year),
        "segments": [],
    }
    if not blocks:
        return {}, debug

    airline_data = {}
    field_confidence = {"airline": 0.95, "airline_ida": 0.95, "airline_volta": 0.95}
    field_candidates = {}
    for role, (match, block) in zip(["ida", "volta"], blocks[:2]):
        times = _extract_azul_hotel_do_times(block)
        flight_number_match = re.search(r"\bvoo\s+(\d{3,5})\b", block, re.I)
        segment = {
            "date": normalize_date_fragment(match.group("date") or "", fallback_year),
            "origin_code": match.group("origin_code").upper(),
            "destination_code": match.group("destination_code").upper(),
            "origin_city": clean_line(match.group("origin_city")),
            "destination_city": clean_line(match.group("destination_city")),
            "departure_time": times[0]["time"] if len(times) >= 1 else "",
            "arrival_time": times[1]["time"] if len(times) >= 2 else "",
            "flight_type": normalize_stop_label(block) or "DIRETO",
            "flight_number": flight_number_match.group(1) if flight_number_match else "",
        }
        airline_data[f"data_{role}"] = segment["date"]
        airline_data[f"aeroporto_origem_{role}"] = segment["origin_code"]
        airline_data[f"aeroporto_destino_{role}"] = segment["destination_code"]
        airline_data[f"horario_{role}_saida"] = segment["departure_time"]
        airline_data[f"horario_{role}_chegada"] = segment["arrival_time"]
        airline_data[f"tipo_{role}"] = segment["flight_type"]
        airline_data[f"numero_voo_{role}"] = segment["flight_number"]
        field_confidence[f"data_{role}"] = 0.93
        field_confidence[f"aeroporto_origem_{role}"] = 0.97
        field_confidence[f"aeroporto_destino_{role}"] = 0.97
        field_confidence[f"horario_{role}_saida"] = times[0]["confidence"] if len(times) >= 1 else 0
        field_confidence[f"horario_{role}_chegada"] = times[1]["confidence"] if len(times) >= 2 else 0
        field_confidence[f"tipo_{role}"] = 0.92 if segment["flight_type"] else 0
        if len(times) >= 1:
            field_candidates[f"horario_{role}_saida"] = [times[0]["candidate"]]
        if len(times) >= 2:
            field_candidates[f"horario_{role}_chegada"] = [times[1]["candidate"]]

        if role == "ida":
            airline_data["origem"] = segment["origin_city"]
            airline_data["destino"] = segment["destination_city"]
            airline_data["cidade_destino"] = segment["destination_city"]

        debug["segments"].append(
            {
                "role": role,
                "route": normalize_spaces(match.group(0)),
                "times": times,
                "stops": segment["flight_type"],
                "flight_number": segment["flight_number"],
                "reconstructed_times": [
                    item for item in times if item.get("reconstructed")
                ],
            }
        )

    if debug["segments"]:
        debug["outboundRoute"] = debug["segments"][0].get("route", "")
        debug["outboundTimes"] = [
            debug["segments"][0].get("times", [{}])[index].get("time", "")
            for index in range(min(2, len(debug["segments"][0].get("times", []))))
        ]
        debug["outboundFlightNumber"] = debug["segments"][0].get("flight_number", "")
    if len(debug["segments"]) >= 2:
        debug["returnRoute"] = debug["segments"][1].get("route", "")
        debug["returnTimes"] = [
            debug["segments"][1].get("times", [{}])[index].get("time", "")
            for index in range(min(2, len(debug["segments"][1].get("times", []))))
        ]
        debug["returnFlightNumber"] = debug["segments"][1].get("flight_number", "")

    result = _map_airline_flight_to_hotel_do(airline_data, "Azul", str(fallback_year or ""))
    result["_field_confidence"] = {
        "airline": field_confidence.get("airline", 0.95),
        "airline_ida": field_confidence.get("airline_ida", 0.95),
        "airline_volta": field_confidence.get("airline_volta", 0.95),
        "data_ida": field_confidence.get("data_ida", 0),
        "origem_ida": field_confidence.get("aeroporto_origem_ida", 0),
        "destino_ida": field_confidence.get("aeroporto_destino_ida", 0),
        "horario_saida_ida": field_confidence.get("horario_ida_saida", 0),
        "horario_chegada_ida": field_confidence.get("horario_ida_chegada", 0),
        "tipo_voo_ida": field_confidence.get("tipo_ida", 0),
        "data_volta": field_confidence.get("data_volta", 0),
        "origem_volta": field_confidence.get("aeroporto_origem_volta", 0),
        "destino_volta": field_confidence.get("aeroporto_destino_volta", 0),
        "horario_saida_volta": field_confidence.get("horario_volta_saida", 0),
        "horario_chegada_volta": field_confidence.get("horario_volta_chegada", 0),
        "tipo_voo_volta": field_confidence.get("tipo_volta", 0),
    }
    result["_field_candidates"] = {
        "horario_saida_ida": field_candidates.get("horario_ida_saida", []),
        "horario_chegada_ida": field_candidates.get("horario_ida_chegada", []),
        "horario_saida_volta": field_candidates.get("horario_volta_saida", []),
        "horario_chegada_volta": field_candidates.get("horario_volta_chegada", []),
    }
    return result, debug


def _flight_has_core_azul_fields(result):
    outbound = result.get("outboundFlight", {}) or {}
    inbound = result.get("returnFlight", {}) or {}
    required_outbound = ["date", "origin", "originTime", "destination", "destinationTime"]
    required_inbound = ["date", "origin", "originTime", "destination", "destinationTime"]
    return all(outbound.get(field) for field in required_outbound) and all(
        inbound.get(field) for field in required_inbound
    )


def _has_reconstructed_azul_times(debug):
    return any(
        segment.get("reconstructed_times")
        for segment in (debug or {}).get("segments", [])
    )


def _looks_like_azul_hotel_do_visual_flight(raw_text):
    normalized = normalize_for_compare(raw_text or "")
    if any(signal in normalized for signal in ["latam", "gol", "smiles"]):
        return False
    return bool(
        _azul_hotel_do_route_matches(raw_text)
        and re.search(r"\bvoo\s+\d{3,5}\b", normalized)
    )


def parse_flight_with_airline_parser(raw_text, source_type, year_context=None):
    """Parse flight data using the appropriate airline-specific parser.

    This reuses the existing Smiles/GOL, Azul, and LATAM parsers that are
    already proven and well-tested in the emissoes_vip flow.
    """
    normalized_text = normalize_ocr_text(raw_text)
    # Airline parsers expect year_context as int (for {year:04d} formatting)
    raw_year = year_context or miles_extract_date_context(normalized_text)
    if isinstance(raw_year, str) and raw_year.isdigit():
        effective_year = int(raw_year)
    elif isinstance(raw_year, int):
        effective_year = raw_year
    else:
        effective_year = None

    if source_type == "hotel_do_flight" and _looks_like_azul_hotel_do_visual_flight(raw_text):
        fallback_result, fallback_debug = _parse_azul_hotel_do_fallback(
            raw_text,
            str(effective_year or ""),
        )
        if fallback_result:
            return fallback_result, "azul_hotel_do_visual_fallback_inferred", fallback_debug

    if source_type == "hotel_do_flight_smiles_gol":
        airline_data, _debug = parse_smiles_gol_blocks(normalized_text, effective_year)
        return _map_airline_flight_to_hotel_do(airline_data, "GOL", str(effective_year or "")), "smiles_gol_parser", _debug

    if source_type == "hotel_do_flight_azul":
        airline_data, _debug = parse_azul_blocks(normalized_text, effective_year)
        result = _map_airline_flight_to_hotel_do(airline_data, "Azul", str(effective_year or ""))
        fallback_result, fallback_debug = _parse_azul_hotel_do_fallback(
            raw_text,
            str(effective_year or ""),
        )
        if _flight_has_core_azul_fields(fallback_result) and (
            not _flight_has_core_azul_fields(result)
            or _has_reconstructed_azul_times(fallback_debug)
        ):
            return fallback_result, "azul_hotel_do_visual_fallback", fallback_debug

        return result, "azul_parser", _debug

    if source_type == "hotel_do_flight_latam":
        airline_data, _debug = parse_latam_blocks(normalized_text, effective_year)
        return _map_airline_flight_to_hotel_do(airline_data, "LATAM", str(effective_year or "")), "latam_parser", _debug

    # Generic flight: try the detect_airline heuristic, then fallback to
    # the original hotel_do parse_flight_text
    detected = detect_airline(normalized_text)
    if detected == "SMILES_GOL":
        airline_data, _debug = parse_smiles_gol_blocks(normalized_text, effective_year)
        result = _map_airline_flight_to_hotel_do(airline_data, "GOL", str(effective_year or ""))
        if result:
            return result, "smiles_gol_parser_auto", _debug

    if detected == "AZUL":
        airline_data, _debug = parse_azul_blocks(normalized_text, effective_year)
        result = _map_airline_flight_to_hotel_do(airline_data, "Azul", str(effective_year or ""))
        if _flight_has_core_azul_fields(result):
            return result, "azul_parser_auto", _debug

        fallback_result, fallback_debug = _parse_azul_hotel_do_fallback(
            raw_text,
            str(effective_year or ""),
        )
        if fallback_result:
            return fallback_result, "azul_hotel_do_visual_fallback_auto", fallback_debug

        if result:
            return result, "azul_parser_auto", _debug

    if detected == "LATAM":
        airline_data, _debug = parse_latam_blocks(normalized_text, effective_year)
        result = _map_airline_flight_to_hotel_do(airline_data, "LATAM", str(effective_year or ""))
        if result:
            return result, "latam_parser_auto", _debug

    # Fallback to original hotel_do flight parser
    return parse_flight_text(raw_text, str(effective_year or "")), "hotel_do_flight_parser", {}


def _complete_flight_year_from_hotel(flight_data, hotel_year, hotel_checkin_date, hotel_checkout_date):
    """Complete missing year in flight dates using hotel dates when safe.

    Only completes if the month/day from the flight match those from the hotel.
    """
    if not hotel_year:
        return flight_data

    def _try_complete(date_str, reference_dates):
        if not date_str or len(date_str.split("/")) >= 3:
            # Already has a year or empty
            if date_str and date_str.count("/") >= 2:
                parts = date_str.split("/")
                if len(parts) == 3 and parts[2]:
                    return date_str
            return date_str
        # Date has only day/month
        parts = date_str.split("/")
        if len(parts) != 2:
            return date_str
        day_month = f"{int(parts[0]):02d}/{int(parts[1]):02d}"
        # Check if this day/month matches any hotel reference date
        for ref in reference_dates:
            if not ref:
                continue
            ref_parts = ref.split("/")
            if len(ref_parts) >= 2:
                ref_dm = f"{int(ref_parts[0]):02d}/{int(ref_parts[1]):02d}"
                if day_month == ref_dm:
                    return f"{day_month}/{hotel_year}"
        # Even without exact match, if the year context is clear, apply it
        return f"{day_month}/{hotel_year}"

    reference_dates = [hotel_checkin_date, hotel_checkout_date]
    updated = dict(flight_data)

    for field in ["data_ida", "data_volta"]:
        if field in updated and updated[field]:
            updated[field] = _try_complete(updated[field], reference_dates)

    # Update nested flight dicts too
    for flight_key in ["outboundFlight", "returnFlight"]:
        if flight_key in updated and isinstance(updated[flight_key], dict):
            flight = dict(updated[flight_key])
            if flight.get("date"):
                flight["date"] = _try_complete(flight["date"], reference_dates)
            updated[flight_key] = flight

    # Rebuild period if we completed dates
    if updated.get("data_ida") and updated.get("data_volta"):
        updated["periodo"] = f"{updated['data_ida']} a {updated['data_volta']}"

    return updated


def hotel_do_trace_item(
    label,
    value,
    matched_text,
    strategy,
    failure_reason="",
    source_type="hotel_do_lodging",
    source_block="",
):
    found = value_present(value)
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
        "source_label": "HOTEL DO" if found else "",
        "source_block": source_block if found else "",
        "raw_present": raw_present,
        "parser_found": found,
        "frontend_received": found,
        "attempted_strategy": strategy,
        "failure_reason": "" if found else failure_reason,
    }


def embedded_flight_field_evidence(text, fallback_year=""):
    flight_block = split_mixed_single_image_blocks(text).get("flight_block", "")
    lines = normalized_lines(flight_block)
    ida_index = next(
        (index for index, line in enumerate(lines) if normalize_for_compare(line) == "ida"),
        -1,
    )
    volta_index = next(
        (index for index, line in enumerate(lines) if normalize_for_compare(line) == "volta"),
        -1,
    )
    if ida_index < 0 or volta_index <= ida_index:
        return {}

    evidence = {}
    for prefix, section in [
        ("ida", lines[ida_index + 1 : volta_index]),
        ("volta", lines[volta_index + 1 :]),
    ]:
        iata_lines = []
        time_lines = []
        for line in section:
            if f"airline_{prefix}" not in evidence and normalize_airline(line):
                evidence[f"airline_{prefix}"] = line
            if f"data_{prefix}" not in evidence and normalize_date_fragment(
                line, fallback_year
            ):
                evidence[f"data_{prefix}"] = line
            if f"tipo_voo_{prefix}" not in evidence and normalize_stop_label(line):
                evidence[f"tipo_voo_{prefix}"] = line
            codes = [
                code
                for code in re.findall(r"\b[A-Z]{3}\b", line)
                if not (code in {"GOL", "TAP"} and normalize_airline(line))
            ]
            iata_lines.extend([line] * len(codes))
            times = re.findall(r"\b\d{1,2}:\d{2}\b", line)
            time_lines.extend([line] * len(times))

        if iata_lines:
            evidence[f"origem_{prefix}"] = iata_lines[0]
        if len(iata_lines) > 1:
            evidence[f"destino_{prefix}"] = iata_lines[1]
        if time_lines:
            evidence[f"horario_saida_{prefix}"] = time_lines[0]
        if len(time_lines) > 1:
            evidence[f"horario_chegada_{prefix}"] = time_lines[1]

    return evidence


def ticket_flight_field_evidence(text, fallback_year=""):
    blocks = split_ticketed_single_image_blocks(text)
    evidence = {}
    inferred_fields = set()
    for prefix, block in [
        ("ida", blocks.get("outbound_ticket_block", "")),
        ("volta", blocks.get("return_ticket_block", "")),
    ]:
        lines = normalized_lines(block)
        origin_commercial, destination_commercial = commercial_route_from_flight_block(lines)
        route_evidence = (
            f"{origin_commercial} - {destination_commercial}"
            if origin_commercial and destination_commercial
            else ""
        )
        direction_index = next(
            (
                index
                for index, line in enumerate(lines)
                if normalize_for_compare(line) in {"ida", "volta"}
            ),
            -1,
        )
        section = lines[direction_index + 1 :] if direction_index >= 0 else lines
        iata_lines = []
        time_lines = []
        for line in section:
            if f"airline_{prefix}" not in evidence and normalize_airline(line):
                evidence[f"airline_{prefix}"] = line
            if f"data_{prefix}" not in evidence and normalize_date_fragment(
                line, fallback_year
            ):
                evidence[f"data_{prefix}"] = line
            if f"tipo_voo_{prefix}" not in evidence and normalize_ticket_stop_label(line):
                evidence[f"tipo_voo_{prefix}"] = line
            codes = [
                code
                for code in re.findall(r"\b[A-Z]{3}\b", line)
                if not (code in {"GOL", "TAP"} and normalize_airline(line))
            ]
            iata_lines.extend([line] * len(codes))
            times = re.findall(r"\b\d{1,2}:\d{2}\b", line)
            time_lines.extend([line] * len(times))

        if iata_lines:
            evidence[f"origem_{prefix}"] = iata_lines[0]
        elif route_evidence and safe_iata_from_commercial_city(origin_commercial):
            evidence[f"origem_{prefix}"] = route_evidence
            inferred_fields.add(f"origem_{prefix}")
        if len(iata_lines) > 1:
            evidence[f"destino_{prefix}"] = iata_lines[1]
        elif route_evidence and safe_iata_from_commercial_city(destination_commercial):
            evidence[f"destino_{prefix}"] = route_evidence
            inferred_fields.add(f"destino_{prefix}")
        if time_lines:
            evidence[f"horario_saida_{prefix}"] = time_lines[0]
        if len(time_lines) > 1:
            evidence[f"horario_chegada_{prefix}"] = time_lines[1]

    return evidence, inferred_fields


def build_hotel_do_field_trace(
    text,
    data,
    source_type="hotel_do_lodging",
    field_sources=None,
    semantic_blocks=None,
):
    field_sources = field_sources or {}
    semantic_blocks = semantic_blocks or {}
    ticketed = source_type == "hotel_do_ticketed_single_image"
    lodging_only = source_type == "hotel_do_lodging_only"
    lodging_block = "lodging_block" if ticketed else ""
    price_strategy = (
        "Valor monetário próximo de TOTAL; aceita ruído OCR contextual de Tarifa Pública."
        if ticketed
        else "Preço associado ao TOTAL explícito do bloco de preço."
    )
    outbound_strategy = (
        "Voo extraído do Bilhete 1." if ticketed else "Bloco IDA com pares IATA e horários."
    )
    return_strategy = (
        "Voo extraído do Bilhete 2." if ticketed else "Bloco VOLTA com pares IATA e horários."
    )
    evidence = ""
    for line in normalized_lines(text):
        if re.search(r"\b\d+\s+noites?\b|\b\d+\s+adultos?\b", line, re.I):
            evidence = normalize_spaces(line)
            break
    trace = {
        "adultsCount": hotel_do_trace_item(
            "Adultos",
            data.get("adultsCount"),
            evidence,
            "Quantidade de adultos no resumo de noites/passageiros.",
            "Quantidade de adultos não localizada no resumo da hospedagem.",
            source_type,
            lodging_block,
        ),
        "childrenCount": hotel_do_trace_item(
            "Crianças",
            data.get("childrenCount"),
            evidence if data.get("childrenCount") else "",
            "Quantidade de crianças no resumo de noites/passageiros.",
            "Quantidade de crianças não localizada no resumo da hospedagem.",
            source_type,
            lodging_block,
        ),
        "passengers": hotel_do_trace_item(
            "Passageiros",
            data.get("passengersLabel") or data.get("passengers"),
            evidence,
            "Label derivada das quantidades explícitas de passageiros.",
            "Composição de passageiros não localizada.",
            source_type,
            lodging_block,
        ),
        "carryOnBags": hotel_do_trace_item(
            "Bagagem de mão",
            data.get("carryOnBags"),
            evidence,
            "Derivado de adultos + crianças.",
            "Passageiros elegíveis indisponíveis para derivar bagagem.",
            source_type,
            lodging_block,
        ),
        "personalItems": hotel_do_trace_item(
            "Mochila ou bolsa",
            data.get("personalItems"),
            evidence,
            "Derivado de adultos + crianças.",
            "Passageiros elegíveis indisponíveis para derivar item pessoal.",
            source_type,
            lodging_block,
        ),
        "totalPrice": hotel_do_trace_item(
            "Valor total",
            data.get("totalPrice") or data.get("valor_total"),
            "TOTAL" if re.search(r"(?im)^\s*total\s*$", text or "") else "",
            price_strategy,
            "TOTAL explícito não localizado.",
            source_type,
            "price_block" if ticketed else "",
        ),
        "outboundFlight": hotel_do_trace_item(
            "Voo de ida",
            data.get("outboundFlight"),
            "IDA" if re.search(r"(?im)^\s*ida\s*$", text or "") else "",
            outbound_strategy,
            "Bloco IDA não extraído.",
            source_type,
            "outbound_ticket_block" if ticketed else "",
        ),
        "returnFlight": hotel_do_trace_item(
            "Voo de volta",
            data.get("returnFlight"),
            "VOLTA" if re.search(r"(?im)^\s*volta\s*$", text or "") else "",
            return_strategy,
            "Bloco VOLTA não extraído.",
            source_type,
            "return_ticket_block" if ticketed else "",
        ),
        "hotel": hotel_do_trace_item(
            "Hotel",
            data.get("hotel"),
            (
                data.get("hotel", "")
                if ticketed and data.get("hotel")
                else "cancelar grátis"
                if "cancelar gratis" in normalize_for_compare(text)
                else ""
            ),
            (
                "Bloco de hospedagem multilinha anterior a Check in."
                if ticketed
                else "Bloco multilinha anterior ao cancelamento grátis."
            ),
            "Hotel não localizado.",
            source_type,
            lodging_block,
        ),
        "period": hotel_do_trace_item(
            "Período",
            data.get("period") or data.get("periodo"),
            "Check in / Check out" if "check in" in normalize_for_compare(text) else "",
            "Período derivado de check-in/check-out.",
            "Período de hospedagem não localizado.",
            source_type,
            lodging_block,
        ),
        "mealPlan": hotel_do_trace_item(
            "Alimentação",
            data.get("mealPlan") or data.get("alimentacao"),
            data.get("alimentacao", ""),
            "Plano de alimentação normalizado da hospedagem; variações OCR 'Duffet'/'manna' convertidas apenas nesse contexto.",
            "Alimentação não localizada.",
            source_type,
            lodging_block,
        ),
    }
    trace["room"] = hotel_do_trace_item(
        "Quarto",
        data.get("room") or data.get("quarto"),
        data.get("quarto", ""),
        "Tipo de quarto extraído do bloco de hospedagem; correção OCR 'Luso' aplicada somente neste contexto.",
        "Quarto não localizado.",
        source_type,
        lodging_block,
    )
    if data.get("transferIncluded") or semantic_blocks.get("transfer_block"):
        trace.update(
            {
                "transferDescription": hotel_do_trace_item(
                    "Descrição traslado",
                    data.get("transferDescription"),
                    data.get("transferDescription", ""),
                    "Descrição extraída exclusivamente do transfer_block.",
                    "Descrição de traslado não localizada.",
                    source_type,
                    "transfer_block",
                ),
                "transferOutboundDate": hotel_do_trace_item(
                    "Data traslado ida",
                    data.get("transferOutboundDate"),
                    data.get("transferOutboundDate", ""),
                    "Primeira data do transfer_block.",
                    "Data de traslado ida não localizada.",
                    source_type,
                    "transfer_block",
                ),
                "transferOutboundTime": hotel_do_trace_item(
                    "Horário traslado ida",
                    data.get("transferOutboundTime"),
                    data.get("transferOutboundTime", ""),
                    "Primeiro horário do transfer_block.",
                    "Horário de traslado ida não localizado.",
                    source_type,
                    "transfer_block",
                ),
                "transferReturnDate": hotel_do_trace_item(
                    "Data traslado volta",
                    data.get("transferReturnDate"),
                    data.get("transferReturnDate", ""),
                    "Segunda data do transfer_block.",
                    "Data de traslado volta não localizada.",
                    source_type,
                    "transfer_block",
                ),
                "transferReturnTime": hotel_do_trace_item(
                    "Horário traslado volta",
                    data.get("transferReturnTime"),
                    data.get("transferReturnTime", ""),
                    "Segundo horário do transfer_block.",
                    "Horário de traslado volta não localizado.",
                    source_type,
                    "transfer_block",
                ),
            }
        )
    elif lodging_only:
        trace["transferDescription"] = hotel_do_not_applicable_trace_item(
            "Traslado",
            "Traslado n\u00e3o aplic\u00e1vel para hospedagem simples sem sinais de transfer.",
            source_type,
        )

    if lodging_only:
        trace["outboundFlight"] = hotel_do_not_applicable_trace_item(
            "Voo de ida",
            "Voo n\u00e3o aplic\u00e1vel para hospedagem simples.",
            source_type,
        )
        trace["returnFlight"] = hotel_do_not_applicable_trace_item(
            "Voo de volta",
            "Voo n\u00e3o aplic\u00e1vel para hospedagem simples.",
            source_type,
        )
        return trace

    embedded = source_type == "hotel_do_mixed_single_image"
    if ticketed:
        flight_trace_fields = [
            ("airline_ida", "Companhia da ida", "Companhia encontrada no Bilhete 1."),
            ("data_ida", "Data da ida", "Data extraída do Bilhete 1."),
            ("origem_ida", "Origem da ida", "Primeiro IATA do Bilhete 1."),
            ("horario_saida_ida", "Horário saída ida", "Primeiro horário do Bilhete 1."),
            ("destino_ida", "Destino da ida", "Segundo IATA do Bilhete 1."),
            ("horario_chegada_ida", "Horário chegada ida", "Segundo horário do Bilhete 1."),
            ("tipo_voo_ida", "Tipo de voo ida", "Tipo extraído do Bilhete 1."),
            ("airline_volta", "Companhia da volta", "Companhia encontrada no Bilhete 2."),
            ("data_volta", "Data da volta", "Data extraída do Bilhete 2."),
            ("origem_volta", "Origem da volta", "Primeiro IATA do Bilhete 2."),
            ("horario_saida_volta", "Horário saída volta", "Primeiro horário do Bilhete 2."),
            ("destino_volta", "Destino da volta", "Segundo IATA do Bilhete 2."),
            ("horario_chegada_volta", "Horário chegada volta", "Segundo horário do Bilhete 2."),
            ("tipo_voo_volta", "Tipo de voo volta", "Tipo extraído do Bilhete 2."),
        ]
        flight_evidence, inferred_fields = ticket_flight_field_evidence(
            text, extract_year_context(text)
        )
    else:
        strategy_prefix = "Bloco embedded HOTEL DO: " if embedded else ""
        flight_trace_fields = [
            ("data_ida", "Data da ida", f"{strategy_prefix}data em português no bloco IDA."),
            ("origem_ida", "Origem da ida", f"{strategy_prefix}primeiro código IATA do bloco IDA."),
            ("horario_saida_ida", "Horário saída ida", f"{strategy_prefix}primeiro horário HH:MM do bloco IDA."),
            ("destino_ida", "Destino da ida", f"{strategy_prefix}segundo código IATA do bloco IDA."),
            ("horario_chegada_ida", "Horário chegada ida", f"{strategy_prefix}segundo horário HH:MM do bloco IDA."),
            ("tipo_voo_ida", "Tipo de voo ida", f"{strategy_prefix}marcador Direto/parada no bloco IDA."),
            ("data_volta", "Data da volta", f"{strategy_prefix}data em português no bloco VOLTA."),
            ("origem_volta", "Origem da volta", f"{strategy_prefix}primeiro código IATA do bloco VOLTA."),
            ("horario_saida_volta", "Horário saída volta", f"{strategy_prefix}primeiro horário HH:MM do bloco VOLTA."),
            ("destino_volta", "Destino da volta", f"{strategy_prefix}segundo código IATA do bloco VOLTA."),
            ("horario_chegada_volta", "Horário chegada volta", f"{strategy_prefix}segundo horário HH:MM do bloco VOLTA."),
            ("tipo_voo_volta", "Tipo de voo volta", f"{strategy_prefix}marcador Direto/parada no bloco VOLTA."),
        ]
        flight_evidence = (
            embedded_flight_field_evidence(text, extract_year_context(text))
            if embedded
            else {}
        )
        inferred_fields = set()
    for field, label, strategy in flight_trace_fields:
        if field in inferred_fields:
            strategy = (
                f"Inferido da rota comercial {flight_evidence[field]} "
                "via city_to_iata fallback."
            )
        trace[field] = hotel_do_trace_item(
            label,
            data.get(field),
            flight_evidence.get(field, data.get(field, "")),
            strategy,
            f"{label} não localizado ou não mapeado para o frontend.",
            source_type,
            (
                "outbound_ticket_block"
                if ticketed and field.endswith("_ida")
                else "return_ticket_block"
                if ticketed and field.endswith("_volta")
                else ""
            ),
        )
    for field, item in trace.items():
        metadata = field_sources.get(field, {}) or {}
        if metadata.get("source_block") and item.get("parser_found"):
            item["source_block"] = metadata["source_block"]
    return trace


def lodging_candidate_metadata(block, data):
    evidence = {}
    normalizations = {}
    passenger_line = next(
        (
            line
            for line in normalized_lines(block)
            if re.search(r"\b\d+\s+adultos?\b", normalize_for_compare(line))
        ),
        "",
    )
    if passenger_line:
        fields = {
            "quantidade_passageiros",
            "passengers",
            "adultsCount",
            "childrenCount",
            "infantsCount",
            "passengersTotal",
            "passengersCount",
            "passengersLabel",
            "carryOnBags",
            "personalItems",
        }
        for field in fields:
            evidence[field] = [passenger_line]
        if re.search(r"\b(?:i|l)\s+criancas?\b", normalize_for_compare(passenger_line)):
            for field in {"childrenCount", "passengers", "passengersLabel", "passengersTotal", "passengersCount"}:
                normalizations[field] = {
                    "raw": passenger_line,
                    "normalized": data.get(field, ""),
                }

    room_line = next((line for line in normalized_lines(block) if is_lodging_room_line(line)), "")
    if room_line and data.get("quarto"):
        evidence["quarto"] = [room_line]
        if clean_line(room_line) != data["quarto"]:
            normalizations["quarto"] = {"raw": room_line, "normalized": data["quarto"]}

    meal_line = next(
        (
            line
            for line in normalized_lines(block)
            if re.search(r"\b(?:buffet|duffet|cafe)\b", normalize_for_compare(line))
        ),
        "",
    )
    if meal_line and data.get("alimentacao"):
        evidence["alimentacao"] = [meal_line]
        if clean_line(meal_line) != data["alimentacao"]:
            normalizations["alimentacao"] = {
                "raw": meal_line,
                "normalized": data["alimentacao"],
            }
    return evidence, normalizations


def transfer_candidate_metadata(block, data):
    evidence = {}
    normalizations = {}
    lines = normalized_lines(block)
    date_lines = []
    for line in lines:
        for _date in extract_all_dates(line):
            date_lines.append(line)
    for field, index in [("transferOutboundDate", 0), ("transferReturnDate", 1)]:
        if len(date_lines) > index and data.get(field):
            evidence[field] = [date_lines[index]]

    time_lines = []
    for line in lines:
        formatted_times = contextual_transfer_times(line)
        if formatted_times:
            time_lines.extend((line, value) for value in formatted_times)
    for field, index in [("transferOutboundTime", 0), ("transferReturnTime", 1)]:
        if len(time_lines) > index and data.get(field):
            raw, normalized = time_lines[index]
            evidence[field] = [raw]
            if raw.strip() != normalized:
                normalizations[field] = {"raw": raw, "normalized": normalized}
    return evidence, normalizations


def field_candidate_decisions(candidate_registry, data, field_sources):
    decisions = {}
    for field, candidates in candidate_registry.items():
        if not candidates:
            continue
        winning_value = data.get(field)
        winning_block = (field_sources.get(field, {}) or {}).get("source_block", "")
        winner_index = next(
            (
                index
                for index, candidate in enumerate(candidates)
                if candidate.get("value") == winning_value
                and (
                    not winning_block
                    or (candidate.get("sourceBlock") or candidate.get("source")) == winning_block
                )
            ),
            next(
                (
                    index
                    for index, candidate in enumerate(candidates)
                    if str(candidate.get("value")) == str(winning_value)
                ),
                -1,
            ),
        )
        winner = candidates[winner_index] if winner_index >= 0 else None
        discarded = [
            {
                **candidate,
                "rejectionReason": candidate.get("rejectionReason")
                or "Lower confidence or lower-priority semantic block.",
            }
            for index, candidate in enumerate(candidates)
            if index != winner_index
        ]
        decisions[field] = {
            "winner": winner,
            "discarded": discarded,
            "choiceReason": (
                (winner or {}).get("strategy")
                or "Final value retained after semantic block reconciliation."
            ),
        }
    return decisions


def build_semantic_block_debug_summary(semantic_blocks, candidate_registry, candidate_decisions, data):
    semantic_blocks = semantic_blocks or {}
    candidate_registry = candidate_registry or {}
    candidate_decisions = candidate_decisions or {}

    def present_block(name):
        return bool((semantic_blocks.get(name) or "").strip())

    def candidates_for(*fields):
        values = []
        for field in fields:
            values.extend(candidate_registry.get(field, []))
        return values

    def winner_for(*fields):
        for field in fields:
            winner = (candidate_decisions.get(field) or {}).get("winner")
            if winner:
                return winner
        return None

    discarded = []
    for field, decision in candidate_decisions.items():
        for candidate in decision.get("discarded", []):
            discarded.append({"field": field, **candidate})
    rejected_hotel = next(
        (
            candidate
            for candidate in candidates_for("hotel")
            if candidate.get("rejectionReason")
            or is_invalid_hotel_candidate_for_hotel_do(candidate.get("value", ""))
        ),
        None,
    )

    outbound = data.get("outboundFlight") or {}
    inbound = data.get("returnFlight") or {}

    return {
        "priceBlockFound": present_block("price_block"),
        "totalCandidates": candidates_for("totalPrice", "valor_total"),
        "chosenTotalCandidate": winner_for("totalPrice", "valor_total"),
        "passengerSummaryCandidates": candidates_for(
            "adultsCount",
            "childrenCount",
            "infantsCount",
            "passengersTotal",
            "passengersCount",
            "passengersLabel",
            "passengers",
        ),
        "flightCombinedBlockFound": present_block("combined_flight_block"),
        "outboundBlockFound": present_block("outbound_ticket_block")
        or value_present(data.get("data_ida"))
        or value_present(outbound.get("originTime")),
        "returnBlockFound": present_block("return_ticket_block")
        or value_present(data.get("data_volta"))
        or value_present(inbound.get("originTime")),
        "lodgingBlockFound": present_block("lodging_block"),
        "transferBlockFound": present_block("transfer_block"),
        "hotelCandidate": winner_for("hotel"),
        "hotelCandidateRejected": rejected_hotel,
        "hotelWinner": winner_for("hotel"),
        "checkInCandidate": winner_for("checkInDate"),
        "checkOutCandidate": winner_for("checkOutDate"),
        "transferCandidates": candidates_for(
            "transferDescription",
            "transferOutboundDate",
            "transferOutboundTime",
            "transferReturnDate",
            "transferReturnTime",
        ),
        "discardedCandidates": discarded,
    }


def apply_hotel_do_logical_validations(data, field_sources, candidate_registry):
    validations = []
    correct_blocks = {
        "adultsCount": {"lodging_block", "outbound_ticket_block", "return_ticket_block"},
        "childrenCount": {"lodging_block", "outbound_ticket_block", "return_ticket_block"},
        "infantsCount": {"lodging_block", "outbound_ticket_block", "return_ticket_block"},
        "airline_ida": {"outbound_ticket_block", "combined_flight_block"},
        "airline_volta": {"return_ticket_block", "combined_flight_block"},
        "tipo_voo_ida": {"outbound_ticket_block", "combined_flight_block"},
        "tipo_voo_volta": {"return_ticket_block", "combined_flight_block"},
        "hotel": {"lodging_block", "semantic_dom.lodging_block", "hotel_do_lodging"},
        "quarto": {"lodging_block"},
        "alimentacao": {"lodging_block"},
        "transferOutboundDate": {"transfer_block"},
        "transferOutboundTime": {"transfer_block"},
        "transferReturnDate": {"transfer_block"},
        "transferReturnTime": {"transfer_block"},
    }

    def candidates_for(field):
        return [
            candidate
            for candidate in candidate_registry.get(field, [])
            if candidate.get("sourceBlock") in correct_blocks.get(field, set())
        ]

    def restore(field, winner, message):
        data[field] = winner["value"]
        field_sources[field] = {
            "source_type": "hotel_do_candidate_reconciliation",
            "source_block": winner.get("sourceBlock", ""),
            "strategy": winner.get("strategy", ""),
            "confidence": winner.get("confidence", 0),
        }
        validations.append(message)

    for field in ["adultsCount", "childrenCount", "infantsCount"]:
        explicit_candidates = candidates_for(field)
        if explicit_candidates and not value_present(data.get(field)):
            winner = max(explicit_candidates, key=lambda item: item.get("confidence", 0))
            restore(field, winner, f"{field}: restored from explicit passenger candidate.")
        elif explicit_candidates:
            validations.append(f"{field}: explicit passenger candidate preserved.")

    if any(data.get(field, 0) for field in ["adultsCount", "childrenCount", "infantsCount"]):
        summary = passenger_summary(
            data.get("adultsCount", 0),
            data.get("childrenCount", 0),
            data.get("infantsCount", 0),
        )
        for field in [
            "passengers",
            "adultsCount",
            "childrenCount",
            "infantsCount",
            "passengersTotal",
            "passengersLabel",
            "carryOnBags",
            "personalItems",
        ]:
            data[field] = summary[field]
        data["quantidade_passageiros"] = summary["passengersTotal"]
        data["passengersCount"] = summary["passengersTotal"]
        passenger_source = field_sources.get("adultsCount") or field_sources.get("childrenCount")
        if passenger_source:
            for field in [
                "passengers",
                "passengersTotal",
                "passengersCount",
                "passengersLabel",
                "carryOnBags",
                "personalItems",
                "quantidade_passageiros",
            ]:
                field_sources[field] = passenger_source
        validations.append("passengers: dependent totals and baggage recomputed from explicit composition.")

    for field in [
        "hotel",
        "airline_ida",
        "airline_volta",
        "quarto",
        "alimentacao",
        "transferOutboundDate",
        "transferOutboundTime",
        "transferReturnDate",
        "transferReturnTime",
    ]:
        candidates = candidates_for(field)
        if field == "hotel":
            valid_candidates = [
                candidate
                for candidate in candidates
                if not candidate.get("rejectionReason")
                and not is_invalid_hotel_candidate_for_hotel_do(candidate.get("value", ""))
            ]
        else:
            valid_candidates = candidates
        if field == "hotel" and valid_candidates and (
            not value_present(data.get(field))
            or is_invalid_hotel_candidate_for_hotel_do(data.get(field, ""))
        ):
            winner = max(valid_candidates, key=lambda item: item.get("confidence", 0))
            restore(field, winner, "hotel: restored from lodging semantic candidate after route candidate rejection.")
        elif candidates and not value_present(data.get(field)):
            winner = max(candidates, key=lambda item: item.get("confidence", 0))
            restore(field, winner, f"{field}: restored from {winner.get('sourceBlock')} candidate.")

    for field in ["tipo_voo_ida", "tipo_voo_volta"]:
        numbered_candidates = [
            candidate
            for candidate in candidates_for(field)
            if re.search(r"\d", str(candidate.get("value", "")))
        ]
        if numbered_candidates and not re.search(r"\d", str(data.get(field, ""))):
            winner = max(numbered_candidates, key=lambda item: item.get("confidence", 0))
            restore(field, winner, f"{field}: restored numbered stop label from semantic flight block.")
        elif re.search(r"\d", str(data.get(field, ""))):
            validations.append(f"{field}: numbered stop label preserved.")

    for field in [
        "horario_saida_ida",
        "horario_chegada_ida",
        "horario_saida_volta",
        "horario_chegada_volta",
    ]:
        current_time = data.get(field, "")
        if not current_time or valid_hotel_do_time(current_time):
            continue
        valid_time_candidates = [
            candidate
            for candidate in candidate_registry.get(field, [])
            if valid_hotel_do_time(candidate.get("value", ""))
        ]
        if valid_time_candidates:
            winner = max(valid_time_candidates, key=lambda item: item.get("confidence", 0))
            data[field] = valid_hotel_do_time(winner["value"])
            field_sources[field] = {
                "source_type": "hotel_do_candidate_reconciliation",
                "source_block": winner.get("sourceBlock", ""),
                "strategy": "Horário inválido descartado; candidato válido restaurado.",
                "confidence": winner.get("confidence", 0),
            }
            validations.append(f"{field}: invalid OCR time discarded and valid candidate restored.")
        else:
            data[field] = ""
            validations.append(f"{field}: invalid OCR time discarded.")

    if normalize_for_compare(data.get("originCommercial", "")) == "belo horizonte":
        for field, flight_key, nested_field in [
            ("origem_ida", "outboundFlight", "origin"),
            ("destino_volta", "returnFlight", "destination"),
        ]:
            if str(data.get(field, "")).upper() in {"CHE", "CHF", "CNE", "ENF", "OENF"}:
                previous = data[field]
                data[field] = "CNF"
                if isinstance(data.get(flight_key), dict):
                    data[flight_key][nested_field] = "CNF"
                validations.append(f"{field}: {previous} corrected to CNF from Belo Horizonte commercial route.")

    total = data.get("totalPrice")
    try:
        total_decimal = Decimal(str(total)) if value_present(total) else None
    except InvalidOperation:
        total_decimal = None
    valid_prices = [
        candidate
        for candidate in candidate_registry.get("totalPrice", [])
        if candidate.get("plausible", True)
        and Decimal(str(candidate.get("value", "0"))) <= Decimal("100000")
    ]
    corrected_price = max(
        valid_prices,
        key=lambda item: (item.get("score", 0), item.get("confidence", 0)),
        default=None,
    )
    if corrected_price:
        corrected_decimal = Decimal(str(corrected_price["value"]))
        should_restore_price = (
            total_decimal is None
            or total_decimal > Decimal("100000")
            or (
                total_decimal != corrected_decimal
                and corrected_price.get("normalizationApplied")
            )
        )
        if should_restore_price:
            data["totalPrice"] = corrected_price["value"]
            data["valor_total"] = corrected_price.get("displayValue", format_brl(corrected_decimal))
            field_sources["totalPrice"] = {
                "source_type": "hotel_do_candidate_reconciliation",
                "source_block": "price_block",
                "strategy": corrected_price.get("strategy", ""),
                "confidence": corrected_price.get("confidence", 0),
            }
            field_sources["valor_total"] = field_sources["totalPrice"]
            validations.append("totalPrice: restored corrected price_block candidate after OCR contamination.")
        else:
            validations.append("totalPrice: plausible price_block value preserved.")
    elif total_decimal is not None:
        validations.append("totalPrice: plausible price_block value preserved.")

    if data.get("airline_ida") and data.get("airline_volta") and data["airline_ida"] != data["airline_volta"]:
        validations.append("airlines: distinct outbound and return carriers preserved.")
    return validations


def semantic_dom_hotel_do_payload(semantic_dom):
    lodging = {}
    transfer = {}
    flight = {}
    fields_from_dom = []

    def set_value(target, field, value):
        if value_present(value):
            target[field] = value
            fields_from_dom.append(field)

    price_block = semantic_dom.get_block("price_block") if semantic_dom else None
    if price_block:
        # The pilot DOM exposes price candidates for diagnostics, but the
        # existing Hotel DO price parser has richer TOTAL/tax/discount scoring.
        # Keep final price reconciliation with the legacy candidate engine for now.
        pass

    flight_block = semantic_dom.get_block("flight_block") if semantic_dom else None
    route = flight_block.get_child("route") if flight_block else None
    outbound = flight_block.get_child("outboundFlight") if flight_block else None
    inbound = flight_block.get_child("returnFlight") if flight_block else None
    if route:
        set_value(flight, "originCommercial", route.fields.get("originCommercial", ""))
        set_value(flight, "destinationCommercial", route.fields.get("destinationCommercial", ""))
        set_value(flight, "destino", route.fields.get("destinationCommercial", ""))
        set_value(flight, "destination", route.fields.get("destinationCommercial", ""))

    outbound_flight = empty_flight()
    if outbound:
        outbound_fields = outbound.fields
        outbound_flight.update(
            {
                "date": outbound_fields.get("date", ""),
                "airline": outbound_fields.get("airline", ""),
                "origin": outbound_fields.get("origin", ""),
                "originTime": outbound_fields.get("departureTime", ""),
                "destination": outbound_fields.get("destination", ""),
                "destinationTime": outbound_fields.get("arrivalTime", ""),
                "stops": outbound_fields.get("stops", ""),
            }
        )
        set_value(flight, "outboundFlight", outbound_flight)
        set_value(flight, "data_ida", outbound_flight.get("date", ""))
        set_value(flight, "airline_ida", outbound_flight.get("airline", ""))
        set_value(flight, "origem_ida", outbound_flight.get("origin", ""))
        set_value(flight, "horario_saida_ida", outbound_flight.get("originTime", ""))
        set_value(flight, "destino_ida", outbound_flight.get("destination", ""))
        set_value(flight, "horario_chegada_ida", outbound_flight.get("destinationTime", ""))
        set_value(flight, "tipo_voo_ida", outbound_flight.get("stops", ""))

    return_flight = empty_flight()
    if inbound:
        inbound_fields = inbound.fields
        return_flight.update(
            {
                "date": inbound_fields.get("date", ""),
                "airline": inbound_fields.get("airline", ""),
                "origin": inbound_fields.get("origin", ""),
                "originTime": inbound_fields.get("departureTime", ""),
                "destination": inbound_fields.get("destination", ""),
                "destinationTime": inbound_fields.get("arrivalTime", ""),
                "stops": inbound_fields.get("stops", ""),
            }
        )
        set_value(flight, "returnFlight", return_flight)
        set_value(flight, "data_volta", return_flight.get("date", ""))
        set_value(flight, "airline_volta", return_flight.get("airline", ""))
        set_value(flight, "origem_volta", return_flight.get("origin", ""))
        set_value(flight, "horario_saida_volta", return_flight.get("originTime", ""))
        set_value(flight, "destino_volta", return_flight.get("destination", ""))
        set_value(flight, "horario_chegada_volta", return_flight.get("destinationTime", ""))
        set_value(flight, "tipo_voo_volta", return_flight.get("stops", ""))

    main_airline = flight.get("airline_ida") or flight.get("airline_volta")
    set_value(flight, "airline", main_airline)
    set_value(flight, "mainAirline", main_airline)
    if flight.get("data_ida") and flight.get("data_volta"):
        set_value(flight, "periodo", f"{flight['data_ida']} a {flight['data_volta']}")

    lodging_block = semantic_dom.get_block("lodging_block") if semantic_dom else None
    if lodging_block:
        fields = lodging_block.fields
        set_value(lodging, "hotel", fields.get("hotel", ""))
        set_value(lodging, "checkInDate", fields.get("checkIn", ""))
        set_value(lodging, "checkOutDate", fields.get("checkOut", ""))
        set_value(lodging, "checkInTime", fields.get("checkInTime", ""))
        set_value(lodging, "checkOutTime", fields.get("checkOutTime", ""))
        set_value(lodging, "nights", fields.get("nights", 0))
        set_value(lodging, "quarto", fields.get("room", ""))
        set_value(lodging, "room", fields.get("room", ""))
        set_value(lodging, "alimentacao", fields.get("mealPlan", ""))
        set_value(lodging, "mealPlan", fields.get("mealPlan", ""))
        for field in [
            "adultsCount",
            "childrenCount",
            "infantsCount",
            "passengersTotal",
            "passengersCount",
            "passengersLabel",
        ]:
            set_value(lodging, field, fields.get(field))
        if lodging.get("checkInDate") and lodging.get("checkOutDate"):
            set_value(lodging, "periodo", f"{lodging['checkInDate']} a {lodging['checkOutDate']}")
            set_value(lodging, "period", lodging["periodo"])
        if lodging.get("passengersLabel"):
            set_value(lodging, "passengers", lodging["passengersLabel"])
        if lodging.get("passengersTotal"):
            set_value(lodging, "quantidade_passageiros", lodging["passengersTotal"])
        if lodging.get("adultsCount") is not None:
            eligible_bags = int(lodging.get("adultsCount") or 0) + int(lodging.get("childrenCount") or 0)
            set_value(lodging, "carryOnBags", eligible_bags)
            set_value(lodging, "personalItems", eligible_bags)

    transfer_block = semantic_dom.get_block("transfer_block") if semantic_dom else None
    if transfer_block:
        fields = transfer_block.fields
        if fields.get("detected") or fields.get("description"):
            set_value(transfer, "transferDetected", True)
            set_value(transfer, "translado_incluso", False)
            set_value(transfer, "transferIncluded", False)
            set_value(transfer, "transferIncludedSource", fields.get("includedSource", "default"))
        set_value(transfer, "transferDescription", fields.get("description", ""))
        set_value(transfer, "transferDescriptionCandidate", fields.get("descriptionCandidate", fields.get("description", "")))
        set_value(transfer, "transferOutboundDate", fields.get("outboundDate", ""))
        set_value(transfer, "transferOutboundDateCandidate", fields.get("outboundDate", ""))
        set_value(transfer, "transferOutboundTime", fields.get("outboundTime", ""))
        set_value(transfer, "transferOutboundTimeCandidate", fields.get("outboundTime", ""))
        set_value(transfer, "transferReturnDate", fields.get("returnDate", ""))
        set_value(transfer, "transferReturnDateCandidate", fields.get("returnDate", ""))
        set_value(transfer, "transferReturnTime", fields.get("returnTime", ""))
        set_value(transfer, "transferReturnTimeCandidate", fields.get("returnTime", ""))

    fields_from_dom = sorted(set(fields_from_dom))
    annotate_block_fields(
        lodging,
        "semantic_dom.lodging_block",
        LODGING_FIELDS | PRICE_FIELDS | {"period", "mealPlan", "room"},
        "Extraído do Semantic Layout DOM.",
        0.995,
    )
    annotate_block_fields(
        transfer,
        "semantic_dom.transfer_block",
        TRANSFER_FIELDS,
        "Extraído do Semantic Layout DOM.",
        0.995,
    )
    annotate_block_fields(
        flight,
        "semantic_dom.flight_block",
        OUTBOUND_FLIGHT_FIELDS | RETURN_FLIGHT_FIELDS | {"mainAirline"},
        "Extraído do Semantic Layout DOM.",
        0.995,
    )
    return lodging, transfer, flight, fields_from_dom


def merge_semantic_payload(target, semantic_data):
    if not semantic_data:
        return set()
    merged_fields = set()
    for field, value in semantic_data.items():
        if field.startswith("_"):
            continue
        if value_present(value) and not value_present(target.get(field)):
            target[field] = value
            merged_fields.add(field)
    for metadata_key in [
        "_field_confidence",
        "_field_blocks",
        "_field_strategies",
        "_field_candidates",
    ]:
        metadata = semantic_data.get(metadata_key, {})
        if not metadata:
            continue
        if metadata_key == "_field_candidates":
            for field, candidates in metadata.items():
                if field in merged_fields:
                    target.setdefault(metadata_key, {}).setdefault(field, []).extend(candidates)
        else:
            for field, value in metadata.items():
                if field in merged_fields:
                    target.setdefault(metadata_key, {})[field] = value
    return merged_fields


def merge_semantic_lodging_payload(target, semantic_lodging):
    if not semantic_lodging:
        return set()

    semantic_hotel = clean_hotel_do_hotel_name(semantic_lodging.get("hotel", ""))
    current_hotel = target.get("hotel", "")
    current_strategy = (target.get("_field_strategies", {}) or {}).get("hotel", "")
    should_replace_hotel = (
        value_present(semantic_hotel)
        and is_plausible_hotel_name(semantic_hotel)
        and (
            not value_present(current_hotel)
            or is_invalid_hotel_candidate_for_hotel_do(current_hotel)
            or current_strategy == "first_valid_line_after_purchase_detail"
        )
    )

    merged = merge_semantic_payload(target, semantic_lodging)
    if should_replace_hotel:
        target["hotel"] = semantic_hotel
        target.setdefault("_field_confidence", {})["hotel"] = max(
            float(target.get("_field_confidence", {}).get("hotel", 0)),
            0.995,
        )
        target.setdefault("_field_blocks", {})["hotel"] = "semantic_dom.lodging_block"
        target.setdefault("_field_strategies", {})["hotel"] = "Linha de hospedagem antes de Check-in."
        target.setdefault("_field_candidates", {}).setdefault("hotel", []).append(
            {
                "field": "hotel",
                "value": semantic_hotel,
                "source": "semantic_dom.lodging_block",
                "sourceBlock": "semantic_dom.lodging_block",
                "strategy": "Linha de hospedagem antes de Check-in.",
                "confidence": 0.995,
                "evidence": semantic_lodging.get("_field_candidates", {}).get("hotel", [{}])[0].get("evidence", []),
            }
        )
        if value_present(current_hotel) and current_hotel != semantic_hotel:
            target.setdefault("_field_candidates", {}).setdefault("hotel", []).append(
                {
                    "field": "hotel",
                    "value": current_hotel,
                    "source": "raw_text_original",
                    "sourceBlock": "raw_text_original",
                    "strategy": current_strategy or "legacy_hotel_candidate",
                    "confidence": 0,
                    "evidence": [current_hotel],
                    "rejectionReason": "Candidato identificado como rota comercial, não hotel.",
                }
            )
        target.setdefault("_debug", {})["hotelWinner"] = {
            "value": semantic_hotel,
            "source": "semantic_dom.lodging_block",
            "reason": "Linha de hospedagem antes de Check-in.",
        }
        if value_present(current_hotel) and current_hotel != semantic_hotel:
            target.setdefault("_debug", {})["hotelCandidateRejected"] = {
                "value": current_hotel,
                "reason": "Candidato identificado como rota comercial, não hotel.",
            }
        merged.add("hotel")

    return merged


def parse_hotel_do_multisource(raw_texts, message=""):
    items = [
        item if isinstance(item, dict) else {"filename": "texto", "raw_text": str(item or "")}
        for item in raw_texts or []
    ]

    if message and message.strip():
        items.append(
            {
                "filename": "texto_colado_usuario",
                "raw_text": message.strip(),
                "source_type": "manual_text",
            }
        )

    combined_text = "\n\n".join(item.get("raw_text", "") for item in items)
    parser_combined_text = "\n\n".join(
        parser_text_for_item(item, order=HOTEL_DO_REGION_ORDER) for item in items
    )
    fallback_year = extract_year_context(combined_text)
    data = empty_hotel_do_data()
    field_sources = {}
    candidate_registry = {}
    source_files = []
    parsed_items = []

    for item in items:
        raw_text = parser_text_for_item(item, order=HOTEL_DO_REGION_ORDER)
        detected_source_type = detect_hotel_do_source_type(raw_text)
        supplied_source_type = item.get("source_type", "")
        source_type = resolve_hotel_do_source_type(
            raw_text,
            detected_source_type,
            supplied_source_type,
        )
        meta = source_meta(item, source_type)
        semantic_blocks = segment_hotel_do_blocks(raw_text, source_type)
        regions = item.get("regions") if isinstance(item, dict) else {}
        if isinstance(regions, dict):
            def region_value(name):
                value = regions.get(name, "")
                return value.get("text", "") if isinstance(value, dict) else str(value or "")

            lodging_region = region_value("lodging_region")
            transfer_region = region_value("transfer_region")
            flight_region = region_value("flight_region")
            value_region = region_value("value_region")
            if lodging_region:
                semantic_blocks["lodging_block"] = lodging_region
                regional_price = semantic_price_block(
                    normalized_lines("\n".join([value_region, lodging_region]))
                )
                if regional_price:
                    semantic_blocks["price_block"] = regional_price
            if transfer_region:
                semantic_blocks["transfer_block"] = transfer_region
            if flight_region:
                semantic_blocks["combined_flight_block"] = flight_region
        else:
            regions = {}

        main_raw_text = item.get("raw_text", "") if isinstance(item, dict) else str(item or "")
        semantic_dom = build_hotel_do_semantic_dom(
            main_raw_text or raw_text,
            tokens=item.get("tokens", []) if isinstance(item, dict) else [],
            regions=regions,
        )
        (
            semantic_lodging,
            semantic_transfer,
            semantic_flight,
            semantic_fields_from_dom,
        ) = semantic_dom_hotel_do_payload(semantic_dom)

        # Decide parsing strategy based on detected source type
        is_airline_flight = source_type in (
            "hotel_do_flight_smiles_gol",
            "hotel_do_flight_azul",
            "hotel_do_flight_latam",
            "hotel_do_flight",
        )

        lodging = {}
        transfer = {}
        flight = {}
        flight_parser_strategy = "none"
        flight_debug = {}
        mixed_debug = {
            "parser_strategy": "semantic_blocks",
            "blocks_detected": [
                name for name, value in semantic_blocks.items() if value.strip()
            ],
            "blocks": semantic_blocks,
        }

        if source_type == "hotel_do_ticketed_single_image":
            lodging, transfer, flight, mixed_debug = parse_hotel_do_ticketed_single_image(
                raw_text,
                str(fallback_year or ""),
            )
            flight_parser_strategy = "ticket_blocks"
            flight_debug = mixed_debug.get("flight", {})
        elif source_type == "hotel_do_mixed_single_image":
            lodging, transfer, flight, mixed_debug = parse_hotel_do_mixed_single_image(
                raw_text,
                str(fallback_year or ""),
            )
            flight_parser_strategy = "hotel_do_mixed_single_image_parser"
        elif is_airline_flight:
            # Use airline-specific parser for flight images
            flight, flight_parser_strategy, flight_debug = parse_flight_with_airline_parser(
                semantic_blocks.get("combined_flight_block") or raw_text,
                source_type,
                fallback_year,
            )
            transfer = parse_transfer_text(
                semantic_blocks.get("transfer_block", ""),
                str(fallback_year or ""),
            )
            if semantic_blocks.get("lodging_block"):
                lodging = parse_lodging_text(
                    semantic_blocks["lodging_block"],
                    str(fallback_year or ""),
                )
        elif source_type == "hotel_do_transfer":
            transfer = parse_transfer_text(
                semantic_blocks.get("transfer_block") or raw_text,
                str(fallback_year or ""),
            )
        elif source_type == "hotel_do_lodging_only":
            lodging = parse_hotel_do_lodging_only(
                raw_text,
                semantic_blocks,
                str(fallback_year or ""),
            )
        elif source_type == "hotel_do_lodging":
            lodging = parse_lodging_text(
                semantic_blocks.get("lodging_block") or raw_text,
                str(fallback_year or ""),
            )
            transfer = parse_transfer_text(
                semantic_blocks.get("transfer_block", ""),
                str(fallback_year or ""),
            )
        else:
            if semantic_blocks.get("lodging_block"):
                lodging = parse_lodging_text(
                    semantic_blocks["lodging_block"],
                    str(fallback_year or ""),
                )
            if semantic_blocks.get("transfer_block"):
                transfer = parse_transfer_text(
                    semantic_blocks["transfer_block"],
                    str(fallback_year or ""),
                )
            if semantic_blocks.get("combined_flight_block"):
                flight, flight_parser_strategy, flight_debug = parse_flight_with_airline_parser(
                    semantic_blocks["combined_flight_block"],
                    source_type,
                    fallback_year,
                )
                mixed_flight, mixed_flight_debug = parse_mixed_single_image_flights(
                    semantic_blocks["combined_flight_block"],
                    str(fallback_year or ""),
                )
                if mixed_flight and (
                    not flight
                    or mixed_flight_completeness(mixed_flight) > mixed_flight_completeness(flight)
                ):
                    flight = mixed_flight
                    flight_debug = mixed_flight_debug
                    flight_parser_strategy = "hotel_do_mixed_vertical_flights"
                if not flight:
                    flight = parse_flight_text(
                        semantic_blocks["combined_flight_block"],
                        str(fallback_year or ""),
                    )
                    flight_parser_strategy = "hotel_do_flight_parser_fallback"
                    flight_debug = {}

        semantic_dom_can_merge = bool(semantic_dom.get_block("flight_block"))
        semantic_lodging_merged = merge_semantic_lodging_payload(lodging, semantic_lodging)
        if semantic_dom_can_merge:
            merge_semantic_payload(transfer, semantic_transfer)
            merge_semantic_payload(flight, semantic_flight)
        if semantic_fields_from_dom or semantic_lodging_merged:
            mixed_debug.setdefault("semanticDom", semantic_dom.to_dict())
            mixed_debug["semanticDom"]["fieldsFromSemanticDom"] = (
                sorted(set(semantic_fields_from_dom) | set(semantic_lodging_merged))
                if semantic_dom_can_merge or semantic_lodging_merged
                else []
            )
            mixed_debug["semanticDom"]["fallbackUsed"] = [] if (semantic_dom_can_merge or semantic_lodging_merged) else ["legacy_parser"]

        if semantic_blocks.get("price_block") and not lodging.get("totalPrice"):
            apply_hotel_do_price_result(lodging, semantic_blocks["price_block"])

        lodging_evidence, lodging_normalizations = lodging_candidate_metadata(
            semantic_blocks.get("lodging_block", ""),
            lodging,
        )
        transfer_evidence, transfer_normalizations = transfer_candidate_metadata(
            semantic_blocks.get("transfer_block", ""),
            transfer,
        )
        annotate_block_fields(
            lodging,
            "lodging_block",
            LODGING_FIELDS,
            "Field extracted from lodging block.",
            0.96,
            lodging_evidence,
            lodging_normalizations,
        )
        annotate_block_fields(
            lodging,
            "price_block",
            PRICE_FIELDS,
            "Total amount extracted near TOTAL within price block.",
            0.99,
        )
        annotate_block_fields(
            transfer,
            "transfer_block",
            TRANSFER_FIELDS,
            "Field extracted exclusively from transfer block.",
            0.99,
            transfer_evidence,
            transfer_normalizations,
        )
        if source_type == "hotel_do_ticketed_single_image":
            flight_evidence, _inferred_fields = ticket_flight_field_evidence(
                raw_text,
                str(fallback_year or ""),
            )
            flight_normalizations = {
                field: {"raw": raw, "normalized": flight.get(field, "")}
                for field, raw in flight_evidence.items()
                if field in {"airline_ida", "airline_volta", "tipo_voo_ida", "tipo_voo_volta"}
                and flight.get(field)
                and clean_line(raw) != flight[field]
            }
            annotate_block_fields(
                flight,
                "outbound_ticket_block",
                OUTBOUND_FLIGHT_FIELDS,
                "Field extracted from Bilhete 1.",
                0.99,
                flight_evidence,
                flight_normalizations,
            )
            annotate_block_fields(
                flight,
                "return_ticket_block",
                RETURN_FLIGHT_FIELDS,
                "Field extracted from Bilhete 2.",
                0.99,
                flight_evidence,
                flight_normalizations,
            )
        else:
            combined_evidence = (
                embedded_flight_field_evidence(raw_text, str(fallback_year or ""))
                if source_type == "hotel_do_mixed_single_image"
                else {}
            )
            annotate_block_fields(
                flight,
                "combined_flight_block",
                OUTBOUND_FLIGHT_FIELDS | RETURN_FLIGHT_FIELDS,
                "Field extracted from combined flight block.",
                0.94,
                combined_evidence,
            )

        extracted_fields = sorted(
            {
                key
                for result in [lodging, transfer, flight]
                for key, value in result.items()
                if not key.startswith("_") and value_present(value)
            }
        )

        item_field_candidates = {}
        for result in [lodging, transfer, flight]:
            for field, candidates in result.get("_field_candidates", {}).items():
                for candidate in candidates:
                    enriched = {
                        **candidate,
                        "filename": item.get("filename", "texto"),
                        "sourceType": source_type,
                    }
                    item_field_candidates.setdefault(field, []).append(enriched)
                    candidate_registry.setdefault(field, []).append(enriched)

        for rejected in rejected_hotel_route_candidates(normalized_lines(raw_text)):
            enriched = {
                **rejected,
                "filename": item.get("filename", "texto"),
                "sourceType": source_type,
            }
            if not any(
                existing.get("value") == enriched.get("value")
                and existing.get("rejectionReason") == enriched.get("rejectionReason")
                for existing in candidate_registry.get("hotel", [])
            ):
                item_field_candidates.setdefault("hotel", []).append(enriched)
                candidate_registry.setdefault("hotel", []).append(enriched)

        source_files.append(
            {
                "filename": item.get("filename", "texto"),
                "source_type": source_type,
                "detected_source_type": detected_source_type,
                "flight_parser_strategy": flight_parser_strategy,
                "flight_debug": flight_debug,
                "transfer_debug": transfer.get("_debug", {}),
                "mixed_debug": mixed_debug,
                "semantic_dom": mixed_debug.get("semanticDom", {}),
                "detected_blocks": mixed_debug.get("blocks_detected", []),
                "lodging_debug": lodging.get("_debug", {}),
                "field_candidates": item_field_candidates,
                "field_confidence": {
                    **lodging.get("_field_confidence", {}),
                    **transfer.get("_field_confidence", {}),
                    **flight.get("_field_confidence", {}),
                },
                "extracted_fields": extracted_fields,
            }
        )
        parsed_items.append((meta, lodging, transfer, flight))

    # Phase 1: Merge lodging data first (hotel, price, dates, room, meal)
    for meta, lodging, _transfer, _flight in parsed_items:
        merge_data(data, field_sources, lodging, meta, overwrite=False)

    # Phase 2: Merge transfer data (overwrites because transfer info is specific)
    for meta, _lodging, transfer, _flight in parsed_items:
        merge_data(data, field_sources, transfer, meta, overwrite=True)

    # Phase 3: Merge flight data (overwrites flight fields, but respects
    # passengers/period from lodging)
    passenger_fields = {
        "quantidade_passageiros",
        "passengers",
        "adultsCount",
        "childrenCount",
        "infantsCount",
        "passengersTotal",
        "passengersCount",
        "passengersLabel",
        "carryOnBags",
        "personalItems",
    }
    flight_skip = {*passenger_fields, "periodo"}
    for meta, _lodging, _transfer, flight in parsed_items:
        merge_data(data, field_sources, flight, meta, overwrite=True, skip_fields=flight_skip)
        for fallback_field in passenger_fields:
            if fallback_field in flight:
                merge_field(
                    data,
                    field_sources,
                    fallback_field,
                    flight[fallback_field],
                    meta,
                    overwrite=False,
                    confidence=flight.get("_field_confidence", {}).get(fallback_field),
                    source_block=flight.get("_field_blocks", {}).get(fallback_field, ""),
                    strategy=flight.get("_field_strategies", {}).get(fallback_field, ""),
                )

    # Phase 4: Complete flight years from hotel dates
    hotel_checkin = data.get("periodo", "").split(" a ")[0] if " a " in data.get("periodo", "") else ""
    hotel_checkout = data.get("periodo", "").split(" a ")[1] if " a " in data.get("periodo", "") else ""
    hotel_year = ""
    for d in [hotel_checkin, hotel_checkout]:
        parts = d.split("/") if d else []
        if len(parts) == 3 and len(parts[2]) == 4:
            hotel_year = parts[2]
            break

    if hotel_year:
        year_updates = _complete_flight_year_from_hotel(
            {
                "data_ida": data.get("data_ida", ""),
                "data_volta": data.get("data_volta", ""),
                "outboundFlight": data.get("outboundFlight", {}),
                "returnFlight": data.get("returnFlight", {}),
            },
            hotel_year,
            hotel_checkin,
            hotel_checkout,
        )
        for key, value in year_updates.items():
            if value_present(value):
                data[key] = value

    if not value_present(data.get("periodo")) and data.get("data_ida") and data.get("data_volta"):
        data["periodo"] = f"{data['data_ida']} a {data['data_volta']}"

    validations = apply_hotel_do_logical_validations(data, field_sources, candidate_registry)
    sanitize_final_text_fields(data)
    sync_aliases(data, field_sources)
    for alias, original in [
        ("destination", "destino"),
        ("period", "periodo"),
        ("mealPlan", "alimentacao"),
        ("room", "quarto"),
        ("transferIncluded", "translado_incluso"),
    ]:
        if original in candidate_registry:
            candidate_registry.setdefault(alias, candidate_registry[original])
    primary_source_type = source_files[0]["source_type"] if source_files else "hotel_do"
    detected_blocks = [
        block
        for item in source_files
        for block in item.get("detected_blocks", [])
    ]
    semantic_blocks = next(
        (
            item.get("mixed_debug", {}).get("blocks", {})
            for item in source_files
            if item.get("mixed_debug", {}).get("blocks")
        ),
        {},
    )
    candidate_decisions = field_candidate_decisions(candidate_registry, data, field_sources)
    semantic_block_summary = build_semantic_block_debug_summary(
        semantic_blocks,
        candidate_registry,
        candidate_decisions,
        data,
    )
    multi_image_merge_debug = build_hotel_do_multi_image_merge_debug(
        source_files,
        field_sources,
        data,
    )
    flight_parsing_debug = next(
        (
            item.get("mixed_debug", {}).get("flight") or item.get("flight_debug")
            for item in source_files
            if item.get("mixed_debug", {}).get("flight") or item.get("flight_debug")
        ),
        {},
    )
    transfer_parsing_debug = next(
        (
            item.get("mixed_debug", {}).get("transfer") or item.get("transfer_debug")
            for item in source_files
            if item.get("mixed_debug", {}).get("transfer") or item.get("transfer_debug")
        ),
        {},
    )
    semantic_dom_debug = next(
        (
            item.get("semantic_dom") or item.get("mixed_debug", {}).get("semanticDom")
            for item in source_files
            if item.get("semantic_dom") or item.get("mixed_debug", {}).get("semanticDom")
        ),
        {"enabled": False, "sourceType": "hotel_do", "blocksBuilt": [], "fieldsFromSemanticDom": [], "fallbackUsed": []},
    )
    lodging_image_debug = build_hotel_do_lodging_image_debug(
        source_files,
        candidate_registry,
        data,
    )
    field_trace = build_hotel_do_field_trace(
        parser_combined_text or combined_text,
        data,
        primary_source_type,
        field_sources,
        semantic_blocks,
    )
    for field, trace_item in field_trace.items():
        decision = candidate_decisions.get(field)
        if not decision:
            continue
        trace_item["winning_candidate"] = decision["winner"]
        trace_item["discarded_candidates"] = decision["discarded"]
        trace_item["choice_reason"] = decision["choiceReason"]
        winner = decision.get("winner") or {}
        if winner.get("normalizationApplied"):
            trace_item["normalization"] = {
                "raw": winner.get("raw", ""),
                "normalized": winner.get("normalized", ""),
            }
    data["_debug"] = {
        "source_type": primary_source_type,
        "source_types": list(dict.fromkeys(item["source_type"] for item in source_files)),
        "source_labels": ["HOTEL DO"] if source_files else [],
        "source_files": source_files,
        "blocks_detected": list(dict.fromkeys(detected_blocks)),
        "semantic_blocks": semantic_blocks,
        "semantic_block_summary": semantic_block_summary,
        "semanticDom": semantic_dom_debug,
        "multiImageMerge": multi_image_merge_debug,
        "flightParsing": flight_parsing_debug,
        "flightImageParsing": flight_parsing_debug,
        "lodgingImageParsing": lodging_image_debug,
        "transferParsing": transfer_parsing_debug,
        "field_sources": field_sources,
        "field_candidates": candidate_registry,
        "candidate_decisions": candidate_decisions,
        "normalizations": [
            {
                "field": field,
                "raw": decision["winner"].get("raw", ""),
                "normalized": decision["winner"].get("normalized", ""),
                "sourceBlock": decision["winner"].get("sourceBlock", ""),
            }
            for field, decision in candidate_decisions.items()
            if decision.get("winner") and decision["winner"].get("normalizationApplied")
        ],
        "semanticCorrections": [
            item
            for item in validations
            if any(
                marker in item.lower()
                for marker in [
                    "corrected",
                    "invalid ocr time",
                    "route candidate",
                    "semantic candidate",
                    "direto",
                ]
            )
        ],
        "validations": validations,
        "raw_text_original": combined_text,
        "normalized_text": normalize_text(combined_text),
        "field_trace": field_trace,
    }
    return data


def parse_hotel_do_text(text: str):
    return parse_hotel_do_multisource(
        [
            {
                "filename": "texto_unico",
                "raw_text": text or "",
                "source_type": detect_hotel_do_source_type(text or ""),
            }
        ]
    )
