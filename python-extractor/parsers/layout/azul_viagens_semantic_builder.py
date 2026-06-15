import re

from utils.text import normalize_spaces

from .normalizers import (
    compare_text,
    extract_dates_pt_br,
    extract_times,
    normalize_airline,
    normalize_money,
    normalize_ocr_text,
    normalize_passenger_label,
    normalize_stops,
    normalized_lines,
)
from .ocr_tokens import normalize_ocr_tokens
from .semantic_dom import SemanticBlock, SemanticLayoutDom


def count_numbered(lines, label):
    pattern = re.compile(rf"\b{label}\s+\d+\b", re.I)
    return sum(1 for line in lines if pattern.search(compare_text(line)))


def first_money_after(lines, anchor):
    normalized_anchor = compare_text(anchor)
    for index, line in enumerate(lines):
        if normalized_anchor not in compare_text(line):
            continue
        for candidate in lines[index:index + 4]:
            value = normalize_money(candidate)
            if value is not None:
                return value, candidate
    return None, ""


def is_pre_coupon_layout(lines):
    text = "\n".join(compare_text(line) for line in lines)
    required = [
        "voo hotel",
        "data de entrada",
        "data de saida",
        "encargos",
        "taxa de embarque",
        "preco total da reserva",
    ]
    blocked = [
        "preco de reserva com codigos promocionais",
        "codigos promocionais aplicada",
        "codigos promocionais aplicados",
    ]
    return all(signal in text for signal in required) and not any(signal in text for signal in blocked)


def money_from_labeled_line(lines, predicate):
    money_re = re.compile(
        r"(?i)(?:R\s*\$|R\$|RS)\s*-?\s*(?:\d{1,3}(?:[.\s]\d{3})+|\d+)(?:,\d{2}|\.\d{2})"
    )
    for index, line in enumerate(lines):
        if not predicate(compare_text(line)):
            continue
        window = " ".join(lines[index:index + 3])
        match = money_re.search(window)
        if match:
            value = normalize_money(match.group(0))
            if value is not None:
                return value, window
    return None, ""


def pre_coupon_flight_from_line(line):
    match = re.search(
        r"\b([A-Z]{3})\s+(\d{1,2}:\d{2})\s*[-–—]\s*"
        r"([A-Z]{3})\s+(\d{1,2}:\d{2})\s+"
        r"(\d{2}/\d{2}/\d{4})\s*[-–—]\s*(\d{2}/\d{2}/\d{4})\b",
        line,
        re.I,
    )
    if not match:
        return None
    return {
        "date": match.group(5),
        "airline": "Azul",
        "origin": match.group(1).upper(),
        "originTime": match.group(2),
        "departureTime": match.group(2),
        "destination": match.group(3).upper(),
        "destinationTime": match.group(4),
        "arrivalTime": match.group(4),
        "stops": "DIRETO",
    }


def normalize_pre_coupon_meal(value):
    normalized = compare_text(value)
    if "cafe da manha" in normalized:
        return "Café da manhã"
    if "all inclusive" in normalized:
        return "All inclusive"
    return normalize_spaces(value or "")


def pre_coupon_lodging_from_lines(lines):
    for line in lines:
        if "voo" in compare_text(line) and "hotel" in compare_text(line):
            continue
        match = re.match(
            r"^\W*(?P<hotel>.+?)\s+(?P<checkin>\d{2}/\d{2}/\d{4})\s*[-–—]\s*"
            r"(?P<checkout>\d{2}/\d{2}/\d{4})(?P<meal>.*)$",
            line,
            re.I,
        )
        if not match or "hotel" not in compare_text(match.group("hotel")):
            continue
        checkin = match.group("checkin")
        checkout = match.group("checkout")
        return {
            "hotel": normalize_spaces(match.group("hotel")),
            "period": f"{checkin} a {checkout}",
            "checkInDate": checkin,
            "checkOutDate": checkout,
            "mealPlan": normalize_pre_coupon_meal(match.group("meal")),
        }, line
    return {}, ""


def pre_coupon_passengers_from_text(text):
    normalized = compare_text(text)
    patterns = {
        "adults": r"\b(\d+)\s+adulto(?:s)?\b|\b(\d+)\s+adulto\s*s\b",
        "children": r"\b(\d+)\s+criancas?\b|\b(\d+)\s+crianca\s*s\b",
        "infants": r"\b(\d+)\s+bebes?\b|\b(\d+)\s+bebe\s*s\b",
    }
    counts = {"adults": 0, "children": 0, "infants": 0}
    for key, pattern in patterns.items():
        match = re.search(pattern, normalized, re.I)
        if match:
            counts[key] = int(next(group for group in match.groups() if group))
    return normalize_passenger_label(counts["adults"], counts["children"], counts["infants"])


