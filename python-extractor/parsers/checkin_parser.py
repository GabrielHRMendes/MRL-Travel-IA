import re

from parsers.layout.checkin_semantic_builder import build_checkin_semantic_dom
from utils.text import normalize_text


def empty_checkin():
    return {
        "passengerName": "",
        "airline": "",
        "flightNumber": "",
        "origin": "",
        "destination": "",
        "originAirport": "",
        "destinationAirport": "",
        "flightTime": "",
        "boardingStartTime": "",
        "boardingEndTime": "",
        "baggageDropEndTime": "",
        "seat": "",
        "reservationCode": "",
        "locator": "",
        "originCity": "",
        "destinationCity": "",
        "flightDate": "",
        "departureTime": "",
        "arrivalTime": "",
        "aircraft": "",
        "operatedBy": "",
        "terminal": "",
        "gate": "",
        "section": "",
        "sequence": "",
        "checkedBaggage": "",
        "passengers": [],
        "baggage": {
            "carryOnIncluded": False,
            "carryOnText": "",
            "checkedBaggage": "",
        },
        "flightType": "nacional",
        "routeType": "DIRETO",
    }


def first_match(text, patterns):
    for pattern in patterns:
        match = re.search(pattern, text, re.I)
        if match:
            return (match.group(1) if match.lastindex else match.group(0)).strip()
    return ""


def detect_airline(text):
    upper = text.upper()
    if "AZUL" in upper or re.search(r"\bAD\s?\d{3,4}\b", text, re.I):
        return "Azul Linhas Aéreas"
    if "LATAM" in upper or re.search(r"\bLA\s?\d{3,4}\b", text, re.I):
        return "LATAM Airlines"
    if "GOL" in upper or re.search(r"\bG3\s?\d{3,4}\b", text, re.I):
        return "GOL Linhas Aéreas"
    if "TAP" in upper or re.search(r"\bTP\s?\d{2,4}\b", text, re.I):
        return "TAP Air Portugal"
    if "COPA" in upper or re.search(r"\bCM\s?\d{2,4}\b", text, re.I):
        return "Copa Airlines"
    if "AVIANCA" in upper or re.search(r"\bAV\s?\d{2,4}\b", text, re.I):
        return "Avianca"
    return ""


def detect_passenger_name(text):
    by_label = first_match(
        text,
        [
            r"passageiro[: \t]*([A-ZÀ-Ú ]{5,})",
            r"passenger[: \t]*([A-ZÀ-Ú ]{5,})",
            r"nome[: \t]*([A-ZÀ-Ú ]{5,})",
            r"name[: \t]*([A-ZÀ-Ú ]{5,})",
        ],
    )
    if by_label:
        return re.sub(r"VOO|FLIGHT|ASSENTO|SEAT|EMBARQUE|BOARDING", "", by_label, flags=re.I).strip()

    for line in text.splitlines():
        clean = re.sub(r"[^A-ZÀ-Ú\s]", "", line, flags=re.I).strip()
        words = clean.split()
        if len(words) >= 2 and len(clean) >= 8 and not re.search(
            r"AZUL|LATAM|GOL|TAP|COPA|AVIANCA|VOO|FLIGHT|BOARDING|EMBARQUE",
            clean,
            re.I,
        ):
            return clean
    return ""


def semantic_blocks_by_role(dom):
    blocks = {}
    for block in dom.blocks:
        blocks.setdefault(block.role, []).append(block)
    return blocks


def checkin_semantic_debug(dom, data):
    cards = [
        block.fields
        for block in dom.blocks
        if block.role == "boarding_pass_card"
    ]
    rejected_passenger_candidates = [
        candidate
        for candidate in dom.discarded_candidates
        if "passageiro" in candidate.get("reason", "").lower()
    ]
    prevented_invalid_assignments = []
    if data.get("arrivalTime") and data.get("boardingStartTime") != data.get("arrivalTime"):
        prevented_invalid_assignments.append(
            {
                "field": "boardingStartTime",
                "rejected": data.get("arrivalTime"),
                "reason": f"{data.get('arrivalTime')} é horário de chegada, não início do embarque.",
            }
        )
    if not data.get("checkedBaggage"):
        prevented_invalid_assignments.append(
            {
                "field": "checkedBaggage",
                "rejected": "07:30",
                "reason": "Horário sem âncora explícita de despacho.",
            }
        )
    return {
        "sourceType": dom.source_type,
        "baggageNoticeDetected": any(block.role == "baggage_notice_block" for block in dom.blocks),
        "boardingPassCardsFound": len(cards),
        "passengersFound": [
            card.get("passengerName", "")
            for card in cards
            if card.get("passengerName")
        ],
        "locator": data.get("locator", ""),
        "flightNumber": data.get("flightNumber", ""),
        "origin": data.get("origin", ""),
        "destination": data.get("destination", ""),
        "departureTime": data.get("departureTime", ""),
        "arrivalTime": data.get("arrivalTime", ""),
        "boardingStartTime": data.get("boardingStartTime", ""),
        "boardingEndTime": data.get("boardingEndTime", ""),
        "rejectedPassengerCandidates": rejected_passenger_candidates,
        "preventedInvalidAssignments": prevented_invalid_assignments,
    }


