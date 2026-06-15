import re

from parsers.miles_quotes.common import (
    DEFAULT_CPM_BY_AIRLINE,
    city_from_airport_label,
    complete_date,
    empty_emissoes_vip_data,
    extract_azul_summary_miles,
    extract_date_context,
    extract_date_fragment,
    extract_miles_money_summary,
    extract_miles_candidates,
    extract_plus_money,
    extract_tax,
    extract_time_airport_pairs,
    extract_times_from_block,
    split_flight_sections,
    fill_segment_data,
    first_route_header_index,
    get_route_header_matches,
    infer_trip_type,
    is_ignored_miles_context,
    normalize_ocr_text,
    normalize_for_compare,
    normalize_spaces,
    parse_money_amount,
    parse_stop_type,
    MONEY_RE,
)
from parsers.regional_text import MILES_REGION_ORDER, annotated_region_text, region_text


def first_azul_summary_boundary(text):
    boundaries = []
    route_index = first_route_header_index(text)

    if route_index < len(text or ""):
        boundaries.append(route_index)

    for pattern in [
        r"\bpassagem\s+de\s+ida\b",
        r"\bpassagem\s+de\s+volta\b",
        r"\bvoo\s+\d+\b",
        r"\([A-Z]{3}\)\s*(?:=|>|->|\u2192)",
    ]:
        match = re.search(pattern, text or "", re.I)
        if match:
            boundaries.append(match.start())

    return min(boundaries) if boundaries else min(len(text or ""), 900)


def extract_azul_top_financial_summary(text):
    top_text = (text or "")[: first_azul_summary_boundary(text)]
    summary = extract_miles_money_summary(top_text)

    if not summary:
        candidates = [
            candidate
            for candidate in extract_miles_candidates(top_text)
            if not is_ignored_miles_context(
                candidate.get("line_context") or candidate.get("context", "")
            )
        ]

        if not candidates:
            return None

        tax = extract_azul_top_tax(top_text)
        candidate = select_azul_top_summary_candidate(top_text, candidates)

        return {
            "miles": candidate["value"],
            "tax": tax,
            "matched": candidate.get("matched_text")
            or normalize_spaces(candidate.get("line_context", "")),
        }

    return {
        "miles": summary["miles"],
        "tax": summary["tax"],
        "matched": summary.get("matched", ""),
    }


def extract_azul_top_tax(top_text):
    plus_value = extract_plus_money(top_text)
    if plus_value > 0:
        return plus_value

    values = []
    for match in MONEY_RE.finditer(top_text or ""):
        line_start = (top_text or "").rfind("\n", 0, match.start()) + 1
        line_end = (top_text or "").find("\n", match.end())
        if line_end == -1:
            line_end = len(top_text or "")
        line_context = (top_text or "")[line_start:line_end]
        if is_ignored_miles_context(line_context):
            continue

        value = parse_money_amount(match.group("number"))
        if value > 0:
            values.append(value)

    return min(values) if values else 0


def select_azul_top_summary_candidate(top_text, candidates):
    def candidate_score(candidate):
        before = top_text[max(0, candidate["start"] - 130) : candidate["start"]]
        after = top_text[candidate["end"] : min(len(top_text), candidate["end"] + 180)]
        folded_context = normalize_for_compare(
            f"{before} {candidate.get('line_context', '')} {after}"
        )
        score = 0

        if re.search(r"\b(?:total|otal)\b", folded_context):
            score += 8
        if re.search(r"\b(?:viajante|viajantes|visjanto|visjante)\b", folded_context):
            score += 6
        if re.search(r"\b(?:r|rs|brl)\s*\d", folded_context):
            score += 4
        if candidate["start"] < 450:
            score += 3

        return score, -candidate["start"], candidate["value"]

    return max(candidates, key=candidate_score)


def make_segment_from_route_match(match, block, year_context):
    pairs = extract_time_airport_pairs(block)
    times = extract_times_from_block(block)
    departure_time = pairs[0]["time"] if len(pairs) >= 1 else (times[0] if len(times) >= 1 else "")
    arrival_time = pairs[1]["time"] if len(pairs) >= 2 else (times[1] if len(times) >= 2 else "")

    return {
        "origin_city": city_from_airport_label(match.group("origin_city")),
        "destination_city": city_from_airport_label(match.group("destination_city")),
        "origin_code": match.group("origin_code").upper(),
        "destination_code": match.group("destination_code").upper(),
        "date": complete_date(match.group("date") or extract_date_fragment(block), year_context),
        "departure_time": departure_time,
        "arrival_time": arrival_time,
        "flight_type": parse_stop_type(block),
    }


