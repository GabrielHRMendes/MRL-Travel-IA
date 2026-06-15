import re

from parsers.miles_quotes.common import (
    DEFAULT_CPM_BY_AIRLINE,
    complete_date,
    empty_emissoes_vip_data,
    extract_date_context,
    extract_date_fragment,
    extract_iata_codes,
    extract_miles_candidates,
    extract_miles_money_summaries,
    extract_miles,
    extract_miles_money_summary,
    extract_tax,
    extract_times_from_block,
    fill_segment_data,
    infer_trip_type,
    infer_city_from_airport,
    MONEY_RE,
    normalize_ocr_text,
    parse_money_amount,
    parse_stop_type,
    section_after_keywords,
)
from parsers.regional_text import MILES_REGION_ORDER, annotated_region_text, region_text


SMILES_FLIGHT_PAIR_RE = re.compile(
    r"\b(?P<origin>[A-Z]{3})\s*"
    r"(?P<departure_hour>[01]?\d|2[0-3])\s*[:hH]\s*(?P<departure_minute>[0-5]\d)"
    r"\s*(?:\+|->|=>|>|-|\u2192)\s*"
    r"(?P<destination>[A-Z]{3})\s*"
    r"(?P<arrival_hour>[01]?\d|2[0-3])\s*[:hH]\s*(?P<arrival_minute>[0-5]\d)\b",
    re.I,
)
OCR_TIME_TOKEN_RE = r"[0-9OSILl]{1,2}\s*[:hH]\s*[0-9OSILl]{2}"
SMILES_TOLERANT_FLIGHT_PAIR_RE = re.compile(
    rf"\b(?P<origin>[A-Z]{{3}})\s*(?P<departure>{OCR_TIME_TOKEN_RE})"
    rf"\s*(?:\+|->|=>|>|\-|\u2192)\s*"
    rf"(?P<destination>[A-Z]{{3}})\s*(?P<arrival>{OCR_TIME_TOKEN_RE})\b",
    re.I,
)


def split_smiles_blocks(text):
    matches = list(re.finditer(r"passagem\s+de\s+(ida|volta)", text or "", re.I))
    blocks = []

    for index, match in enumerate(matches):
        end = matches[index + 1].start() if index + 1 < len(matches) else len(text)
        stop_match = re.search(
            r"\b(?:taxas\s+da\s+viagem|resumo\s+do\s+pedido)\b",
            (text or "")[match.end() : end],
            re.I,
        )
        if stop_match:
            end = match.end() + stop_match.start()
        blocks.append((match.group(1).lower(), text[match.start() : end]))

    return blocks


def normalize_ocr_time_token(value):
    compact = re.sub(r"\s+", "", value or "").upper()
    compact = compact.replace("O", "0").replace("S", "5")
    compact = compact.replace("I", "1").replace("L", "1")
    match = re.fullmatch(r"(?P<hour>\d{1,2})[:H](?P<minute>\d{2})", compact)

    if not match:
        return ""

    hour = int(match.group("hour"))
    minute = int(match.group("minute"))

    if hour > 23 or minute > 59:
        return ""

    return f"{hour:02d}:{minute:02d}"


def pair_from_match(match, tolerant=False):
    origin_code = match.group("origin").upper()
    destination_code = match.group("destination").upper()

    if "GOL" in {origin_code, destination_code}:
        return {}

    if tolerant:
        departure_time = normalize_ocr_time_token(match.group("departure"))
        arrival_time = normalize_ocr_time_token(match.group("arrival"))
    else:
        departure_time = (
            f"{int(match.group('departure_hour')):02d}:"
            f"{int(match.group('departure_minute')):02d}"
        )
        arrival_time = (
            f"{int(match.group('arrival_hour')):02d}:"
            f"{int(match.group('arrival_minute')):02d}"
        )

    if not departure_time or not arrival_time:
        return {}

    return {
        "origin_code": origin_code,
        "destination_code": destination_code,
        "departure_time": departure_time,
        "arrival_time": arrival_time,
    }


def extract_smiles_flight_pair(block):
    for match in SMILES_FLIGHT_PAIR_RE.finditer(block or ""):
        pair = pair_from_match(match)
        if pair:
            return pair

    for match in SMILES_TOLERANT_FLIGHT_PAIR_RE.finditer(block or ""):
        pair = pair_from_match(match, tolerant=True)
        if pair:
            return pair

    return {}


def parse_smiles_segment(block, year_context=None):
    date_fragment = extract_date_fragment(block)
    pair = extract_smiles_flight_pair(block)

    if pair:
        return {
            "origin_city": infer_city_from_airport(pair["origin_code"]),
            "destination_city": infer_city_from_airport(pair["destination_code"]),
            "origin_code": pair["origin_code"],
            "destination_code": pair["destination_code"],
            "date": complete_date(date_fragment, year_context),
            "departure_time": pair["departure_time"],
            "arrival_time": pair["arrival_time"],
            "flight_type": parse_stop_type(block),
        }

    codes = extract_iata_codes(block)
    times = extract_times_from_block(block)

    if len(codes) < 2 or len(times) < 2:
        return {}

    return {
        "origin_city": infer_city_from_airport(codes[0]),
        "destination_city": infer_city_from_airport(codes[1]),
        "origin_code": codes[0],
        "destination_code": codes[1],
        "date": complete_date(date_fragment, year_context),
        "departure_time": times[0],
        "arrival_time": times[1],
        "flight_type": parse_stop_type(block),
    }


