import re
import unicodedata
from decimal import Decimal, InvalidOperation

from utils.passengers import passenger_summary
from utils.text import normalize_spaces, normalize_time


MONTHS = {
    "jan": "01",
    "janeiro": "01",
    "fev": "02",
    "fevereiro": "02",
    "mar": "03",
    "marco": "03",
    "marco": "03",
    "abr": "04",
    "abril": "04",
    "mai": "05",
    "maio": "05",
    "jun": "06",
    "junho": "06",
    "jul": "07",
    "julho": "07",
    "ago": "08",
    "aga": "08",
    "agosto": "08",
    "set": "09",
    "setembro": "09",
    "out": "10",
    "outubro": "10",
    "nov": "11",
    "novembro": "11",
    "dez": "12",
    "dezembro": "12",
}

TEXT_DATE_RE = re.compile(
    r"(?:(?:seg|ter|qua|qui|sex|sab|s[aá]b|dom)\.?,?\s*)?"
    r"(\d{1,2})(?:\s+de)?\s+([A-Za-zÀ-ÿçÇ]{3,9})\.?(?:\s+de)?\s*(20\d{2})?",
    re.I,
)
NUMERIC_DATE_RE = re.compile(r"\b(\d{1,2})/(\d{1,2})(?:/(\d{2,4}))?\b")


def strip_accents(value):
    normalized = unicodedata.normalize("NFD", value or "")
    return "".join(char for char in normalized if unicodedata.category(char) != "Mn")


def normalize_ocr_text(value):
    return normalize_spaces(str(value or "").replace("\r", "\n"))


def compare_text(value):
    value = strip_accents(value or "").lower()
    value = re.sub(r"[^a-z0-9]+", " ", value)
    return normalize_spaces(value)


def normalized_lines(text):
    return [normalize_spaces(line.strip(" -:|")) for line in (text or "").splitlines() if normalize_spaces(line.strip(" -:|"))]


def normalize_money(value):
    value = re.sub(r"(?i)(?:r\s*\$|rs|brl)", "", value or "")
    value = re.sub(r"[^\d,.]", "", value)
    if not value:
        return None
    if "," in value:
        integer, decimal = value.rsplit(",", 1)
        integer = re.sub(r"\D", "", integer) or "0"
        decimal = re.sub(r"\D", "", decimal)[:2].ljust(2, "0")
    else:
        integer = re.sub(r"\D", "", value)
        decimal = "00"
    try:
        return float(Decimal(f"{integer}.{decimal}"))
    except InvalidOperation:
        return None


def normalize_date_pt_br(value, fallback_year=""):
    numeric = NUMERIC_DATE_RE.search(value or "")
    if numeric:
        year = numeric.group(3) or fallback_year
        if year:
            year = f"20{year}" if len(year) == 2 else year
            return f"{int(numeric.group(1)):02d}/{int(numeric.group(2)):02d}/{year}"
    textual = TEXT_DATE_RE.search(value or "")
    if textual:
        month = MONTHS.get(compare_text(textual.group(2)).split(" ")[0], "")
        year = textual.group(3) or fallback_year
        if month and year:
            return f"{int(textual.group(1)):02d}/{month}/{year}"
    return ""


def extract_dates_pt_br(value, fallback_year=""):
    dates = []
    for numeric in NUMERIC_DATE_RE.finditer(value or ""):
        year = numeric.group(3) or fallback_year
        if year:
            year = f"20{year}" if len(year) == 2 else year
            dates.append(f"{int(numeric.group(1)):02d}/{int(numeric.group(2)):02d}/{year}")
    if dates:
        return dates
    for textual in TEXT_DATE_RE.finditer(value or ""):
        date = normalize_date_pt_br(textual.group(0), fallback_year)
        if date:
            dates.append(date)
    return dates


def normalize_airline(value):
    normalized = compare_text(value)
    if "latam" in normalized:
        return "LATAM"
    if "gol" in normalized or "smiles" in normalized:
        return "GOL"
    if "azul" in normalized:
        return "Azul"
    if "american airlines" in normalized:
        return "American Airlines"
    return ""


def normalize_stops(value):
    raw_value = value or ""
    normalized = compare_text(value)
    count_match = re.search(r"\b(\d+)\s*(?:escala|escalas|parada|paradas|conexao|conexoes)\b", normalized)
    if count_match:
        count = count_match.group(1)
        noun = "ESCALA" if "escala" in count_match.group(0) else "PARADA"
        if "conex" in count_match.group(0):
            noun = "CONEXÃO"
        if count != "1":
            noun += "S"
        return f"{count} {noun}"
    if "direto" in normalized or "sem escala" in normalized:
        return "DIRETO"
    if re.search(r"\b(?:t|l|i)?escala\b|\b(?:\+|1)\s*escala\b", normalized):
        return "1 ESCALA"
    if re.search(r"\b[A-Z]{3}\b[^\n]{0,40}\b(?:4|1|l|i|t)\s+la\b[^\n]{0,40}\b[A-Z]{3}\b", raw_value):
        return "1 ESCALA"
    if "escala" in normalized or "parada" in normalized or "conex" in normalized:
        return "1 ESCALA"
    return ""


def normalize_passenger_label(adults=0, children=0, infants=0):
    return passenger_summary(int(adults or 0), int(children or 0), int(infants or 0))


def choose_best_candidate(candidates):
    return max(candidates or [], key=lambda item: (item.get("confidence", 0), item.get("score", 0)), default=None)


def extract_times(value):
    return [normalize_time(time) for time in re.findall(r"\b\d{1,2}:\d{2}\b", value or "")]
