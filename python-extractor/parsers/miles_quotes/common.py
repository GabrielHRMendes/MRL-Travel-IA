import itertools
import re
from datetime import date

from utils.airports import AIRPORT_TO_CITY
from utils.extraction_candidates import extract_time_candidates_from_block
from utils.text import normalize_spaces, normalize_text, strip_accents


DEFAULT_CPM_BY_AIRLINE = {
    "LATAM": 27,
    "AZUL": 16,
    "SMILES_GOL": 17,
}

AIRPORT_TO_COMMERCIAL_CITY = {
    **AIRPORT_TO_CITY,
    "CNF": "Belo Horizonte",
    "POA": "Porto Alegre",
    "REC": "Recife",
    "BPS": "Porto Seguro",
    "SSA": "Salvador",
    "SDU": "Rio de Janeiro",
    "GIG": "Rio de Janeiro",
    "GRU": "Sao Paulo",
    "CGH": "Sao Paulo",
    "IGU": "Foz do Iguacu",
}

MONTHS = {
    "janeiro": 1,
    "jan": 1,
    "fevereiro": 2,
    "fev": 2,
    "marco": 3,
    "mar": 3,
    "abril": 4,
    "abr": 4,
    "maio": 5,
    "mai": 5,
    "junho": 6,
    "jun": 6,
    "julho": 7,
    "jul": 7,
    "agosto": 8,
    "ago": 8,
    "setembro": 9,
    "set": 9,
    "outubro": 10,
    "out": 10,
    "novembro": 11,
    "nov": 11,
    "dezembro": 12,
    "dez": 12,
}

MILES_NUMBER_PATTERN = r"\d{1,3}(?:[.\s]\d{3})+|\d{4,7}"
MILES_WORD_PATTERN = r"(?:milhas|mifhas|mllhas|pontos|pomos|portos|pts)"
MILES_RE = re.compile(
    rf"(?<!R\$)\b(?P<number>{MILES_NUMBER_PATTERN})(?:,\d+)?\s*{MILES_WORD_PATTERN}\b",
    re.I,
)
MILES_PREFIX_RE = re.compile(
    rf"\b{MILES_WORD_PATTERN}\b[^\d]{{0,40}}(?P<number>{MILES_NUMBER_PATTERN})(?:,\d+)?",
    re.I,
)
MONEY_RE = re.compile(
    r"(?:R\$|BRL|RS|R5|NS)\s*(?P<number>-?\s*\d{1,3}(?:\.\d{3})*,\d{2}|-?\s*\d+,\d{2})",
    re.I,
)
MILES_MONEY_SUMMARY_RE = re.compile(
    rf"(?P<miles>{MILES_NUMBER_PATTERN})\s*{MILES_WORD_PATTERN}\s*\+\s*"
    r"(?P<currency>BRL|R\$|RS|R5|NS)\s*(?P<tax>\d{1,3}(?:\.\d{3})*,\d{2}|\d+,\d{2})",
    re.I,
)
PLUS_MONEY_RE = re.compile(
    r"\+\s*(?:BRL|R\$|RS|R5|NS)?\s*(?P<number>\d{1,3}(?:\.\d{3})*,\d{2}|\d+,\d{2})",
    re.I,
)
TIME_RE = re.compile(r"\b(?P<hour>[01]?\d|2[0-3])\s*[:hH]\s*(?P<minute>[0-5]\d)\b")
IATA_RE = re.compile(r"\b[A-Z]{3}\b")
ROUTE_HEADER_RE = re.compile(
    r"(?P<origin_city>[^()\n]{2,90}?)\s*\((?P<origin_code>[A-Z]{3})\)\s*"
    r"(?:->|=>|=|>|-|\?|\u2192)+\s*"
    r"(?P<destination_city>[^()\n]{2,90}?)\s*\((?P<destination_code>[A-Z]{3})\)"
    r"(?:\s*-\s*(?:(?:SEG|TER|QUA|QUI|SEX|SAB|SAB\.|DOM)\.?\s*)?"
    r"(?P<date>\d{1,2}/\d{1,2}(?:/\d{2,4})?))?",
    re.I,
)


