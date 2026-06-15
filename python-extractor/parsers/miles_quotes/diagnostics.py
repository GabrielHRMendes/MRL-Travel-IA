import re

from parsers.miles_quotes.common import (
    MONEY_RE,
    TIME_RE,
    context_around,
    extract_city_airport_pairs,
    extract_miles_candidates,
    extract_miles_money_summary,
    extract_time_airport_pairs,
    get_route_header_matches,
    normalize_for_compare,
    normalize_ocr_text,
    normalize_spaces,
    parse_money_amount,
)
from parsers.miles_quotes.company_detector import detect_airline, detect_travel_miles_source_type


FIELD_ORDER = [
    "companhia",
    "origem",
    "destino",
    "data_ida",
    "data_volta",
    "aeroporto_origem_ida",
    "aeroporto_destino_ida",
    "horario_ida_saida",
    "horario_ida_chegada",
    "tipo_ida",
    "aeroporto_origem_volta",
    "aeroporto_destino_volta",
    "horario_volta_saida",
    "horario_volta_chegada",
    "tipo_volta",
    "milhas",
    "taxa",
]

FIELD_LABELS = {
    "companhia": "Companhia",
    "origem": "Origem",
    "destino": "Destino",
    "data_ida": "Data ida",
    "data_volta": "Data volta",
    "aeroporto_origem_ida": "Aeroporto origem ida",
    "aeroporto_destino_ida": "Aeroporto destino ida",
    "horario_ida_saida": "Horario saida ida",
    "horario_ida_chegada": "Horario chegada ida",
    "tipo_ida": "Tipo ida",
    "aeroporto_origem_volta": "Aeroporto origem volta",
    "aeroporto_destino_volta": "Aeroporto destino volta",
    "horario_volta_saida": "Horario saida volta",
    "horario_volta_chegada": "Horario chegada volta",
    "tipo_volta": "Tipo volta",
    "milhas": "Milhas",
    "taxa": "Taxa",
}

FIELD_GROUPS = {
    "origem": ["origem"],
    "destino": ["destino"],
    "datas": ["data_ida", "data_volta"],
    "horarios": [
        "horario_ida_saida",
        "horario_ida_chegada",
        "horario_volta_saida",
        "horario_volta_chegada",
    ],
    "tipo_voo": ["tipo_ida", "tipo_volta"],
    "milhas": ["milhas"],
    "taxa": ["taxa"],
}

STATUS_FOUND = "found"
STATUS_OCR_MISS = "ocr_miss"
STATUS_PARSER_MISS = "missed_by_parser"
STATUS_FRONTEND_MAPPING_MISS = "frontend_mapping_miss"
STATUS_LOW_CONFIDENCE_OCR = "low_confidence_ocr"
STATUS_PARTIAL_OCR_CANDIDATE = "partial_ocr_candidate"


def is_present(value):
    return value not in ("", None, 0, 0.0)


def classify_field_status(raw_present, parser_found, low_confidence=False, partial=False):
    if parser_found:
        return STATUS_FOUND, None

    if raw_present and partial:
        return STATUS_PARTIAL_OCR_CANDIDATE, "PARTIAL_OCR_CANDIDATE"

    if raw_present:
        return STATUS_PARSER_MISS, "PARSER_MISS"

    if low_confidence:
        return STATUS_LOW_CONFIDENCE_OCR, "LOW_CONFIDENCE_OCR"

    return STATUS_OCR_MISS, "OCR_MISS"


def empty_ocr_confidence_summary():
    return {
        "mean": None,
        "low_confidence_threshold": 65,
        "low_confidence_tokens": [],
        "tokens": [],
    }