def pre_coupon_transfer_from_lines(lines):
    transfer_lines = [
        line
        for line in lines
        if has_real_transfer_anchor(line)
    ]
    if not transfer_lines:
        return None
    return SemanticBlock(
        role="transfer_summary_block",
        text="\n".join(transfer_lines),
        fields={
            "transferDetected": True,
            "transferIncluded": False,
            "transferIncludedSource": "default",
            "transferDescription": transfer_lines[0],
            "transferDescriptionCandidate": transfer_lines[0],
        },
        evidence={"transferLines": transfer_lines},
        confidence=0.82,
    )


def has_real_transfer_anchor(value):
    normalized = compare_text(value)
    if re.search(r"\b(?:traslado|translado|transfer|shuttle|receptivo)\b", normalized):
        return True
    if "do aeroporto" in normalized:
        return True
    if "ida e volta do aeroporto" in normalized or "regular ida e volta" in normalized:
        return True
    if re.search(r"\baeroporto\b.{0,80}\bao\b.{0,80}\b(?:hotel|hoteis|pousada|resort)\b", normalized):
        return True
    return False


def is_invalid_transfer_candidate(value):
    normalized = compare_text(value)
    if has_real_transfer_anchor(value):
        return False
    return any(
        signal in normalized
        for signal in [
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
    )


def build_pre_coupon_blocks(lines, tokens):
    blocks = []
    header_lines = [line for line in lines if "voo" in compare_text(line) and "hotel" in compare_text(line)]
    if header_lines:
        blocks.append(
            SemanticBlock(
                role="package_summary_block",
                text="\n".join(header_lines),
                fields={"layout": "azul_viagens_pre_coupon"},
                confidence=0.92,
                tokens=tokens,
            )
        )

    flight_blocks = [
        pre_coupon_flight_from_line(line)
        for line in lines
        if pre_coupon_flight_from_line(line)
    ]
    if flight_blocks:
        children = []
        if len(flight_blocks) >= 1:
            children.append(SemanticBlock(role="outbound_flight_block", text="", fields=flight_blocks[0], confidence=0.94))
        if len(flight_blocks) >= 2:
            children.append(SemanticBlock(role="return_flight_block", text="", fields=flight_blocks[1], confidence=0.94))
        blocks.append(
            SemanticBlock(
                role="flight_summary_block",
                text="\n".join(
                    line for line in lines if pre_coupon_flight_from_line(line)
                ),
                confidence=0.94,
                children=children,
            )
        )

    lodging_fields, lodging_evidence = pre_coupon_lodging_from_lines(lines)
    if lodging_fields:
        blocks.append(
            SemanticBlock(
                role="lodging_summary_block",
                text=lodging_evidence,
                fields=lodging_fields,
                evidence={"lodgingLine": lodging_evidence},
                confidence=0.9,
            )
        )

    transfer_block = pre_coupon_transfer_from_lines(lines)
    if transfer_block:
        blocks.append(transfer_block)

    base_price, base_evidence = money_from_labeled_line(
        lines,
        lambda line: "data de entrada" in line and "data de saida" in line,
    )
    charges_price, charges_evidence = money_from_labeled_line(
        lines,
        lambda line: line.startswith("encargos") or line == "encargos",
    )
    boarding_tax_price, tax_evidence = money_from_labeled_line(
        lines,
        lambda line: "taxa de embarque" in line or "imposto" in line,
    )
    original_total_price, total_evidence = money_from_labeled_line(
        lines,
        lambda line: "preco total da reserva" in line,
    )
    if any(value is not None for value in [base_price, charges_price, boarding_tax_price, original_total_price]):
        blocks.append(
            SemanticBlock(
                role="pre_coupon_price_block",
                text="\n".join(
                    line
                    for line in lines
                    if any(
                        signal in compare_text(line)
                        for signal in ["data de entrada", "encargos", "taxa de embarque", "preco total da reserva"]
                    )
                ),
                fields={
                    "basePackagePrice": base_price,
                    "chargesPrice": charges_price,
                    "boardingTaxPrice": boarding_tax_price,
                    "originalTotalPrice": original_total_price,
                },
                evidence={
                    "basePackagePrice": [base_evidence],
                    "chargesPrice": [charges_evidence],
                    "boardingTaxPrice": [tax_evidence],
                    "originalTotalPrice": [total_evidence],
                },
                confidence=0.95,
            )
        )

    passenger_summary = pre_coupon_passengers_from_text("\n".join(lines))
    if passenger_summary.get("passengersTotal"):
        blocks.append(
            SemanticBlock(
                role="passenger_summary_block",
                text="\n".join(
                    line
                    for line in lines
                    if any(keyword in compare_text(line) for keyword in ["adulto", "crianca", "bebe"])
                ),
                fields={
                    **passenger_summary,
                    "carryOnBags": passenger_summary.get("adultsCount", 0) + passenger_summary.get("childrenCount", 0),
                    "personalItems": passenger_summary.get("adultsCount", 0) + passenger_summary.get("childrenCount", 0),
                },
                confidence=0.9,
            )
        )

    return blocks


def flight_from_section(lines):
    text = "\n".join(lines)
    codes = [code for code in re.findall(r"\b[A-Z]{3}\b", text) if code not in {"CPF", "VIP"}]
    dates = extract_dates_pt_br(text)
    times = extract_times(text)
    stops = next((normalize_stops(line) for line in lines if normalize_stops(line)), "")
    flight_number_match = re.search(r"\bVoo\s*:?\s*(\d{2,5})\b", text, re.I)
    return {
        "date": dates[0] if dates else "",
        "airline": next((normalize_airline(line) for line in lines if normalize_airline(line)), ""),
        "origin": codes[0] if len(codes) >= 1 else "",
        "originTime": times[0] if len(times) >= 1 else "",
        "departureTime": times[0] if len(times) >= 1 else "",
        "destination": codes[1] if len(codes) >= 2 else "",
        "destinationTime": times[1] if len(times) >= 2 else "",
        "arrivalTime": times[1] if len(times) >= 2 else "",
        "stops": stops,
        "flightNumber": flight_number_match.group(1) if flight_number_match else "",
    }


def build_azul_viagens_semantic_dom(raw_text, tokens=None, regions=None):
    tokens = normalize_ocr_tokens(tokens)
    text = raw_text or "\n".join(str(value or "") for value in (regions or {}).values())
    normalized_text = normalize_ocr_text(text)
    lines = normalized_lines(normalized_text)
    blocks = []
    pre_coupon = is_pre_coupon_layout(lines)

    if pre_coupon:
        blocks.extend(build_pre_coupon_blocks(lines, tokens))

    header_lines = []
    for line in lines[:8]:
        if "pacote" in compare_text(line) or re.search(r"\d{1,2}/\d{1,2}/\d{4}", line):
            header_lines.append(line)
    if header_lines:
        dates = extract_dates_pt_br("\n".join(header_lines))
        blocks.append(
            SemanticBlock(
                role="package_header_block",
                text="\n".join(header_lines),
                fields={
                    "period": f"{dates[0]} a {dates[1]}" if len(dates) >= 2 else "",
                },
                confidence=0.8,
                tokens=tokens,
            )
        )

    adults = count_numbered(lines, "adulto")
    children = count_numbered(lines, "crianca") + count_numbered(lines, "criança")
    infants = count_numbered(lines, "bebe") + count_numbered(lines, "bebê")
    if adults or children or infants:
        summary = normalize_passenger_label(adults, children, infants)
        eligible = adults + children
        blocks.append(
            SemanticBlock(
                role="passenger_block",
                text="\n".join(line for line in lines if re.search(r"\b(?:adulto|crianca|criança|bebe|bebê)\s+\d+\b", compare_text(line))),
                fields={
                    "adultsCount": adults,
                    "childrenCount": children,
                    "infantsCount": infants,
                    "passengersTotal": summary["passengersTotal"],
                    "passengersCount": summary["passengersTotal"],
                    "passengersLabel": summary["passengersLabel"],
                    "carryOnBags": eligible,
                    "personalItems": eligible,
                },
                confidence=0.95,
            )
        )

    lodging_lines = []
    for line in lines:
        normalized = compare_text(line)
        if "tipo de acomodacao" in normalized or normalized.startswith("quarto") or "hotel" in normalized:
            lodging_lines.append(line)
    if lodging_lines:
        room = next((line.split(":", 1)[-1].strip() for line in lodging_lines if compare_text(line).startswith("quarto")), "")
        meal = next((line.split(":", 1)[-1].strip() for line in lodging_lines if "tipo de acomodacao" in compare_text(line)), "")
        hotel = next((line for line in lodging_lines if "hotel" in compare_text(line) and ":" not in line), "")
        blocks.append(
            SemanticBlock(
                role="lodging_block",
                text="\n".join(lodging_lines),
                fields={"hotel": hotel, "room": room, "mealPlan": meal},
                confidence=0.75,
            )
        )

    ida_index = next((i for i, line in enumerate(lines) if compare_text(line) == "ida"), -1)
    volta_index = next((i for i, line in enumerate(lines) if compare_text(line) == "volta"), -1)
    if ida_index >= 0:
        outbound_lines = lines[ida_index + 1:volta_index if volta_index > ida_index else len(lines)]
        return_lines = lines[volta_index + 1:] if volta_index > ida_index else []
        blocks.append(
            SemanticBlock(
                role="flight_block",
                text="\n".join(lines[ida_index:]),
                confidence=0.82,
                children=[
                    SemanticBlock(role="outbound_flight_block", text="\n".join(outbound_lines), fields=flight_from_section(outbound_lines), confidence=0.82),
                    SemanticBlock(role="return_flight_block", text="\n".join(return_lines), fields=flight_from_section(return_lines), confidence=0.82),
                ],
            )
        )

    de_price, de_evidence = first_money_after(lines, "preco total da reserva")
    por_price, por_evidence = first_money_after(lines, "preco de reserva com codigos promocionais aplicada")
    final_price, final_evidence = first_money_after(lines, "preco final")
    if por_price is None and final_price is not None:
        por_price = final_price
        por_evidence = final_evidence
    coupon_code = ""
    coupon_lines = []
    for line in lines:
        normalized = compare_text(line)
        if "codigo promocional" in normalized:
            coupon_lines.append(line)
            match = re.search(r"\b([A-Z0-9]{3,})\b", line)
            coupon_code = match.group(1) if match else ""
        elif re.search(r"\b[A-Z][A-Z0-9_-]{3,}\b", line) and re.search(r"R\s*\$\s*-", line, re.I):
            coupon_lines.append(line)
            match = re.search(r"\b([A-Z][A-Z0-9_-]{3,})\b", line)
            coupon_code = match.group(1) if match else coupon_code
    if coupon_lines:
        blocks.append(
            SemanticBlock(
                role="coupon_block",
                text="\n".join(coupon_lines),
                fields={
                    "usedCouponDiscount": True,
                    "couponCode": coupon_code,
                },
                evidence={"couponLines": coupon_lines},
                confidence=0.86,
            )
        )

    commission_lines = [line for line in lines if "comissao" in compare_text(line)]
    if commission_lines:
        commission_value = next((normalize_money(line) for line in commission_lines if normalize_money(line) is not None), None)
        blocks.append(
            SemanticBlock(
                role="commission_block",
                text="\n".join(commission_lines),
                fields={"commission": commission_value},
                evidence={"commissionLines": commission_lines},
                confidence=0.75,
            )
        )

    transfer_lines = [
        line
        for line in lines
        if has_real_transfer_anchor(line)
    ]
    rejected_transfer_lines = [
        line
        for line in lines
        if is_invalid_transfer_candidate(line)
    ]
    if transfer_lines:
        blocks.append(
            SemanticBlock(
                role="transfer_block",
                text="\n".join(transfer_lines),
                fields={
                    "transferDetected": True,
                    "transferIncluded": False,
                    "transferIncludedSource": "default",
                    "transferDescriptionCandidate": transfer_lines[0],
                },
                evidence={
                    "transferLines": transfer_lines,
                    "rejectedCandidates": rejected_transfer_lines,
                },
                confidence=0.7,
            )
        )

    if de_price is not None or por_price is not None or coupon_code:
        blocks.append(
            SemanticBlock(
                role="price_block",
                text="\n".join(line for line in lines if "preco" in compare_text(line) or "codigo promocional" in compare_text(line)),
                fields={
                    "dePrice": de_price,
                    "porPrice": por_price,
                    "usedCouponDiscount": bool(coupon_code or (de_price is not None and por_price is not None)),
                    "couponCode": coupon_code,
                    "finalPrice": por_price if por_price is not None else de_price,
                },
                evidence={"dePrice": [de_evidence], "porPrice": [por_evidence]},
                confidence=0.92,
            )
        )

    source_type = (
        "azul_viagens_coupon_summary"
        if coupon_code and final_price is not None
        else "azul_viagens_pre_coupon"
        if pre_coupon
        else "azul_viagens"
    )

    return SemanticLayoutDom(
        source_type=source_type,
        blocks=blocks,
        enabled=bool(blocks),
        raw_text=text,
        normalized_text=normalized_text,
        confidence={block.role: block.confidence for block in blocks},
        confidence_by_field={
            field: block.confidence
            for block in blocks
            for field in block.fields.keys()
        },
    )