def empty_emissoes_vip_data():
    return {
        "companhia": "",
        "origem": "",
        "destino": "",
        "cidade_destino": "",
        "data_ida": "",
        "data_volta": "",
        "aeroporto_origem_ida": "",
        "aeroporto_destino_ida": "",
        "horario_ida_saida": "",
        "horario_ida_chegada": "",
        "tipo_ida": "",
        "aeroporto_origem_volta": "",
        "aeroporto_destino_volta": "",
        "horario_volta_saida": "",
        "horario_volta_chegada": "",
        "tipo_volta": "",
        "trip_type": "",
        "milhas": 0,
        "taxa": 0,
        "cpm": 0,
    }


def fold_ocr(value):
    value = value or ""
    replacements = {
        "Ã¡": "a",
        "Ã ": "a",
        "Ã¢": "a",
        "Ã£": "a",
        "Ã©": "e",
        "Ãª": "e",
        "Ã­": "i",
        "Ã³": "o",
        "Ã´": "o",
        "Ãµ": "o",
        "Ãº": "u",
        "Ã§": "c",
        "Ã": "A",
        "Ã‰": "E",
        "Ã“": "O",
        "Ã‡": "C",
        "Ãƒ": "A",
        "SÃB": "SAB",
        "sÃ¡b": "sab",
        "PreÃ§o": "Preco",
        "opÃ§Ã£o": "opcao",
        "extraÃ§Ã£o": "extracao",
    }

    for source, target in replacements.items():
        value = value.replace(source, target)

    return strip_accents(value)


def normalize_for_compare(value):
    value = fold_ocr(value).lower()
    value = re.sub(r"[^a-z0-9/]+", " ", value)
    return normalize_spaces(value)


def normalize_airline_mode(value):
    normalized = normalize_for_compare(value).replace("_", " ")

    if normalized == "latam":
        return "LATAM"

    if normalized == "azul":
        return "AZUL"

    if normalized in {"smiles gol", "smiles", "gol"}:
        return "SMILES_GOL"

    return ""


def normalize_ocr_text(text):
    text = normalize_text(text or "")
    text = text.replace("\u2192", " -> ")
    text = text.replace("â†’", " -> ")
    text = text.replace("Ã¢â€ â€™", " -> ")
    text = text.replace("↔", " <-> ")
    text = re.sub(r"\bpomos\b", "pontos", text, flags=re.I)
    text = re.sub(r"\bportos\b", "pontos", text, flags=re.I)
    text = re.sub(r"\bmifhas\b|\bmllhas\b", "milhas", text, flags=re.I)
    return text


def parse_miles_number(value):
    digits = re.sub(r"\D", "", value or "")
    return int(digits) if digits else 0


def parse_money_amount(value):
    value = re.sub(r"\s+", "", value or "")
    for token in ["BRL", "R$", "RS", "NS", "R5"]:
        value = value.replace(token, "")
        value = value.replace(token.lower(), "")
    value = value.replace(".", "").replace(",", ".")

    try:
        return float(value)
    except ValueError:
        return 0


def parse_year(value):
    if not value:
        return None

    year = int(value)
    return 2000 + year if year < 100 else year


def extract_date_context(text):
    text = text or ""
    range_match = re.search(
        r"\b\d{1,2}/\d{1,2}/(?P<year1>\d{2,4})\s*[-\u2013\u2014]\s*"
        r"\d{1,2}/\d{1,2}/(?P<year2>\d{2,4})\b",
        text,
    )

    if range_match:
        return parse_year(range_match.group("year1"))

    full_match = re.search(r"\b\d{1,2}/\d{1,2}/(?P<year>\d{2,4})\b", text)
    if full_match:
        return parse_year(full_match.group("year"))

    loose_year_match = re.search(r"\b(20\d{2})\b", text)
    if loose_year_match:
        return int(loose_year_match.group(1))

    return None