def combine_ocr_confidence_summaries(raw_texts):
    summaries = [
        item.get("ocr_confidence_summary")
        for item in raw_texts or []
        if isinstance(item, dict) and item.get("ocr_confidence_summary")
    ]

    if not summaries:
        return empty_ocr_confidence_summary()

    tokens = []
    low_confidence_tokens = []
    weighted_sum = 0
    weighted_count = 0
    threshold = summaries[0].get("low_confidence_threshold", 65)

    for summary in summaries:
        summary_tokens = summary.get("tokens", [])
        tokens.extend(summary_tokens)
        low_confidence_tokens.extend(summary.get("low_confidence_tokens", []))

        mean = summary.get("mean")
        if mean is not None and summary_tokens:
            weighted_sum += float(mean) * len(summary_tokens)
            weighted_count += len(summary_tokens)

    mean = round(weighted_sum / weighted_count, 2) if weighted_count else None

    return {
        "mean": mean,
        "low_confidence_threshold": threshold,
        "low_confidence_tokens": low_confidence_tokens,
        "tokens": tokens,
    }


def source_types_from_raw_texts(raw_texts):
    source_types = []

    for item in raw_texts or []:
        if not isinstance(item, dict):
            continue

        source_type = item_source_type(item)
        if source_type not in source_types:
            source_types.append(source_type)

    return source_types


def item_source_type(item):
    return item.get("parser_source_type") or item.get("source_type") or "unknown"


def collect_region_debug(raw_texts):
    regions = []
    for item in raw_texts or []:
        if not isinstance(item, dict):
            continue
        filename = item.get("filename", "texto")
        region_texts = item.get("regions") or {}
        for region in item.get("region_debug", []) or []:
            if isinstance(region, dict):
                name = region.get("name", "")
                text = region_texts.get(name, "")
                regions.append(
                    {
                        "filename": filename,
                        **region,
                        "text": region.get("text", text),
                    }
                )
        for name, text in region_texts.items():
            if not any(region.get("filename") == filename and region.get("name") == name for region in regions):
                regions.append(
                    {
                        "filename": filename,
                        "name": name,
                        "chars": len(text or ""),
                        "text": text,
                    }
                )
    return regions


def detected_layout_from_raw_texts(raw_texts):
    for item in raw_texts or []:
        if isinstance(item, dict) and item.get("layout"):
            return item.get("layout")
    return ""


def source_label(source_type):
    return {
        "azul_miles": "Azul Miles",
        "latam_miles": "LATAM Miles",
        "smiles_gol_miles": "Smiles/GOL Miles",
        "manual_text": "texto colado pelo usuario",
        "ocr_image": "OCR de imagem",
        "pdf_text": "PDF",
        "uploaded_file": "arquivo enviado",
    }.get(source_type or "", source_type or "")


def source_for_candidate(candidate_text, raw_texts):
    source_types = source_types_from_raw_texts(raw_texts)

    if not candidate_text:
        return ""

    normalized_candidate = normalize_for_compare(candidate_text)
    if not normalized_candidate:
        return source_types[0] if len(source_types) == 1 else ""

    matched_sources = []
    for item in raw_texts or []:
        if not isinstance(item, dict):
            continue

        raw_text = "\n\n".join(
            part
            for part in [item.get("raw_text", ""), item.get("regional_text", "")]
            if part
        )
        source_type = item_source_type(item)
        if normalized_candidate in normalize_for_compare(raw_text):
            if source_type not in matched_sources:
                matched_sources.append(source_type)

    if matched_sources:
        return " + ".join(matched_sources)

    return source_types[0] if len(source_types) == 1 else " + ".join(source_types)


def low_confidence_for_missing_field(summary):
    mean = summary.get("mean")
    tokens = summary.get("tokens", [])
    low_tokens = summary.get("low_confidence_tokens", [])

    if mean is not None and mean < 60:
        return True

    if tokens and len(low_tokens) / max(len(tokens), 1) >= 0.35:
        return True

    return False


