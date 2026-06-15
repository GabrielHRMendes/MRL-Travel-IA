import re

from .normalizers import (
    compare_text,
    extract_dates_pt_br,
    extract_times,
    normalize_airline,
    normalize_money,
    normalize_ocr_text,
    normalize_stops,
    normalized_lines,
)
from .ocr_tokens import normalize_ocr_tokens
from .semantic_dom import SemanticBlock, SemanticLayoutDom


def extract_points(value):
    candidates = []
    for match in re.finditer(r"\b(\d{1,3}(?:[.\s]\d{3})+|\d{4,7})\s*(?:pontos?|milhas?)\b", value or "", re.I):
        candidates.append(int(re.sub(r"\D", "", match.group(1))))
    return candidates


def split_leg_lines(lines, outbound_label, return_label):
    outbound_index = next((i for i, line in enumerate(lines) if outbound_label in compare_text(line)), -1)
    return_index = next((i for i, line in enumerate(lines) if return_label in compare_text(line)), -1)
    if outbound_index < 0 and return_index < 0:
        return [], []
    if outbound_index < 0:
        outbound_index = 0
    outbound = lines[outbound_index:return_index] if return_index > outbound_index else lines[outbound_index:]
    inbound = lines[return_index:] if return_index >= 0 else []
    return outbound, inbound


def leg_fields(lines):
    text = "\n".join(lines)
    codes = [code for code in re.findall(r"\b[A-Z]{3}\b", text) if code not in {"CPF", "VIP"}]
    times = extract_times(text)
    dates = extract_dates_pt_br(text)
    points = extract_points(text)
    return {
        "date": dates[0] if dates else "",
        "airline": normalize_airline(text),
        "origin": codes[0] if len(codes) >= 1 else "",
        "originTime": times[0] if len(times) >= 1 else "",
        "destination": codes[1] if len(codes) >= 2 else "",
        "destinationTime": times[1] if len(times) >= 2 else "",
        "stops": next((normalize_stops(line) for line in lines if normalize_stops(line)), ""),
        "points": min(points) if points else "",
    }


def source_type_from_text(text):
    airline = normalize_airline(text)
    if airline == "Azul":
        return "miles_quote_azul"
    if airline == "LATAM":
        return "miles_quote_latam"
    if airline == "GOL":
        return "miles_quote_smiles_gol"
    return "miles_quote"


def build_miles_quote_semantic_dom(raw_text, tokens=None, regions=None, airline_mode=""):
    tokens = normalize_ocr_tokens(tokens)
    text = raw_text or "\n".join(str(value or "") for value in (regions or {}).values())
    normalized_text = normalize_ocr_text(text)
    lines = normalized_lines(normalized_text)
    blocks = []
    normalized_joined = compare_text(normalized_text)
    source_type = source_type_from_text(" ".join([airline_mode or "", normalized_text]))

    summary_lines = []
    for line in lines[:12]:
        normalized = compare_text(line)
        if any(keyword in normalized for keyword in ["pontos", "milhas", "taxa", "saldo", "resumo", "total"]):
            summary_lines.append(line)
    summary_text = "\n".join(summary_lines)
    points = extract_points(summary_text)
    cash_values = [normalize_money(match.group(0)) for match in re.finditer(r"(?:r\s*\$|rs)\s*[\d.,]+", summary_text, re.I)]
    cash_values = [value for value in cash_values if value is not None]
    if summary_lines:
        blocks.append(
            SemanticBlock(
                role="summary_block",
                text=summary_text,
                fields={
                    "airline": normalize_airline(normalized_text),
                    "points": min(points) if points else "",
                    "taxes": cash_values[-1] if cash_values else "",
                    "tripType": "round_trip" if ("volta" in normalized_joined and "ida" in normalized_joined) else "one_way",
                },
                evidence={"points": points, "cashValues": cash_values},
                confidence=0.82,
                tokens=tokens,
            )
        )

    outbound_lines, return_lines = split_leg_lines(lines, "passagem de ida", "passagem de volta")
    if not outbound_lines and not return_lines:
        outbound_lines, return_lines = split_leg_lines(lines, "ida", "volta")

    if outbound_lines or return_lines:
        children = []
        if outbound_lines:
            children.append(
                SemanticBlock(
                    role="outbound_flight_block",
                    text="\n".join(outbound_lines),
                    fields=leg_fields(outbound_lines),
                    confidence=0.82,
                )
            )
        if return_lines:
            children.append(
                SemanticBlock(
                    role="return_flight_block",
                    text="\n".join(return_lines),
                    fields=leg_fields(return_lines),
                    confidence=0.82,
                )
            )
        blocks.append(
            SemanticBlock(
                role="flight_block",
                text="\n".join(outbound_lines + return_lines),
                children=children,
                confidence=0.82,
            )
        )

    passenger_line = next((line for line in lines if re.search(r"\b(?:viajante|passageiro)s?\b", compare_text(line))), "")
    if passenger_line:
        match = re.search(r"\b(\d+)\s*(?:viajante|passageiro)s?\b", compare_text(passenger_line))
        passengers = int(match.group(1)) if match else 0
        blocks.append(
            SemanticBlock(
                role="passenger_block",
                text=passenger_line,
                fields={"passengersCount": passengers or ""},
                confidence=0.65,
            )
        )

    return SemanticLayoutDom(
        source_type=source_type,
        blocks=blocks,
        enabled=bool(blocks),
        raw_text=text,
        normalized_text=normalized_text,
        confidence={block.role: block.confidence for block in blocks},
    )


def build_azul_miles_semantic_dom(raw_text, tokens=None, regions=None):
    return build_miles_quote_semantic_dom(raw_text, tokens=tokens, regions=regions, airline_mode="Azul")


def build_latam_miles_semantic_dom(raw_text, tokens=None, regions=None):
    return build_miles_quote_semantic_dom(raw_text, tokens=tokens, regions=regions, airline_mode="LATAM")


def build_smiles_gol_miles_semantic_dom(raw_text, tokens=None, regions=None):
    return build_miles_quote_semantic_dom(raw_text, tokens=tokens, regions=regions, airline_mode="GOL")