def parse_portuguese_short_date(value, year_context=None, today=None):
    today = today or date.today()
    value = normalize_spaces(value or "")

    if not value:
        return ""

    numeric_match = re.search(r"\b(\d{1,2})/(\d{1,2})(?:/(\d{2,4}))?\b", value)
    if numeric_match:
        day = int(numeric_match.group(1))
        month = int(numeric_match.group(2))
        explicit_year = parse_year(numeric_match.group(3)) if numeric_match.group(3) else None
        year = explicit_year or year_context
        return f"{day:02d}/{month:02d}/{year:04d}" if year else f"{day:02d}/{month:02d}"

    folded = fold_ocr(value).lower()
    folded = folded.replace(".", " ")
    textual_match = re.search(
        r"\b(\d{1,2})\s+de\s+([a-z]+)(?:\s+de\s+(\d{2,4}))?\b",
        folded,
    )

    if textual_match and textual_match.group(2) in MONTHS:
        day = int(textual_match.group(1))
        month = MONTHS[textual_match.group(2)]
        explicit_year = parse_year(textual_match.group(3)) if textual_match.group(3) else None
        year = explicit_year or year_context
        return f"{day:02d}/{month:02d}/{year:04d}" if year else f"{day:02d}/{month:02d}"

    return ""


def complete_date(value, year_context=None, today=None):
    return parse_portuguese_short_date(value, year_context, today) or normalize_spaces(value or "")


def extract_date_fragment(text):
    text = text or ""
    numeric_match = re.search(r"\b\d{1,2}/\d{1,2}(?:/\d{2,4})?\b", text)
    if numeric_match:
        return numeric_match.group(0)

    textual_match = re.search(
        r"\b\d{1,2}\s+de\s+[\w.]+(?:\s+de\s+\d{2,4})?\b",
        text,
        re.I,
    )
    if textual_match:
        return textual_match.group(0)

    folded = fold_ocr(text)
    folded_match = re.search(
        r"\b\d{1,2}\s+de\s+[\w.]+(?:\s+de\s+\d{2,4})?\b",
        folded,
        re.I,
    )
    if folded_match:
        return folded_match.group(0)

    return ""


def extract_miles_money_summary(text):
    summaries = extract_miles_money_summaries(text)
    if not summaries:
        return None

    return summaries[-1]


def extract_miles_money_summaries(text):
    summaries = []

    for match in MILES_MONEY_SUMMARY_RE.finditer(text or ""):
        summaries.append(
            {
                "miles": parse_miles_number(match.group("miles")),
                "tax": parse_money_amount(match.group("tax")),
                "matched": normalize_spaces(match.group(0)),
                "start": match.start(),
                "end": match.end(),
            }
        )

    return summaries


def find_line_window_start(text, keywords, window_size=3):
    lines = (text or "").splitlines(keepends=True)
    cursor = 0
    starts = []

    for line in lines:
        starts.append(cursor)
        cursor += len(line)

    for index in range(len(lines)):
        window = "".join(lines[index : index + window_size])
        normalized = normalize_for_compare(window)

        if all(keyword in normalized for keyword in keywords):
            anchor = keywords[0] if keywords else ""
            for offset, line in enumerate(lines[index : index + window_size]):
                if anchor and anchor in normalize_for_compare(line):
                    return starts[index + offset]

            return starts[index]

    return -1


def section_after_keywords(text, keywords, window_size=3):
    start = find_line_window_start(text, keywords, window_size=window_size)
    return (text or "")[start:] if start >= 0 else ""


def time_match_line(block, match):
    line_start = (block or "").rfind("\n", 0, match.start()) + 1
    line_end = (block or "").find("\n", match.end())
    if line_end == -1:
        line_end = len(block or "")

    return (block or "")[line_start:line_end]