def estimate_confidence_score(parsed_data, ocr_confidence_summary, regions):
    parsed_data = parsed_data or {}
    expected_fields = [
        "companhia",
        "milhas",
        "taxa",
        "aeroporto_origem_ida",
        "aeroporto_destino_ida",
        "horario_ida_saida",
        "horario_ida_chegada",
    ]

    if parsed_data.get("trip_type") != "one_way":
        expected_fields.extend(
            [
                "aeroporto_origem_volta",
                "aeroporto_destino_volta",
                "horario_volta_saida",
                "horario_volta_chegada",
            ]
        )

    present = sum(1 for field in expected_fields if parsed_data.get(field) not in ("", None, 0))
    field_score = present / max(len(expected_fields), 1)
    ocr_mean = ocr_confidence_summary.get("mean")
    ocr_score = (float(ocr_mean) / 100) if ocr_mean is not None else 1
    regional_bonus = 0.05 if regions else 0

    return round(min(1, field_score * 0.8 + ocr_score * 0.15 + regional_bonus) * 100)


def trim_context(value, limit=260):
    value = normalize_spaces(value or "")
    return value[:limit].strip()


def context_for_match(text, match, radius=110):
    return trim_context(context_around(text, match.start(), match.end(), radius=radius))


def find_value_context(text, value):
    if not is_present(value):
        return ""

    value_text = str(value)
    direct = re.search(re.escape(value_text), text or "", re.I)
    if direct:
        return context_for_match(text, direct)

    normalized_value = normalize_for_compare(value_text)
    if not normalized_value:
        return ""

    for line in (text or "").splitlines():
        if normalized_value in normalize_for_compare(line):
            return trim_context(line)

    if isinstance(value, (int, float)):
        numeric = str(value).replace(".", ",")
        numeric_digits = re.sub(r"\D", "", numeric)
        for line in (text or "").splitlines():
            if numeric_digits and numeric_digits in re.sub(r"\D", "", line):
                return trim_context(line)

    return ""


def first_regex_context(text, pattern, flags=re.I):
    match = re.search(pattern, text or "", flags)
    return context_for_match(text, match) if match else ""


def date_context(text, index):
    matches = list(
        re.finditer(
            r"\b\d{1,2}/\d{1,2}(?:/\d{2,4})?\b|\b\d{1,2}\s+de\s+[\w.]+(?:\s+de\s+\d{2,4})?\b",
            text or "",
            re.I,
        )
    )
    if len(matches) > index:
        return context_for_match(text, matches[index])
    return ""


def time_context(text, index):
    matches = list(TIME_RE.finditer(text or ""))
    if len(matches) > index:
        return context_for_match(text, matches[index])

    pairs = extract_time_airport_pairs(text)
    if len(pairs) > index:
        return pairs[index].get("time", "")

    return ""


def airport_context(text, code, index):
    if code:
        context = find_value_context(text, code)
        if context:
            return context

    matches = list(re.finditer(r"\b[A-Z]{3}\b", text or ""))
    clean_matches = [match for match in matches if match.group(0) not in {"BRL", "RSP", "CPF"}]
    if len(clean_matches) > index:
        return context_for_match(text, clean_matches[index])

    return ""


def city_context(text, field):
    pairs = extract_city_airport_pairs(text)
    route_matches = get_route_header_matches(text)

    if field == "origem":
        if pairs:
            return trim_context(
                f"{pairs[0].get('city', '')}, {pairs[0].get('code', '')} - {pairs[0].get('country', '')}"
            )
        if route_matches:
            return trim_context(route_matches[0].group(0))

    if field == "destino":
        if len(pairs) >= 2:
            return trim_context(
                f"{pairs[1].get('city', '')}, {pairs[1].get('code', '')} - {pairs[1].get('country', '')}"
            )
        if route_matches:
            return trim_context(route_matches[0].group(0))

    return ""


