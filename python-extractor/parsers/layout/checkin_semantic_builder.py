import re

from .normalizers import (
    compare_text,
    extract_times,
    normalize_airline,
    normalize_date_pt_br,
    normalize_ocr_text,
    normalized_lines,
)
from .ocr_tokens import normalize_ocr_tokens
from .semantic_dom import SemanticBlock, SemanticLayoutDom


def first_match(text, patterns):
    for pattern in patterns:
        match = re.search(pattern, text or "", re.I)
        if match:
            return (match.group(1) if match.lastindex else match.group(0)).strip()
    return ""


def raw_normalized_lines(text):
    return [
        re.sub(r"[ \t]{2,}", " ", line.strip())
        for line in (text or "").splitlines()
        if re.sub(r"[ \t]{2,}", " ", line.strip())
    ]


def is_invalid_passenger_name_candidate(value):
    candidate = re.sub(r"\s+", " ", value or "").strip(" -:|")
    normalized = compare_text(candidate)
    invalid_terms = [
        "todos os clientes",
        "bagagem de mao",
        "peso nao ultrapasse",
        "tarifa mais azul",
        "franquia",
        "canais digitais",
        "aeroporto",
        "contrato",
        "cnpj",
        "gerado as",
        "cartao de embarque",
        "http",
        "www",
        "azul fidelidade",
        "azul linhas aereas",
        "voo",
        "reserva",
        "assento",
        "embarque",
        "terminal",
        "portao",
        "secao",
        "belo horizonte",
        "rio de janeiro",
    ]
    if not candidate or any(term in normalized for term in invalid_terms):
        return True
    if re.search(r"\d{3,}", candidate):
        return True
    words = re.findall(r"[A-Za-zÀ-ÿ]+", candidate)
    if len(words) < 2 or len(words) > 6:
        return True
    return False


def valid_passenger_name(value):
    return "" if is_invalid_passenger_name_candidate(value) else re.sub(r"\s+", " ", value).strip()


def find_azul_card_passenger_index(lines, reservation_index):
    search_start = max(0, reservation_index - 10)
    for index in range(reservation_index - 1, search_start - 1, -1):
        line = lines[index]
        if normalize_date_pt_br(line):
            continue
        name = valid_passenger_name(line)
        if name:
            return index
    return -1


def azul_boarding_pass_layout(lines):
    text = "\n".join(lines)
    normalized = compare_text(text)
    return (
        "reserva" in normalized
        and "voo" in normalized
        and "assento" in normalized
        and "embarque" in normalized
        and ("azul" in normalized or "azul fidelidade" in normalized)
    )


def label_value(lines, labels, default_when_present=""):
    normalized_labels = [compare_text(label) for label in labels]
    for index, line in enumerate(lines):
        normalized = compare_text(line)
        if not any(normalized.startswith(label) for label in normalized_labels):
            continue
        same_line = line
        for label in labels:
            same_line = re.sub(rf"(?i)\b{re.escape(label)}\b", "", same_line).strip(" :-")
        if same_line and compare_text(same_line) not in normalized_labels:
            return same_line
        for next_line in lines[index + 1 : index + 3]:
            if compare_text(next_line) in normalized_labels:
                break
            if next_line.strip():
                return next_line.strip()
        return default_when_present
    return ""


def explicit_time_after_anchor(lines, anchor_terms):
    for index, line in enumerate(lines):
        normalized = compare_text(line)
        if not any(term in normalized for term in anchor_terms):
            continue
        same_line_times = extract_times(line)
        if same_line_times:
            return same_line_times[0]
        for next_line in lines[index + 1 : index + 4]:
            times = extract_times(next_line)
            if times:
                return times[0]
    return ""


def extract_azul_airport_entries(lines):
    ignored_codes = {"SEQ", "VOO"}
    entries = []
    for index, line in enumerate(lines):
        code = line.strip().upper()
        if not re.fullmatch(r"[A-Z]{3}", code) or code in ignored_codes:
            continue
        city = ""
        time = ""
        for next_line in lines[index + 1 : index + 5]:
            if not city and not extract_times(next_line) and not re.fullmatch(r"[A-Z]{3}", next_line.strip().upper()) and compare_text(next_line) != "voo":
                city = next_line.strip()
            if not time:
                times = extract_times(next_line)
                if times:
                    time = times[0]
            if city and time:
                break
        if time:
            entries.append({"code": code, "city": city, "time": time})
    return entries[:2]