def is_duration_time_match(block, match):
    line = time_match_line(block, match)
    if IATA_RE.search(line):
        return False

    normalized = normalize_for_compare(line)
    return bool(re.search(r"\b\d{1,2}\s*h\s*\d{2}\s*min\b", normalized))


def normalize_summary_result(summary):
    if not summary:
        return None

    return {
        "miles": summary.get("miles", 0),
        "tax": summary.get("tax", 0),
        "matched": summary.get("matched", ""),
    }


def context_around(text, start, end, radius=130):
    return text[max(0, start - radius) : min(len(text), end + radius)]


def is_ignored_miles_context(context):
    normalized = normalize_for_compare(context)
    ignored_keywords = [
        "saldo",
        "saldo azul",
        "fidelidade sera",
        "fidelidade sara",
        "fidetidade",
        "sera de",
        "sara de",
        "conta",
        "remanescente",
    ]
    return any(keyword in normalized for keyword in ignored_keywords)


def extract_miles_candidates(text):
    candidates = []
    seen = set()

    for regex in [MILES_RE, MILES_PREFIX_RE]:
        for match in regex.finditer(text or ""):
            value = parse_miles_number(match.group("number"))
            if value < 1000:
                continue

            key = (match.start("number"), match.end("number"), value)
            if key in seen:
                continue

            seen.add(key)
            line_start = (text or "").rfind("\n", 0, match.start()) + 1
            line_end = (text or "").find("\n", match.end())
            if line_end == -1:
                line_end = len(text or "")
            line_context = (text or "")[line_start:line_end]
            context = context_around(text, match.start(), match.end())
            if is_ignored_miles_context(line_context):
                continue

            candidates.append(
                {
                    "value": value,
                    "start": match.start(),
                    "end": match.end(),
                    "matched_text": normalize_spaces(match.group(0)),
                    "line_context": normalize_spaces(line_context),
                    "context": context,
                }
            )

    return sorted(candidates, key=lambda item: item["start"])


def split_flight_sections(text):
    sections = []
    patterns = [
        (
            "ida",
            r"(?:passagem\s+de\s+ida|voo\s+de\s+ida|\bida\b)(.*?)(?:passagem\s+de\s+volta|voo\s+de\s+volta|\bvolta\b|$)",
        ),
        ("volta", r"(?:passagem\s+de\s+volta|voo\s+de\s+volta|\bvolta\b)(.*)$"),
    ]

    for role, pattern in patterns:
        match = re.search(pattern, text or "", re.I | re.S)
        if match:
            sections.append((role, match.group(1)))

    return sections


def extract_section_miles_sum(text):
    section_values = []

    for _role, section in split_flight_sections(text):
        values = [candidate["value"] for candidate in extract_miles_candidates(section)]
        if values:
            section_values.append(max(values))

    if len(section_values) >= 2:
        return sum(section_values[:2])

    return 0


def extract_total_labeled_miles(candidates):
    total_keywords = {"total", "resumo", "pedido", "valor total", "passagens total"}
    labeled = []

    for candidate in candidates:
        normalized_context = normalize_for_compare(candidate["context"])
        if any(keyword in normalized_context for keyword in total_keywords):
            labeled.append(candidate["value"])

    return max(labeled) if labeled else 0


def extract_azul_summary_miles(text, candidates):
    if not candidates:
        return 0

    cutoff = first_route_header_index(text)
    if cutoff >= len(text or ""):
        return 0

    top_candidates = [
        candidate
        for candidate in candidates
        if candidate["start"] < min(cutoff, 1000)
        and not is_ignored_miles_context(
            candidate.get("line_context") or candidate["context"]
        )
    ]

    if top_candidates:
        return max(candidate["value"] for candidate in top_candidates)

    return 0