def type_context(text, index):
    matches = list(re.finditer(r"\b(?:direto|sem escala|\d+\s+(?:paradas?|conex(?:ao|oes|[a-z]*)))\b", text or "", re.I))
    if len(matches) > index:
        return context_for_match(text, matches[index])

    partial_matches = list(
        re.finditer(
            r"[^\n]{0,24}\b(?:parada|paradas|conex(?:ao|oes|[a-z]*)|escala)\b[^\n]{0,70}",
            text or "",
            re.I,
        )
    )
    if len(partial_matches) > index:
        return trim_context(partial_matches[index].group(0))

    return ""


def role_block(text, role):
    role_pattern = (
        r"\b(?:passagem\s+de\s+ida|o\s+voo\s+de\s+ida|voo\s+de\s+ida|\bida\b)"
        if role == "ida"
        else r"\b(?:passagem\s+de\s+volta|o\s+voo\s+de\s+volta|voo\s+de\s+volta|\bvolta\b)"
    )
    start_match = re.search(role_pattern, text or "", re.I)
    if not start_match:
        return ""

    if role == "ida":
        end_match = re.search(
            r"\b(?:passagem\s+de\s+volta|o\s+voo\s+de\s+volta|voo\s+de\s+volta|\bvolta\b)",
            (text or "")[start_match.end() :],
            re.I,
        )
        end = start_match.end() + end_match.start() if end_match else len(text or "")
    else:
        end_match = re.search(
            r"\b(?:taxas\s+da\s+viagem|resumo\s+do\s+pedido)\b",
            (text or "")[start_match.end() :],
            re.I,
        )
        end = start_match.end() + end_match.start() if end_match else len(text or "")

    return (text or "")[start_match.start() : end]


def is_partial_candidate(field, candidate_text, parser_found):
    if parser_found or field not in {"tipo_ida", "tipo_volta"} or not candidate_text:
        return False

    normalized = normalize_for_compare(candidate_text)

    if "direto" in normalized or "sem escala" in normalized:
        return False

    if re.search(r"\b\d+\s+(?:parada|paradas|conex|escala)", normalized):
        return False

    return any(token in normalized for token in ["parada", "conex", "escala"])


def attempted_strategy_for_field(field):
    strategies = {
        "milhas": "Resumo financeiro superior; soma ida+volta; regex de milhas/pontos.",
        "taxa": "Resumo financeiro superior; taxa rotulada; menor valor monetario positivo.",
        "tipo_ida": "Tipo explicito: direto, sem escala, N paradas ou N conexoes.",
        "tipo_volta": "Tipo explicito: direto, sem escala, N paradas ou N conexoes.",
        "data_ida": "Data no bloco de ida ou cabecalho do itinerario.",
        "data_volta": "Data no bloco de volta ou cabecalho do itinerario.",
        "horario_ida_saida": "Par aeroporto+horario ou lista de horarios no bloco de ida.",
        "horario_ida_chegada": "Par aeroporto+horario ou lista de horarios no bloco de ida.",
        "horario_volta_saida": "Par aeroporto+horario ou lista de horarios no bloco de volta.",
        "horario_volta_chegada": "Par aeroporto+horario ou lista de horarios no bloco de volta.",
    }
    return strategies.get(field, "Busca por valor extraido, candidato textual e contexto do campo.")


def failure_reason_for_field(field, candidate_text, status):
    if status == STATUS_PARTIAL_OCR_CANDIDATE:
        return "Ha evidencia parcial no OCR, mas falta informacao segura para preencher automaticamente."

    if status == STATUS_PARSER_MISS and field == "milhas":
        return "Candidato de pontos/milhas identificado no OCR, mas a estrategia financeira nao retornou total seguro."

    if status == STATUS_PARSER_MISS:
        return "Trecho relacionado existe no OCR, mas o parser nao conseguiu mapear o campo."

    if status == STATUS_LOW_CONFIDENCE_OCR:
        return "OCR com baixa confianca global; campo nao foi extraido com seguranca."

    if status == STATUS_OCR_MISS:
        return "Nenhum candidato textual confiavel foi localizado no OCR normalizado."

    return ""