def parse_azul_boarding_card(card_lines, index):
    text = "\n".join(card_lines)
    locator = first_match(
        text,
        [
            r"reserva\s*[:\-]?\s*([A-Z0-9]{5,8})",
            r"\b([A-Z0-9]{5,8})\s*-\s*SEQ#\d+",
        ],
    ).upper()
    sequence = first_match(text, [r"\b[A-Z0-9]{5,8}\s*-\s*SEQ#\s*(\d+)"]).upper()
    flight_number = first_match(
        text,
        [
            r"\bvoo\b\s*[:\-]?\s*([A-Z]{0,2}\s?\d{3,4})",
            r"\bAD\s?(\d{3,4})\b",
        ],
    ).upper()
    flight_number = re.sub(r"^AD\s*", "", flight_number)

    passenger_name = ""
    for line_index, line in enumerate(card_lines):
        if compare_text(line) == "azul fidelidade" and line_index > 0:
            passenger_name = valid_passenger_name(card_lines[line_index - 1])
            if passenger_name:
                break
    if not passenger_name:
        date_index = next((i for i, line in enumerate(card_lines) if normalize_date_pt_br(line)), -1)
        if date_index > 0:
            for candidate in reversed(card_lines[max(0, date_index - 4) : date_index]):
                passenger_name = valid_passenger_name(candidate)
                if passenger_name:
                    break
    if not passenger_name:
        reservation_index = next((i for i, line in enumerate(card_lines) if "reserva" in compare_text(line)), -1)
        if reservation_index > 0:
            passenger_index = find_azul_card_passenger_index(card_lines, reservation_index)
            passenger_name = valid_passenger_name(card_lines[passenger_index]) if passenger_index >= 0 else ""

    date = next((normalize_date_pt_br(line) for line in card_lines if normalize_date_pt_br(line)), "")
    airport_entries = extract_azul_airport_entries(card_lines)
    origin = airport_entries[0] if len(airport_entries) >= 1 else {}
    destination = airport_entries[1] if len(airport_entries) >= 2 else {}
    operated_line = next((line for line in card_lines if "operado por" in compare_text(line)), "")
    aircraft = operated_line.split("|", 1)[0].strip() if operated_line else ""
    operated_by = ""
    if "azul" in compare_text(operated_line):
        operated_by = "Azul Linhas Aéreas"

    fields = {
        "index": index,
        "passengerName": passenger_name,
        "date": date,
        "locator": locator,
        "origin": origin.get("code", ""),
        "originCity": origin.get("city", ""),
        "departureTime": origin.get("time", ""),
        "flightNumber": flight_number,
        "destination": destination.get("code", ""),
        "destinationCity": destination.get("city", ""),
        "arrivalTime": destination.get("time", ""),
        "aircraft": aircraft,
        "operatedBy": operated_by,
        "terminal": label_value(card_lines, ["Terminal"], "-"),
        "gate": label_value(card_lines, ["Portão", "Portao"], "-"),
        "section": label_value(card_lines, ["Seção", "Secao"]),
        "seat": label_value(card_lines, ["Assento"]).upper(),
        "sequence": sequence,
        "boardingStartTime": explicit_time_after_anchor(card_lines, ["inicio do embarque"]),
        "boardingEndTime": explicit_time_after_anchor(card_lines, ["fim do embarque"]),
    }
    fields["seat"] = fields["seat"] or first_match(text, [r"\b([0-9]{1,2}[A-F])\b"]).upper()
    return {key: value for key, value in fields.items() if value != ""}


def build_azul_boarding_pass_cards(lines):
    reservation_indices = [
        index
        for index, line in enumerate(lines)
        if re.search(r"(?i)\breserva\s*[:\-]?\s*[A-Z0-9]{5,8}", line)
    ]
    starts = []
    for reservation_index in reservation_indices:
        passenger_index = find_azul_card_passenger_index(lines, reservation_index)
        start = max(0, passenger_index - 2) if passenger_index >= 0 else max(0, reservation_index - 4)
        if start not in starts:
            starts.append(start)

    cards = []
    for position, start in enumerate(starts):
        end = starts[position + 1] if position + 1 < len(starts) else len(lines)
        card_lines = lines[start:end]
        fields = parse_azul_boarding_card(card_lines, position)
        if fields.get("locator") and fields.get("flightNumber") and fields.get("seat"):
            cards.append({"lines": card_lines, "fields": fields})
    return cards