def extract_miles(text, airline):
    summary = extract_miles_money_summary(text)
    if summary:
        return summary["miles"]

    candidates = extract_miles_candidates(text)
    values = [candidate["value"] for candidate in candidates]

    if not values:
        return 0

    if airline == "AZUL":
        summary_miles = extract_azul_summary_miles(text, candidates)
        if summary_miles:
            return summary_miles

    total_labeled = extract_total_labeled_miles(candidates)
    if total_labeled:
        return total_labeled

    section_sum = extract_section_miles_sum(text)
    if section_sum:
        return section_sum

    values_desc = sorted(values, reverse=True)

    if len(values_desc) >= 3:
        biggest = values_desc[0]
        for pair in itertools.combinations(values_desc[1:], 2):
            if abs(biggest - sum(pair)) <= 1:
                return biggest

    if airline == "AZUL" and len(values_desc) >= 2:
        return sum(values_desc[:2])

    if airline == "AZUL":
        return 0

    if len(values_desc) == 2:
        return sum(values_desc)

    return values_desc[0]


def extract_plus_money(text):
    match = PLUS_MONEY_RE.search(text or "")
    return parse_money_amount(match.group("number")) if match else 0


def first_route_header_index(text):
    matches = get_route_header_matches(text)
    return matches[0].start() if matches else len(text or "")


def extract_tax(text, airline=""):
    summary = extract_miles_money_summary(text)
    if summary:
        return summary["tax"]

    if airline == "AZUL":
        top_text = (text or "")[: first_route_header_index(text)]
        value = extract_plus_money(top_text)
        if value > 0:
            return value

    labeled_values = []
    for match in MONEY_RE.finditer(text or ""):
        context = context_around(text, match.start(), match.end(), radius=90)
        normalized = normalize_for_compare(context)
        if any(token in normalized for token in ["taxa", "taxas", "embarque", "dinheiro"]):
            labeled_values.append(parse_money_amount(match.group("number")))

    positive_labeled = [value for value in labeled_values if value > 0]
    if positive_labeled:
        return max(positive_labeled)

    plus_value = extract_plus_money(text)
    if plus_value > 0:
        return plus_value

    money_values = [
        parse_money_amount(match.group("number")) for match in MONEY_RE.finditer(text or "")
    ]
    positive_values = [value for value in money_values if value > 0]
    return min(positive_values) if positive_values else 0


def parse_stop_type(block):
    normalized = normalize_for_compare(block)

    if "conex" in normalized:
        count_match = re.search(r"\b(\d+)\s+conex", normalized)
        count = count_match.group(1) if count_match else "1"
        suffix = "CONEXÃO" if count == "1" else "CONEXÕES"
        return f"{count} {suffix}"

    if "parada" in normalized:
        count_match = re.search(r"\b(\d+)\s+paradas?", normalized)
        if not count_match:
            return ""

        count = count_match.group(1)
        suffix = "PARADA" if count == "1" else "PARADAS"
        return f"{count} {suffix}"

    if "escala" in normalized and "sem escala" not in normalized:
        count_match = re.search(r"\b(\d+)\s+escalas?", normalized)
        count = count_match.group(1) if count_match else "1"
        suffix = "PARADA" if count == "1" else "PARADAS"
        return f"{count} {suffix}"

    if "direto" in normalized or "sem escala" in normalized or not normalized:
        return "DIRETO"

    return ""


def add_time_candidate(candidates, seen, time_value, position):
    if not time_value or time_value in seen:
        return

    seen.add(time_value)
    candidates.append((position, time_value))


def extract_times_from_block(block):
    candidates = extract_time_candidates_from_block(
        block,
        field="flight_time",
        source="miles_quotes",
        allow_visual_minutes=False,
        infer_single_digit_11=False,
    )
    return [candidate.value for candidate in candidates]