def parse_azul_blocks(text, year_context=None):
    data = {}
    matches = get_route_header_matches(text)

    if not matches:
        return data, {"outbound_block_found": False, "return_block_found": False}

    segments = []
    for index, match in enumerate(matches):
        block_end = matches[index + 1].start() if index + 1 < len(matches) else len(text)
        block = text[match.start() : block_end]
        segments.append(make_segment_from_route_match(match, block, year_context))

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


def format_miles_value(value):
    return f"{int(value):,}".replace(",", ".")


def extract_azul_segment_miles_details(text):
    section_values = []
    section_matches = []
    route_matches = get_route_header_matches(text)

    if route_matches:
        for index, match in enumerate(route_matches[:2]):
            block_end = (
                route_matches[index + 1].start()
                if index + 1 < len(route_matches)
                else len(text)
            )
            block = text[match.start() : block_end]
            candidates = extract_miles_candidates(block)
            if candidates:
                candidate = max(candidates, key=lambda item: item["value"])
                section_values.append(candidate["value"])
                section_matches.append(candidate.get("matched_text", ""))
    else:
        for _role, section in split_flight_sections(text):
            candidates = extract_miles_candidates(section)
            if candidates:
                candidate = max(candidates, key=lambda item: item["value"])
                section_values.append(candidate["value"])
                section_matches.append(candidate.get("matched_text", ""))

    if len(section_values) >= 2:
        values = section_values[:2]
        return {
            "miles": sum(values),
            "values": values,
            "expression": " + ".join(format_miles_value(value) for value in values),
            "matched": "; ".join(section_matches[:2]),
        }

    return {
        "miles": 0,
        "values": section_values,
        "expression": "",
        "matched": "; ".join(section_matches),
    }


def extract_azul_segment_miles_sum(text):
    return extract_azul_segment_miles_details(text)["miles"]