def detect_document_block(lines):
    document_lines = []
    for line in lines:
        normalized = compare_text(line)
        if any(keyword in normalized for keyword in ["localizador", "reserva", "e ticket", "eticket", "cartao de embarque"]):
            document_lines.append(line)
    return document_lines


def detect_passenger(lines):
    for line in lines:
        normalized = compare_text(line)
        if normalized.startswith("passageiro") or normalized.startswith("passenger") or normalized.startswith("nome"):
            value = re.sub(r"(?i)^(?:passageiro|passenger|nome)\s*[:\-]?\s*", "", line).strip()
            if value:
                return value, line
    for line in lines:
        clean = re.sub(r"[^A-Za-zÀ-ÿ\s]", "", line).strip()
        if len(clean.split()) >= 2 and not re.search(r"azul|latam|gol|voo|flight|embarque|boarding|assento|seat", compare_text(clean), re.I):
            return clean, line
    return "", ""


def build_checkin_semantic_dom(raw_text, tokens=None, regions=None):
    tokens = normalize_ocr_tokens(tokens)
    text = raw_text or "\n".join(str(value or "") for value in (regions or {}).values())
    normalized_text = normalize_ocr_text(text)
    lines = normalized_lines(normalized_text)
    raw_lines = raw_normalized_lines(normalized_text)
    blocks = []

    if azul_boarding_pass_layout(raw_lines):
        cards = build_azul_boarding_pass_cards(raw_lines)
        first_card = cards[0]["fields"] if cards else {}
        baggage_text = "\n".join(raw_lines[: max(1, raw_lines.index(cards[0]["lines"][0]))]) if cards else ""
        baggage_detected = "bagagem de mao" in compare_text(baggage_text)
        rejected_candidates = []
        for line in raw_lines[:8]:
            if is_invalid_passenger_name_candidate(line) and any(term in compare_text(line) for term in ["todos os clientes", "bagagem de mao"]):
                rejected_candidates.append(
                    {
                        "value": line,
                        "reason": "Texto identificado como aviso de bagagem, não passageiro.",
                    }
                )
        if baggage_detected:
            blocks.append(
                SemanticBlock(
                    role="baggage_notice_block",
                    text=baggage_text,
                    fields={
                        "carryOnIncluded": True,
                        "carryOnText": "Bagagem de mão até 10kg",
                        "checkedBaggage": "",
                    },
                    confidence=0.95,
                )
            )
        for index, card in enumerate(cards):
            blocks.append(
                SemanticBlock(
                    role="boarding_pass_card",
                    text="\n".join(card["lines"]),
                    fields=card["fields"],
                    evidence=card["fields"],
                    confidence=0.98,
                )
            )
        if first_card:
            blocks.extend(
                [
                    SemanticBlock(
                        role="locator_block",
                        text=first_card.get("locator", ""),
                        fields={
                            "locator": first_card.get("locator", ""),
                            "reservationCode": first_card.get("locator", ""),
                        },
                        confidence=0.98,
                    ),
                    SemanticBlock(
                        role="passenger_block",
                        text=first_card.get("passengerName", ""),
                        fields={"passengerName": first_card.get("passengerName", "")},
                        confidence=0.96,
                    ),
                    SemanticBlock(
                        role="flight_info_block",
                        text="\n".join(cards[0]["lines"]),
                        fields={
                            "airline": "Azul Linhas Aéreas",
                            "flightNumber": first_card.get("flightNumber", ""),
                            "origin": first_card.get("origin", ""),
                            "originCity": first_card.get("originCity", ""),
                            "destination": first_card.get("destination", ""),
                            "destinationCity": first_card.get("destinationCity", ""),
                            "departureTime": first_card.get("departureTime", ""),
                            "arrivalTime": first_card.get("arrivalTime", ""),
                            "flightDate": first_card.get("date", ""),
                            "aircraft": first_card.get("aircraft", ""),
                            "operatedBy": first_card.get("operatedBy", ""),
                        },
                        confidence=0.98,
                    ),
                    SemanticBlock(
                        role="boarding_info_block",
                        text="\n".join(cards[0]["lines"]),
                        fields={
                            "boardingStartTime": first_card.get("boardingStartTime", ""),
                            "boardingEndTime": first_card.get("boardingEndTime", ""),
                            "terminal": first_card.get("terminal", ""),
                            "gate": first_card.get("gate", ""),
                            "section": first_card.get("section", ""),
                        },
                        confidence=0.98,
                    ),
                    SemanticBlock(
                        role="seat_block",
                        text=first_card.get("seat", ""),
                        fields={
                            "seat": first_card.get("seat", ""),
                            "sequence": first_card.get("sequence", ""),
                        },
                        confidence=0.98,
                    ),
                ]
            )
        return SemanticLayoutDom(
            source_type="checkin_azul_boarding_pass",
            blocks=blocks,
            enabled=bool(blocks),
            raw_text=text,
            normalized_text=normalized_text,
            discarded_candidates=rejected_candidates,
            confidence={block.role: block.confidence for block in blocks},
            fields_extracted=sorted(
                set(
                    field
                    for block in blocks
                    for field in block.fields.keys()
                )
            ),
        )

    document_lines = detect_document_block(lines)
    locator = first_match(
        "\n".join(document_lines),
        [
            r"localizador\s*[:\-]?\s*([A-Z0-9]{5,8})",
            r"reserva\s*[:\-]?\s*([A-Z0-9]{5,8})",
        ],
    ).upper()
    ticket = first_match(
        "\n".join(document_lines),
        [
            r"e\s*[- ]?ticket\s*[:\-]?\s*([0-9]{10,16})",
            r"\b([0-9]{13})\b",
        ],
    )
    if document_lines or locator or ticket:
        blocks.append(
            SemanticBlock(
                role="document_block",
                text="\n".join(document_lines),
                fields={"locator": locator, "ticketNumber": ticket},
                evidence={"locator": locator, "ticketNumber": ticket},
                confidence=0.8,
                tokens=tokens,
            )
        )

    passenger_name, passenger_evidence = detect_passenger(lines)
    if passenger_name:
        blocks.append(
            SemanticBlock(
                role="passenger_block",
                text=passenger_evidence,
                fields={"passengerName": passenger_name},
                evidence={"passengerName": passenger_evidence},
                confidence=0.75,
            )
        )

    flight_text = "\n".join(lines)
    flight_number = first_match(
        flight_text,
        [
            r"\b(AD\s?\d{3,4})\b",
            r"\b(LA\s?\d{3,4})\b",
            r"\b(G3\s?\d{3,4})\b",
            r"\b(TP\s?\d{2,4})\b",
            r"\b(CM\s?\d{2,4})\b",
            r"\b(AV\s?\d{2,4})\b",
            r"voo\s*[:\-]?\s*([A-Z0-9]{2}\s?\d{2,4})",
            r"flight\s*[:\-]?\s*([A-Z0-9]{2}\s?\d{2,4})",
        ],
    ).upper()
    airline = normalize_airline(flight_text)
    ignored_codes = {"THE", "AND", "FOR", "COM", "POR", "CPF", "VIP", "APP", "RGG"}
    airports = [code for code in re.findall(r"\b[A-Z]{3}\b", flight_text) if code not in ignored_codes]
    times = extract_times(flight_text)
    if flight_number or airline or len(airports) >= 2 or times:
        blocks.append(
            SemanticBlock(
                role="flight_block",
                text=flight_text,
                fields={
                    "airline": airline,
                    "flightNumber": flight_number,
                    "origin": airports[0] if len(airports) >= 1 else "",
                    "destination": airports[1] if len(airports) >= 2 else "",
                    "flightTime": times[0] if len(times) >= 1 else "",
                    "boardingStartTime": times[1] if len(times) >= 2 else "",
                    "boardingEndTime": times[2] if len(times) >= 3 else "",
                },
                evidence={"airports": airports[:2], "times": times[:3]},
                confidence=0.82,
            )
        )

    service_lines = []
    for line in lines:
        normalized = compare_text(line)
        if any(keyword in normalized for keyword in ["assento", "seat", "bagagem", "baggage", "portao", "gate"]):
            service_lines.append(line)
    seat = first_match("\n".join(service_lines), [r"assento\s*[:\-]?\s*([0-9]{1,2}[A-F])", r"seat\s*[:\-]?\s*([0-9]{1,2}[A-F])"])
    if service_lines or seat:
        blocks.append(
            SemanticBlock(
                role="service_block",
                text="\n".join(service_lines),
                fields={"seat": seat.upper()},
                evidence={"seat": seat},
                confidence=0.7,
            )
        )

    return SemanticLayoutDom(
        source_type="checkin",
        blocks=blocks,
        enabled=bool(blocks),
        raw_text=text,
        normalized_text=normalized_text,
        confidence={block.role: block.confidence for block in blocks},
    )