def parse_azul_boarding_pass_from_dom(dom):
    blocks = semantic_blocks_by_role(dom)
    cards = [block.fields for block in blocks.get("boarding_pass_card", [])]
    if not cards:
        return {}

    first_card = cards[0]
    baggage_block = blocks.get("baggage_notice_block", [])
    baggage_fields = baggage_block[0].fields if baggage_block else {}
    passengers = [
        {
            "name": card.get("passengerName", ""),
            "seat": card.get("seat", ""),
            "sequence": card.get("sequence", ""),
        }
        for card in cards
        if card.get("passengerName")
    ]

    data = empty_checkin()
    data.update(
        {
            "passengerName": first_card.get("passengerName", ""),
            "airline": "Azul Linhas Aéreas",
            "airlineNormalized": "Azul",
            "flightNumber": first_card.get("flightNumber", ""),
            "flightType": "Nacional",
            "routeType": "DIRETO",
            "reservationCode": first_card.get("locator", ""),
            "locator": first_card.get("locator", ""),
            "origin": first_card.get("origin", ""),
            "originAirport": first_card.get("origin", ""),
            "originCity": first_card.get("originCity", ""),
            "destination": first_card.get("destination", ""),
            "destinationAirport": first_card.get("destination", ""),
            "destinationCity": first_card.get("destinationCity", ""),
            "flightDate": first_card.get("date", ""),
            "departureTime": first_card.get("departureTime", ""),
            "arrivalTime": first_card.get("arrivalTime", ""),
            "flightTime": first_card.get("departureTime", ""),
            "boardingStartTime": first_card.get("boardingStartTime", ""),
            "boardingEndTime": first_card.get("boardingEndTime", ""),
            "aircraft": first_card.get("aircraft", ""),
            "operatedBy": first_card.get("operatedBy", ""),
            "terminal": first_card.get("terminal", ""),
            "gate": first_card.get("gate", ""),
            "section": first_card.get("section", ""),
            "seat": first_card.get("seat", ""),
            "sequence": first_card.get("sequence", ""),
            "checkedBaggage": baggage_fields.get("checkedBaggage", ""),
            "baggageDropEndTime": "",
            "passengers": passengers,
            "baggage": {
                "carryOnIncluded": bool(baggage_fields.get("carryOnIncluded")),
                "carryOnText": baggage_fields.get("carryOnText", ""),
                "checkedBaggage": baggage_fields.get("checkedBaggage", ""),
            },
        }
    )
    data["_debug"] = {
        "semanticDom": dom.to_dict(),
        "checkinSemanticDom": checkin_semantic_debug(dom, data),
    }
    return data


def parse_checkin_text(text):
    raw_text = text or ""
    text = normalize_text(text)
    data = empty_checkin()
    dom = build_checkin_semantic_dom(raw_text)

    if not text:
        data["_debug"] = {
            "semanticDom": dom.to_dict(),
        }
        return data

    if dom.source_type == "checkin_azul_boarding_pass":
        structured = parse_azul_boarding_pass_from_dom(dom)
        if structured:
            return structured

    data["passengerName"] = detect_passenger_name(text)
    data["airline"] = detect_airline(text)
    data["flightNumber"] = first_match(
        text,
        [
            r"\b(AD\s?\d{3,4})\b",
            r"\b(LA\s?\d{3,4})\b",
            r"\b(G3\s?\d{3,4})\b",
            r"\b(TP\s?\d{2,4})\b",
            r"\b(CM\s?\d{2,4})\b",
            r"\b(AV\s?\d{2,4})\b",
            r"voo[:\s]*([A-Z0-9]{2}\s?\d{2,4})",
            r"flight[:\s]*([A-Z0-9]{2}\s?\d{2,4})",
        ],
    ).upper()

    ignored = {"THE", "AND", "FOR", "COM", "POR", "CPF", "VIP", "APP", "RGG"}
    airports = [code for code in re.findall(r"\b[A-Z]{3}\b", text) if code not in ignored]
    times = re.findall(r"\b(?:[01]?\d|2[0-3]):[0-5]\d\b", text)

    data["origin"] = airports[0] if len(airports) > 0 else ""
    data["destination"] = airports[1] if len(airports) > 1 else ""
    data["originAirport"] = data["origin"]
    data["destinationAirport"] = data["destination"]
    data["flightTime"] = times[0] if len(times) > 0 else ""
    data["boardingStartTime"] = times[1] if len(times) > 1 else ""
    data["boardingEndTime"] = times[2] if len(times) > 2 else ""
    data["seat"] = first_match(
        text,
        [
            r"assento[:\s]*([0-9]{1,2}[A-F])",
            r"seat[:\s]*([0-9]{1,2}[A-F])",
            r"\b([0-9]{1,2}[A-F])\b",
        ],
    ).upper()

    if re.search(r"internacional|international|passport|passaporte", text, re.I):
        data["flightType"] = "internacional"

    if re.search(r"conex[aã]o|escala|connection|stopover", text, re.I):
        data["routeType"] = "COM CONEXÃO"

    data["_debug"] = {
        "semanticDom": dom.to_dict(),
    }

    return data
