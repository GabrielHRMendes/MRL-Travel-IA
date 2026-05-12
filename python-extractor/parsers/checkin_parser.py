import re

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
            r"passageiro[:\s]*([A-ZÀ-Ú\s]{5,})",
            r"passenger[:\s]*([A-ZÀ-Ú\s]{5,})",
            r"nome[:\s]*([A-ZÀ-Ú\s]{5,})",
            r"name[:\s]*([A-ZÀ-Ú\s]{5,})",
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


def parse_checkin_text(text):
    text = normalize_text(text)
    data = empty_checkin()

    if not text:
        return data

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

    return data