def extract_azul_financials(text):
    candidates = extract_miles_candidates(text)
    top_summary = extract_azul_top_financial_summary(text)
    top_text = text[: first_azul_summary_boundary(text)]
    top_miles = (
        top_summary["miles"] if top_summary else extract_azul_summary_miles(text, candidates)
    )
    top_tax = (top_summary or {}).get("tax") or extract_azul_top_tax(top_text)
    segment_details = extract_azul_segment_miles_details(text)
    segment_miles = segment_details["miles"]
    segment_confirmation = (
        f"Confirmacao por soma dos trechos: {segment_details['expression']}"
        if segment_details.get("expression")
        else ""
    )
    mismatch = bool(top_miles and segment_miles and top_miles != segment_miles)

    if top_summary:
        strategy_note = "Resumo superior Azul. saldo Fidelidade ignorado."
        if segment_miles == top_summary["miles"] and segment_confirmation:
            strategy_note = f"{strategy_note} {segment_confirmation}."
        elif mismatch:
            strategy_note = (
                f"{strategy_note} candidate_mismatch_between_summary_and_legs: "
                f"{format_miles_value(top_summary['miles'])} vs {segment_details['expression']}."
            )

        return {
            "miles": top_summary["miles"],
            "tax": top_summary["tax"] or extract_tax(text, "AZUL"),
            "strategy": "top_financial_summary",
            "summary_match": top_summary.get("matched", ""),
            "field_trace_overrides": {
                "milhas": {
                    "matched_text": top_summary.get("matched", ""),
                    "attempted_strategy": strategy_note,
                },
                "taxa": {
                    "matched_text": top_summary.get("matched", ""),
                    "attempted_strategy": strategy_note,
                },
            },
            "segment_confirmation": segment_confirmation,
            "mismatch": "candidate_mismatch_between_summary_and_legs"
            if mismatch
            else "",
        }

    if top_miles or top_tax:
        matched_candidate = next(
            (
                candidate
                for candidate in candidates
                if candidate.get("value") == top_miles
                and candidate.get("start", len(text)) < first_azul_summary_boundary(text)
            ),
            None,
        )
        strategy_note = "Resumo superior Azul. saldo Fidelidade ignorado."
        if top_miles and segment_miles == top_miles and segment_confirmation:
            strategy_note = f"{strategy_note} {segment_confirmation}."
        elif mismatch:
            strategy_note = (
                f"{strategy_note} candidate_mismatch_between_summary_and_legs: "
                f"{format_miles_value(top_miles)} vs {segment_details['expression']}."
            )

        return {
            "miles": top_miles or segment_miles,
            "tax": top_tax or extract_tax(text, "AZUL"),
            "strategy": "top_summary" if top_miles else "top_tax_segment_sum",
            "summary_match": (matched_candidate or {}).get("matched_text", ""),
            "field_trace_overrides": {
                "milhas": {
                    "matched_text": (matched_candidate or {}).get("matched_text", ""),
                    "attempted_strategy": strategy_note,
                },
                "taxa": {
                    "matched_text": normalize_spaces(top_text),
                    "attempted_strategy": strategy_note,
                },
            }
            if top_miles
            else {
                "taxa": {
                    "matched_text": normalize_spaces(top_text),
                    "attempted_strategy": strategy_note,
                },
            },
            "segment_confirmation": segment_confirmation,
            "mismatch": "candidate_mismatch_between_summary_and_legs"
            if mismatch
            else "",
        }

    return {
        "miles": segment_miles,
        "tax": extract_tax(text, "AZUL"),
        "strategy": "segment_sum" if segment_miles else "fallback_blank",
        "summary_match": segment_details.get("matched", ""),
        "field_trace_overrides": {
            "milhas": {
                "matched_text": segment_details.get("matched", ""),
                "attempted_strategy": (
                    "Fallback por soma segura dos trechos Azul. "
                    f"{segment_confirmation}."
                    if segment_confirmation
                    else "Fallback por soma dos trechos Azul sem total superior seguro."
                ),
            },
            "taxa": {
                "matched_text": segment_details.get("matched", ""),
                "attempted_strategy": (
                    "Fallback por soma segura dos trechos Azul; taxa extraida do contexto financeiro."
                ),
            },
        }
        if segment_miles
        else {},
        "segment_confirmation": segment_confirmation,
        "mismatch": "",
    }


def parse_azul_miles_quote(text, regions=None):
    regional_text = annotated_region_text(
        regions or {},
        order=MILES_REGION_ORDER["azul_miles"],
    )
    parser_text = "\n\n".join(part for part in [regional_text, text] if part)
    normalized_text = normalize_ocr_text(parser_text)
    year_context = extract_date_context(normalized_text)
    data = empty_emissoes_vip_data()
    data["companhia"] = "AZUL"
    data["cpm"] = DEFAULT_CPM_BY_AIRLINE["AZUL"]

    block_data, block_debug = parse_azul_blocks(normalized_text, year_context)
    data.update({key: value for key, value in block_data.items() if value})

    financial_region = region_text(regions or {}, ["financial_summary_top_right"])
    financial = extract_azul_financials(
        normalize_ocr_text("\n\n".join(part for part in [financial_region, normalized_text] if part))
    )
    data["milhas"] = financial["miles"]
    data["taxa"] = financial["tax"]
    data["trip_type"] = infer_trip_type(data)

    data["_debug"] = {
        "source_type": "azul_miles",
        "summary_match": financial.get("summary_match", ""),
        "outbound_block_found": block_debug.get("outbound_block_found", False),
        "return_block_found": block_debug.get("return_block_found", False),
        "trip_type": data.get("trip_type", ""),
        "financial_strategy": financial.get("strategy", "fallback"),
        "regional_strategy": "regional_ocr" if regional_text else "full_ocr",
        "regions_used": [
            name
            for name in MILES_REGION_ORDER["azul_miles"]
            if region_text(regions or {}, [name])
        ],
        "field_trace_overrides": financial.get("field_trace_overrides", {}),
        "segment_confirmation": financial.get("segment_confirmation", ""),
        "financial_warning": financial.get("mismatch", ""),
    }
    return data
