from parsers.miles_quotes.azul_parser import parse_azul_miles_quote
from parsers.miles_quotes.common import DEFAULT_CPM_BY_AIRLINE, normalize_airline_mode
from parsers.miles_quotes.company_detector import (
    detect_airline,
    detect_travel_miles_source_type,
)
from parsers.miles_quotes.latam_parser import parse_latam_miles_quote
from parsers.miles_quotes.miles_quote_orchestrator import (
    parse_company_miles_quote,
    parse_emissoes_vip_multisource,
)
from parsers.miles_quotes.smiles_gol_parser import parse_smiles_gol_quote


__all__ = [
    "DEFAULT_CPM_BY_AIRLINE",
    "detect_airline",
    "detect_travel_miles_source_type",
    "normalize_airline_mode",
    "parse_company_miles_quote",
    "parse_emissoes_vip_multisource",
    "parse_latam_miles_quote",
    "parse_azul_miles_quote",
    "parse_smiles_gol_quote",
]
