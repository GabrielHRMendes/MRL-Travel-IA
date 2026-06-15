import re

from parsers.miles_quotes.common import (
    DEFAULT_CPM_BY_AIRLINE,
    complete_date,
    empty_emissoes_vip_data,
    extract_city_airport_pairs,
    extract_date_context,
    extract_date_fragment,
    extract_miles_money_summaries,
    extract_iata_codes,
    extract_miles,
    extract_miles_money_summary,
    extract_tax,
    extract_time_airport_pairs,
    extract_times_from_block,
    fill_segment_data,
    infer_trip_type,
    normalize_ocr_text,
    section_after_keywords,
    parse_stop_type,
    city_from_airport_label,
)
from parsers.regional_text import MILES_REGION_ORDER, annotated_region_text, region_text


def find_first_pattern(text, patterns):
    for pattern in patterns:
        match = re.search(pattern, text or "", re.I)
        if match:
            return match

    return None


def extract_latam_header_dates(text, year_context=None):
    dates = {}
    ida_match = re.search(r"\bida\b[^\n]{0,90}?(\d{1,2}\s+de\s+[\w.]+)", text or "", re.I)
    volta_match = re.search(r"\bvolta\b[^\n]{0,90}?(\d{1,2}\s+de\s+[\w.]+)", text or "", re.I)

    if ida_match:
        dates["ida"] = complete_date(ida_match.group(1), year_context)

    if volta_match:
        dates["volta"] = complete_date(volta_match.group(1), year_context)

    return dates


def parse_latam_segment_block(block, year_context, fallback_origin="", fallback_destination=""):
    pairs = extract_time_airport_pairs(block)
    times = extract_times_from_block(block)
    codes = extract_iata_codes(block)
    date_fragment = extract_date_fragment(block)
    segment = {
        "date": complete_date(date_fragment, year_context) if date_fragment else "",
        "origin_code": fallback_origin,
        "destination_code": fallback_destination,
        "departure_time": "",
        "arrival_time": "",
        "flight_type": parse_stop_type(block),
    }

    if len(pairs) >= 1:
        segment["departure_time"] = pairs[0]["time"]
        segment["origin_code"] = pairs[0]["code"]
    elif len(times) >= 1:
        segment["departure_time"] = times[0]

    if len(pairs) >= 2:
        segment["arrival_time"] = pairs[1]["time"]
        segment["destination_code"] = pairs[1]["code"]
    elif len(times) >= 2:
        segment["arrival_time"] = times[1]

    if not segment["origin_code"] and codes:
        segment["origin_code"] = codes[0]

    if not segment["destination_code"] and len(codes) >= 2:
        segment["destination_code"] = codes[1]

    return segment