def parse_smiles_gol_blocks(text, year_context=None):
    data = {}
    segments_by_role = {}

    for role, block in split_smiles_blocks(text):
        segment = parse_smiles_segment(block, year_context)
        if segment:
            segments_by_role[role] = segment

    outbound = segments_by_role.get("ida")
    inbound = segments_by_role.get("volta")

    if outbound:
        data["origem"] = outbound.get("origin_city", "")
        data["destino"] = outbound.get("destination_city", "")
        data["cidade_destino"] = data["destino"]
        fill_segment_data(data, "ida", outbound)

    if inbound:
        fill_segment_data(data, "volta", inbound)

    return data, {
        "outbound_block_found": bool(outbound),
        "return_block_found": bool(inbound),
        "trip_type": "round_trip" if inbound else "one_way" if outbound else "",
    }


def extract_smiles_order_summary_financials(text):
    summary_block = section_after_keywords(
        text,
        ["resumo", "pedido"],
        window_size=2,
    )
    summaries = extract_miles_money_summaries(summary_block)

    if not summaries:
        return None

    summary = summaries[0]
    return {
        "miles": summary["miles"],
        "tax": summary["tax"],
        "matched": summary.get("matched", ""),
        "strategy": "order_summary",
        "strategy_note": "Resumo do pedido no bloco inferior.",
    }


def extract_smiles_taxas_viagem(text):
    tax_block = section_after_keywords(
        text,
        ["taxas", "viagem"],
        window_size=2,
    )
    if not tax_block:
        return 0

    summary_start = section_after_keywords(
        tax_block,
        ["resumo", "pedido"],
        window_size=2,
    )
    if summary_start:
        tax_block = tax_block[: len(tax_block) - len(summary_start)]

    values = [
        parse_money_amount(match.group("number"))
        for match in MONEY_RE.finditer(tax_block)
    ]
    positive = [value for value in values if value > 0]
    return max(positive) if positive else 0


def extract_smiles_segment_financial_sum(text):
    values = []
    matches = []

    for _role, block in split_smiles_blocks(text):
        candidates = extract_miles_candidates(block)
        if candidates:
            candidate = max(candidates, key=lambda item: item["value"])
            values.append(candidate["value"])
            matches.append(candidate.get("matched_text", ""))

    if len(values) >= 2:
        return {
            "miles": sum(values[:2]),
            "tax": extract_smiles_taxas_viagem(text) or extract_tax(text, "SMILES_GOL"),
            "matched": "; ".join(matches[:2]),
            "strategy": "segment_sum",
            "strategy_note": (
                "Fallback Smiles/GOL por soma dos trechos e Taxas da viagem; "
                "usado apenas sem Resumo do pedido."
            ),
        }

    return None


def extract_smiles_financials(text):
    order_summary = extract_smiles_order_summary_financials(text)
    if order_summary:
        return order_summary

    segment_sum = extract_smiles_segment_financial_sum(text)
    if segment_sum:
        return segment_sum

    summary = extract_miles_money_summary(text)
    if summary:
        return {
            "miles": summary["miles"],
            "tax": summary["tax"],
            "matched": summary.get("matched", ""),
            "strategy": "single_summary",
            "strategy_note": "Resumo Smiles/GOL unico identificado como fallback.",
        }

    return {
        "miles": extract_miles(text, "SMILES_GOL"),
        "tax": extract_tax(text, "SMILES_GOL"),
        "matched": "",
        "strategy": "legacy_fallback",
        "strategy_note": "Fallback Smiles/GOL por campos financeiros rotulados.",
    }


def financial_field_trace(financial):
    note = financial.get("strategy_note", "")
    matched = financial.get("matched", "")
    return {
        "milhas": {
            "matched_text": matched,
            "attempted_strategy": note,
        },
        "taxa": {
            "matched_text": matched,
            "attempted_strategy": note,
        },
    }


def parse_smiles_gol_quote(text, regions=None):
    regional_text = annotated_region_text(
        regions or {},
        order=MILES_REGION_ORDER["smiles_gol_miles"],
    )
    parser_text = "\n\n".join(part for part in [regional_text, text] if part)
    normalized_text = normalize_ocr_text(parser_text)
    year_context = extract_date_context(normalized_text)
    data = empty_emissoes_vip_data()
    data["companhia"] = "SMILES_GOL"
    data["cpm"] = DEFAULT_CPM_BY_AIRLINE["SMILES_GOL"]

    block_data, block_debug = parse_smiles_gol_blocks(normalized_text, year_context)
    data.update({key: value for key, value in block_data.items() if value})

    summary_region = region_text(regions or {}, ["order_summary_block"])
    financial_text = "\n\n".join(part for part in [normalized_text, summary_region] if part)
    financial = extract_smiles_financials(normalize_ocr_text(financial_text))
    data["milhas"] = financial["miles"]
    data["taxa"] = financial["tax"]
    data["trip_type"] = block_debug.get("trip_type", "") or infer_trip_type(data)

    data["_debug"] = {
        "source_type": "smiles_gol_miles",
        "summary_match": financial.get("matched", ""),
        "outbound_block_found": block_debug.get("outbound_block_found", False),
        "return_block_found": block_debug.get("return_block_found", False),
        "trip_type": data.get("trip_type", ""),
        "financial_strategy": financial.get("strategy", "fallback"),
        "regional_strategy": "regional_ocr" if regional_text else "full_ocr",
        "regions_used": [
            name
            for name in MILES_REGION_ORDER["smiles_gol_miles"]
            if region_text(regions or {}, [name])
        ],
        "field_trace_overrides": financial_field_trace(financial),
    }
    return data