def extract_iata_codes(block):
    ignored = {"BRL", "RSP", "CPF", "GOL"}
    return [code for code in IATA_RE.findall(block or "") if code not in ignored]


def extract_time_airport_pairs(block):
    pairs = []
    patterns = [
        re.compile(
            r"\b(?P<hour>[01]?\d|2[0-3])\s*[:hH]\s*(?P<minute>[0-5]\d)[ \t]+(?P<code>[A-Z]{3})\b"
        ),
        re.compile(
            r"\b(?P<code>[A-Z]{3})[ \t]+(?P<hour>[01]?\d|2[0-3])\s*[:hH]\s*(?P<minute>[0-5]\d)\b"
        ),
    ]

    for pattern in patterns:
        for match in pattern.finditer(block or ""):
            code = match.group("code").upper()
            if code in {"BRL", "GOL"}:
                continue
            pairs.append(
                (
                    match.start(),
                    {
                        "time": f"{int(match.group('hour')):02d}:{int(match.group('minute')):02d}",
                        "code": code,
                    },
                )
            )

    return [pair for _position, pair in sorted(pairs, key=lambda item: item[0])]


def clean_city_label(value):
    value = normalize_spaces(value or "")
    value = re.sub(r"^[^A-Za-z0-9]+", "", value).strip(" -:|")
    value = re.sub(r"\s+", " ", value)
    return value


def city_from_airport_label(value):
    city = clean_city_label(value)
    city = re.sub(
        r"\b(?:SEG|TER|QUA|QUI|SEX|SAB|DOM)\.?\s+\d{1,2}/\d{1,2}(?:/\d{2,4})?\b.*$",
        "",
        city,
        flags=re.I,
    )
    city = city.strip(" -:|")

    if " - " in city:
        return normalize_spaces(city.split(" - ", 1)[0])

    return city


def infer_city_from_airport(code):
    return AIRPORT_TO_COMMERCIAL_CITY.get((code or "").upper(), "")


def extract_city_airport_pairs(text):
    pairs = []
    pattern = re.compile(
        r"(?P<city>[^,\n]{2,90}?),\s*(?P<code>[A-Z]{3})\s*-\s*(?P<country>[^\n|]+)",
        re.I,
    )

    for match in pattern.finditer(text or ""):
        pairs.append(
            {
                "city": clean_city_label(match.group("city")),
                "code": match.group("code").upper(),
                "country": normalize_spaces(match.group("country")),
            }
        )

    return pairs


def get_route_header_matches(text):
    return list(ROUTE_HEADER_RE.finditer(text or ""))


def fill_segment_data(data, prefix, segment):
    data[f"data_{prefix}"] = segment.get("date", "")
    data[f"aeroporto_origem_{prefix}"] = segment.get("origin_code", "")
    data[f"aeroporto_destino_{prefix}"] = segment.get("destination_code", "")
    data[f"horario_{prefix}_saida"] = segment.get("departure_time", "")
    data[f"horario_{prefix}_chegada"] = segment.get("arrival_time", "")
    data[f"tipo_{prefix}"] = segment.get("flight_type", "")


def merge_present(base, parsed):
    for key, value in (parsed or {}).items():
        if key == "_debug":
            continue
        if value not in ("", None, 0):
            base[key] = value
    return base


def infer_trip_type(data):
    outbound_fields = [
        "data_ida",
        "aeroporto_origem_ida",
        "aeroporto_destino_ida",
        "horario_ida_saida",
        "horario_ida_chegada",
    ]
    return_fields = [
        "data_volta",
        "aeroporto_origem_volta",
        "aeroporto_destino_volta",
        "horario_volta_saida",
        "horario_volta_chegada",
    ]

    if any(data.get(field) for field in return_fields):
        return "round_trip"

    if any(data.get(field) for field in outbound_fields):
        return "one_way"

    return ""


def score_data(data):
    return sum(1 for value in data.values() if value not in ("", None, 0) and not isinstance(value, dict))