def parse_itinerary_blocks(text, year_context=None):
    ida_match = find_first_pattern(text, [r"\bo\s+voo\s+de\s+ida\b", r"\bvoo\s+de\s+ida\b"])
    volta_match = find_first_pattern(text, [r"\bo\s+voo\s+de\s+volta\b", r"\bvoo\s+de\s+volta\b"])
    city_airports = extract_city_airport_pairs(text)

    if not ida_match and not volta_match and len(city_airports) < 2:
        return {}, {"outbound_block_found": False, "return_block_found": False}

    data = {}
    origin_pair = city_airports[0] if len(city_airports) >= 1 else {}
    destination_pair = city_airports[1] if len(city_airports) >= 2 else {}
    ida_block = ""
    volta_block = ""

    if ida_match and volta_match and ida_match.start() < volta_match.start():
        ida_block = text[ida_match.start() : volta_match.start()]
        volta_block = text[volta_match.start() :]
    elif ida_match:
        ida_block = text[ida_match.start() :]
    elif volta_match:
        volta_block = text[volta_match.start() :]

    header_dates = extract_latam_header_dates(text, year_context)

    if origin_pair:
        data["origem"] = origin_pair.get("city", "")
    if destination_pair:
        data["destino"] = destination_pair.get("city", "")
        data["cidade_destino"] = destination_pair.get("city", "")

    if ida_block:
        outbound = parse_latam_segment_block(
            ida_block,
            year_context,
            fallback_origin=origin_pair.get("code", ""),
            fallback_destination=destination_pair.get("code", ""),
        )
        if not outbound["date"]:
            outbound["date"] = header_dates.get("ida", "")
        fill_segment_data(data, "ida", outbound)
    elif origin_pair and destination_pair:
        data["aeroporto_origem_ida"] = origin_pair.get("code", "")
        data["aeroporto_destino_ida"] = destination_pair.get("code", "")
        data["data_ida"] = header_dates.get("ida", "")

    if volta_block:
        inbound = parse_latam_segment_block(
            volta_block,
            year_context,
            fallback_origin=destination_pair.get("code", ""),
            fallback_destination=origin_pair.get("code", ""),
        )
        if not inbound["date"]:
            inbound["date"] = header_dates.get("volta", "")
        fill_segment_data(data, "volta", inbound)
    elif origin_pair and destination_pair:
        data["aeroporto_origem_volta"] = destination_pair.get("code", "")
        data["aeroporto_destino_volta"] = origin_pair.get("code", "")
        data["data_volta"] = header_dates.get("volta", "")

    return data, {
        "outbound_block_found": bool(ida_block or origin_pair),
        "return_block_found": bool(volta_block or destination_pair),
    }


def parse_route_card_blocks(text, year_context=None):
    data = {}
    line_starts = []
    cursor = 0
    lines = (text or "").splitlines()

    for line in lines:
        line_starts.append(cursor)
        cursor += len(line) + 1

    route_matches = []
    for index, line in enumerate(lines):
        route_match = re.search(
            r"^(?P<origin>[^()\n]{2,70}?)\s+a\s+(?P<destination>[^()\n]{2,70}?)(?=\s+(?:seg|ter|qua|qui|sex|sab|dom|\.|,|\d))",
            line,
            re.I,
        )

        if route_match:
            route_matches.append((index, route_match, extract_date_fragment(line)))

    if not route_matches:
        return {}, {"outbound_block_found": False, "return_block_found": False}

    segments = []
    for item_index, (line_index, route_match, date_fragment) in enumerate(route_matches):
        start = line_starts[line_index]
        next_line_index = (
            route_matches[item_index + 1][0]
            if item_index + 1 < len(route_matches)
            else len(lines)
        )
        end = line_starts[next_line_index] if next_line_index < len(line_starts) else len(text)
        block = text[start:end]
        segment = parse_latam_segment_block(block, year_context)
        if date_fragment:
            segment["date"] = complete_date(date_fragment, year_context)
        segment["origin_city"] = city_from_airport_label(route_match.group("origin"))
        segment["destination_city"] = city_from_airport_label(route_match.group("destination"))
        segments.append(segment)

    if segments:
        data["origem"] = segments[0].get("origin_city", "")
        data["destino"] = segments[0].get("destination_city", "")
        data["cidade_destino"] = data["destino"]
        fill_segment_data(data, "ida", segments[0])

    if len(segments) >= 2:
        fill_segment_data(data, "volta", segments[1])

    return data, {
        "outbound_block_found": bool(segments),
        "return_block_found": len(segments) >= 2,
    }


def parse_latam_blocks(text, year_context=None):
    itinerary_data, itinerary_debug = parse_itinerary_blocks(text, year_context)
    if itinerary_data and (
        itinerary_data.get("horario_ida_saida") or itinerary_data.get("aeroporto_origem_ida")
    ):
        return itinerary_data, itinerary_debug

    card_data, card_debug = parse_route_card_blocks(text, year_context)
    if card_data:
        return card_data, card_debug

    return itinerary_data, itinerary_debug


