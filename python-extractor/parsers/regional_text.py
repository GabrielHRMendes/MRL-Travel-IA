from utils.text import normalize_spaces


MILES_REGION_ORDER = {
    "azul_miles": [
        "financial_summary_top_right",
        "outbound_flight_block",
        "return_flight_block",
    ],
    "latam_miles": [
        "top_search_header",
        "outbound_card",
        "return_card",
        "footer_total_summary",
    ],
    "smiles_gol_miles": [
        "outbound_flight_block",
        "return_flight_block_if_present",
        "taxes_block",
        "order_summary_block",
    ],
}

BUDGET_REGION_ORDER = [
    "package_details_region",
    "financial_summary_region",
    "promo_summary_region",
]

HOTEL_DO_REGION_ORDER = [
    "lodging_region",
    "transfer_region",
    "value_region",
    "flight_region",
]


def normalize_regions(regions):
    if isinstance(regions, dict):
        return {
            key: value.get("text", "") if isinstance(value, dict) else str(value or "")
            for key, value in regions.items()
        }

    if isinstance(regions, list):
        normalized = {}
        for item in regions:
            if not isinstance(item, dict):
                continue
            name = item.get("name") or item.get("region") or item.get("id")
            if name:
                normalized[name] = item.get("text", "")
        return normalized

    return {}


def region_text(regions, names):
    normalized = normalize_regions(regions)
    parts = []

    for name in names:
        text = normalize_spaces(normalized.get(name, ""))
        if text:
            parts.append(text)

    return "\n\n".join(parts)


def annotated_region_text(regions, order=None):
    normalized = normalize_regions(regions)
    names = order or list(normalized.keys())
    parts = []

    for name in names:
        text = normalize_spaces(normalized.get(name, ""))
        if text:
            parts.append(f"--- REGION: {name} ---\n{text}")

    return "\n\n".join(parts)


def parser_text_for_item(item, order=None):
    if not isinstance(item, dict):
        return str(item or "")

    regions_text = annotated_region_text(item.get("regions") or {}, order=order)
    raw_text = item.get("raw_text", "")

    return "\n\n".join(part for part in [regions_text, raw_text] if part)


def combined_parser_text(items, message="", order=None):
    parts = [parser_text_for_item(item, order=order) for item in items or []]
    if message:
        parts.append(message)
    return "\n\n".join(part for part in parts if part)


def merge_regions_from_items(items):
    merged = {}
    for item in items or []:
        if not isinstance(item, dict):
            continue
        for name, text in normalize_regions(item.get("regions") or {}).items():
            if text and not merged.get(name):
                merged[name] = text
    return merged


def region_debug_from_items(items):
    regions = []
    for item in items or []:
        if not isinstance(item, dict):
            continue
        filename = item.get("filename", "texto")
        for name, text in normalize_regions(item.get("regions") or {}).items():
            regions.append(
                {
                    "filename": filename,
                    "name": name,
                    "text": text,
                    "chars": len(text or ""),
                }
            )
    return regions