def miles_context(text, parsed_value):
    summary = extract_miles_money_summary(text)
    if summary:
        return summary.get("matched", "")

    candidates = extract_miles_candidates(text)
    for candidate in candidates:
        if parsed_value and candidate.get("value") == parsed_value:
            return trim_context(candidate.get("context", ""))

    if candidates:
        return trim_context(candidates[-1].get("context", ""))

    return ""


def tax_context(text, parsed_value):
    summary = extract_miles_money_summary(text)
    if summary:
        return summary.get("matched", "")

    for match in MONEY_RE.finditer(text or ""):
        value = parse_money_amount(match.group("number"))
        if parsed_value and abs(value - float(parsed_value)) < 0.01:
            return context_for_match(text, match)

    match = MONEY_RE.search(text or "")
    return context_for_match(text, match) if match else ""


def candidate_for_field(field, text, parsed_data):
    parsed_value = parsed_data.get(field)

    if field == "companhia":
        return find_value_context(text, parsed_value) or first_regex_context(
            text,
            r"\b(?:latam|azul|smiles|gol)\b",
        )

    if field in {"origem", "destino"}:
        return find_value_context(text, parsed_value) or city_context(text, field)

    if field == "data_ida":
        return find_value_context(text, parsed_value) or date_context(text, 0)

    if field == "data_volta":
        return find_value_context(text, parsed_value) or date_context(text, 1)

    if field == "aeroporto_origem_ida":
        return airport_context(text, parsed_value, 0)

    if field == "aeroporto_destino_ida":
        return airport_context(text, parsed_value, 1)

    if field == "aeroporto_origem_volta":
        return airport_context(text, parsed_value, 2)

    if field == "aeroporto_destino_volta":
        return airport_context(text, parsed_value, 3)

    if field == "horario_ida_saida":
        return find_value_context(text, parsed_value) or time_context(text, 0)

    if field == "horario_ida_chegada":
        return find_value_context(text, parsed_value) or time_context(text, 1)

    if field == "horario_volta_saida":
        return find_value_context(text, parsed_value) or time_context(text, 2)

    if field == "horario_volta_chegada":
        return find_value_context(text, parsed_value) or time_context(text, 3)

    if field == "tipo_ida":
        return (
            find_value_context(text, parsed_value)
            or type_context(role_block(text, "ida"), 0)
            or type_context(text, 0)
        )

    if field == "tipo_volta":
        return (
            find_value_context(text, parsed_value)
            or type_context(role_block(text, "volta"), 0)
            or type_context(text, 1)
        )

    if field == "milhas":
        return miles_context(text, parsed_value)

    if field == "taxa":
        return tax_context(text, parsed_value)

    return find_value_context(text, parsed_value)


def build_field_trace(text, parsed_data, ocr_confidence_summary, raw_texts=None):
    trace = {}
    low_confidence = low_confidence_for_missing_field(ocr_confidence_summary)
    parser_debug = (parsed_data or {}).get("_debug", {})
    field_trace_overrides = parser_debug.get("field_trace_overrides", {})

    for field in FIELD_ORDER:
        value = parsed_data.get(field)
        parser_found = is_present(value)
        candidate_text = candidate_for_field(field, text, parsed_data)
        origin_source_type = source_for_candidate(candidate_text, raw_texts or [])
        raw_present = bool(candidate_text)
        partial = is_partial_candidate(field, candidate_text, parser_found)
        status, error_type = classify_field_status(
            raw_present=raw_present,
            parser_found=parser_found,
            low_confidence=low_confidence,
            partial=partial,
        )

        trace[field] = {
            "label": FIELD_LABELS[field],
            "status": status,
            "error_type": error_type,
            "value": value if parser_found else "",
            "matched_text": candidate_text if parser_found else "",
            "candidate_text": candidate_text if not parser_found else "",
            "source_type": origin_source_type if parser_found else "",
            "source_label": source_label(origin_source_type) if parser_found else "",
            "raw_present": raw_present,
            "parser_found": parser_found,
            "attempted_strategy": attempted_strategy_for_field(field),
            "failure_reason": failure_reason_for_field(field, candidate_text, status)
            if not parser_found
            else "",
        }

        if field in field_trace_overrides:
            trace[field].update(
                {
                    key: value
                    for key, value in field_trace_overrides[field].items()
                    if value not in (None, "")
                }
            )

    return trace