def extract_latam_footer_financial_summary(text):
    footer = section_after_keywords(
        text,
        ["selecione", "opcao", "preferir", "pagar", "passagem"],
        window_size=4,
    )
    summaries = extract_miles_money_summaries(footer)

    if not summaries:
        return None

    summary = summaries[0]
    return {
        "miles": summary["miles"],
        "tax": summary["tax"],
        "matched": summary.get("matched", ""),
        "strategy": "payment_footer_summary",
        "strategy_note": "Total consolidado no rodape apos 'Selecione a opcao...'.",
    }


def extract_latam_segment_financial_sum(text):
    summaries = extract_miles_money_summaries(text)
    if len(summaries) > 2:
        summary = summaries[-1]
        return {
            "miles": summary["miles"],
            "tax": summary["tax"],
            "matched": summary.get("matched", ""),
            "strategy": "last_consolidated_summary",
            "strategy_note": (
                "Ultimo resumo financeiro LATAM usado como total consolidado; "
                "valores parciais dos trechos ignorados."
            ),
        }

    if len(summaries) < 2:
        return None

    values = summaries[:2]
    matched = "; ".join(summary.get("matched", "") for summary in values)
    return {
        "miles": sum(summary["miles"] for summary in values),
        "tax": round(sum(summary["tax"] for summary in values), 2),
        "matched": matched,
        "strategy": "segment_sum",
        "strategy_note": "Fallback LATAM por soma dos trechos; usado apenas sem total consolidado no rodape.",
    }


def extract_latam_financials(text):
    footer_summary = extract_latam_footer_financial_summary(text)
    if footer_summary:
        return footer_summary

    segment_sum = extract_latam_segment_financial_sum(text)
    if segment_sum:
        return segment_sum

    summary = extract_miles_money_summary(text)
    if summary:
        return {
            "miles": summary["miles"],
            "tax": summary["tax"],
            "matched": summary.get("matched", ""),
            "strategy": "single_summary",
            "strategy_note": "Resumo LATAM unico identificado como fallback.",
        }

    return {
        "miles": extract_miles(text, "LATAM"),
        "tax": extract_tax(text, "LATAM"),
        "matched": "",
        "strategy": "legacy_fallback",
        "strategy_note": "Fallback LATAM por campos rotulados quando nao ha resumo consolidado.",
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


def parse_latam_miles_quote(text, regions=None):
    regional_text = annotated_region_text(
        regions or {},
        order=MILES_REGION_ORDER["latam_miles"],
    )
    parser_text = "\n\n".join(part for part in [regional_text, text] if part)
    normalized_text = normalize_ocr_text(parser_text)
    year_context = extract_date_context(normalized_text)
    data = empty_emissoes_vip_data()
    data["companhia"] = "LATAM"
    data["cpm"] = DEFAULT_CPM_BY_AIRLINE["LATAM"]

    block_data, block_debug = parse_latam_blocks(normalized_text, year_context)
    data.update({key: value for key, value in block_data.items() if value})

    footer_region = region_text(regions or {}, ["footer_total_summary"])
    financial_text = "\n\n".join(part for part in [normalized_text, footer_region] if part)
    financial = extract_latam_financials(normalize_ocr_text(financial_text))
    data["milhas"] = financial["miles"]
    data["taxa"] = financial["tax"]
    data["trip_type"] = infer_trip_type(data)

    data["_debug"] = {
        "source_type": "latam_miles",
        "summary_match": financial.get("matched", ""),
        "outbound_block_found": block_debug.get("outbound_block_found", False),
        "return_block_found": block_debug.get("return_block_found", False),
        "trip_type": data.get("trip_type", ""),
        "financial_strategy": financial.get("strategy", "fallback"),
        "regional_strategy": "regional_ocr" if regional_text else "full_ocr",
        "regions_used": [
            name
            for name in MILES_REGION_ORDER["latam_miles"]
            if region_text(regions or {}, [name])
        ],
        "field_trace_overrides": financial_field_trace(financial),
    }
    return data
