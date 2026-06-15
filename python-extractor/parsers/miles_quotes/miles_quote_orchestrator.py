from parsers.miles_quotes.azul_parser import parse_azul_miles_quote
from parsers.layout.miles_quote_semantic_builder import build_miles_quote_semantic_dom
from parsers.miles_quotes.common import (
    DEFAULT_CPM_BY_AIRLINE,
    empty_emissoes_vip_data,
    infer_trip_type,
    merge_present,
    normalize_airline_mode,
    score_data,
)
from parsers.miles_quotes.company_detector import detect_airline, detect_travel_miles_source_type
from parsers.miles_quotes.latam_parser import parse_latam_miles_quote
from parsers.miles_quotes.smiles_gol_parser import parse_smiles_gol_quote
from parsers.regional_text import combined_parser_text, merge_regions_from_items, region_debug_from_items


PARSERS = {
    "LATAM": parse_latam_miles_quote,
    "AZUL": parse_azul_miles_quote,
    "SMILES_GOL": parse_smiles_gol_quote,
}


def parse_by_airline(text, airline, regions=None):
    parser = PARSERS.get(airline)
    return parser(text, regions=regions) if parser else empty_emissoes_vip_data()


def choose_best_parser(text, regions=None):
    candidates = [parse_by_airline(text, airline, regions=regions) for airline in PARSERS]
    return max(candidates, key=score_data)


def parse_emissoes_vip_multisource(raw_texts, message="", airline_mode=""):
    combined_text = combined_parser_text(raw_texts, message=message)
    regions = merge_regions_from_items(raw_texts)
    manual_airline = normalize_airline_mode(airline_mode)
    detected_airline = detect_airline(combined_text)
    airline = manual_airline or detected_airline
    parsed = (
        parse_by_airline(combined_text, airline, regions=regions)
        if airline
        else choose_best_parser(combined_text, regions=regions)
    )

    data = empty_emissoes_vip_data()
    merge_present(data, parsed)

    if not data["companhia"]:
        data["companhia"] = airline

    if data["companhia"] and not data["cpm"]:
        data["cpm"] = DEFAULT_CPM_BY_AIRLINE.get(data["companhia"], 0)

    if not data.get("trip_type"):
        data["trip_type"] = infer_trip_type(data)

    debug = parsed.get("_debug", {})
    debug["detected_airline"] = detected_airline
    debug["manual_airline"] = manual_airline
    debug["detected_layout"] = next(
        (
            item.get("layout")
            for item in raw_texts or []
            if isinstance(item, dict) and item.get("layout")
        ),
        debug.get("source_type", ""),
    )
    debug["regions"] = region_debug_from_items(raw_texts)
    debug["semanticDom"] = build_miles_quote_semantic_dom(
        combined_text,
        regions=regions,
        airline_mode=airline,
    ).to_dict()
    data["_debug"] = debug

    return data


def parse_company_miles_quote(text, airline_mode=""):
    source_type = detect_travel_miles_source_type(text)
    return parse_emissoes_vip_multisource(
        [{"filename": "texto", "raw_text": text, "source_type": source_type}],
        airline_mode=airline_mode,
    )