def slice_between(text, start_match, end_match=None):
    if not start_match:
        return ""

    end = end_match.start() if end_match else len(text or "")
    return trim_context((text or "")[start_match.start() : end], limit=1600)


def build_debug_blocks(text):
    text = text or ""
    ida_match = re.search(r"\b(?:passagem\s+de\s+ida|o\s+voo\s+de\s+ida|voo\s+de\s+ida|ida)\b", text, re.I)
    volta_match = re.search(r"\b(?:passagem\s+de\s+volta|o\s+voo\s+de\s+volta|voo\s+de\s+volta|volta)\b", text, re.I)

    outbound = slice_between(text, ida_match, volta_match if volta_match and ida_match and volta_match.start() > ida_match.start() else None)
    inbound = slice_between(text, volta_match)

    route_matches = get_route_header_matches(text)
    if not outbound and route_matches:
        end_match = route_matches[1] if len(route_matches) > 1 else None
        outbound = slice_between(text, route_matches[0], end_match)

    if not inbound and len(route_matches) > 1:
        inbound = slice_between(text, route_matches[1])

    summary = ""
    financial_summary = extract_miles_money_summary(text)
    if financial_summary:
        summary = financial_summary.get("matched", "")
    else:
        summary_match = re.search(r"\b(?:resumo|total|taxa|milhas|pontos)\b", text, re.I)
        summary = context_for_match(text, summary_match, radius=260) if summary_match else ""

    return {
        "summary": summary,
        "outbound": outbound,
        "return": inbound,
    }


def build_extraction_debug(
    raw_text_original,
    parsed_data,
    raw_texts=None,
    base_debug=None,
    airline_mode="",
):
    base_debug = base_debug or {}
    normalized_text = normalize_ocr_text(raw_text_original or "")
    ocr_confidence_summary = combine_ocr_confidence_summaries(raw_texts or [])
    source_types = source_types_from_raw_texts(raw_texts or [])
    source_type = (
        base_debug.get("source_type")
        or detect_travel_miles_source_type(normalized_text)
        or "unknown_miles"
    )
    regions = base_debug.get("regions") or collect_region_debug(raw_texts or [])

    return {
        "source_type": source_type,
        "source_types": source_types,
        "source_labels": [source_label(source_type) for source_type in source_types],
        "detected_layout": base_debug.get("detected_layout") or detected_layout_from_raw_texts(raw_texts or []),
        "regions": regions,
        "regional_strategy": base_debug.get("regional_strategy") or (
            "regional_ocr" if regions else "full_ocr"
        ),
        "confidence_score": estimate_confidence_score(parsed_data, ocr_confidence_summary, regions),
        "detected_airline": base_debug.get("detected_airline") or detect_airline(normalized_text),
        "manual_airline": base_debug.get("manual_airline") or airline_mode or "",
        "raw_text_original": raw_text_original or "",
        "normalized_text": normalized_text,
        "ocr_confidence_summary": ocr_confidence_summary,
        "blocks": build_debug_blocks(normalized_text),
        "field_trace": build_field_trace(
            normalized_text,
            parsed_data or {},
            ocr_confidence_summary,
            raw_texts=raw_texts or [],
        ),
        "parser_debug": base_debug,
    }
