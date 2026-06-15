import json
import unittest
from pathlib import Path

from parsers.emissoes_vip_parser import parse_company_miles_quote
from parsers.miles_quotes.diagnostics import (
    STATUS_FOUND,
    STATUS_FRONTEND_MAPPING_MISS,
    STATUS_LOW_CONFIDENCE_OCR,
    STATUS_OCR_MISS,
    STATUS_PARSER_MISS,
    build_extraction_debug,
    classify_field_status,
)
from parsers.miles_quotes.metrics import calculate_assertiveness, evaluate_case


FIXTURE_DIR = Path(__file__).parent / "fixtures" / "emissoes_vip"
REQUIRED_FIELDS = [
    "origem",
    "destino",
    "data_ida",
    "data_volta",
    "horario_ida_saida",
    "horario_ida_chegada",
    "horario_volta_saida",
    "horario_volta_chegada",
    "tipo_ida",
    "tipo_volta",
    "milhas",
    "taxa",
]


def load_fixtures():
    fixtures = []
    for path in sorted(FIXTURE_DIR.glob("*.json")):
        with path.open(encoding="utf-8") as handle:
            fixture = json.load(handle)
            fixture["raw_text"] = "\n".join(fixture["raw_text_lines"])
            fixtures.append(fixture)

    return fixtures


class ExtractionDiagnosticsTest(unittest.TestCase):
    def test_real_raw_text_fixtures_match_expected_fields(self):
        for fixture in load_fixtures():
            with self.subTest(fixture=fixture["name"]):
                parsed = parse_company_miles_quote(
                    fixture["raw_text"],
                    airline_mode=fixture["company"],
                )

                for field in REQUIRED_FIELDS:
                    self.assertEqual(parsed[field], fixture["expected"][field], field)

    def test_debug_trace_marks_expected_fields_as_found(self):
        for fixture in load_fixtures():
            with self.subTest(fixture=fixture["name"]):
                parsed = parse_company_miles_quote(
                    fixture["raw_text"],
                    airline_mode=fixture["company"],
                )
                debug = build_extraction_debug(
                    fixture["raw_text"],
                    parsed,
                    raw_texts=[
                        {
                            "filename": f"{fixture['name']}.txt",
                            "raw_text": fixture["raw_text"],
                            "source_type": fixture["source_type"],
                        }
                    ],
                    base_debug=parsed.get("_debug", {}),
                    airline_mode=fixture["company"],
                )

                self.assertEqual(debug["source_type"], fixture["source_type"])
                self.assertTrue(debug["raw_text_original"])
                self.assertTrue(debug["normalized_text"])
                self.assertIn("summary", debug["blocks"])

                for field in REQUIRED_FIELDS:
                    self.assertEqual(
                        debug["field_trace"][field]["status"],
                        STATUS_FOUND,
                        field,
                    )
                    self.assertTrue(debug["field_trace"][field]["parser_found"], field)

    def test_error_classification_names_ocr_parser_frontend_and_low_confidence(self):
        self.assertEqual(
            classify_field_status(raw_present=False, parser_found=False),
            (STATUS_OCR_MISS, "OCR_MISS"),
        )
        self.assertEqual(
            classify_field_status(raw_present=True, parser_found=False),
            (STATUS_PARSER_MISS, "PARSER_MISS"),
        )
        self.assertEqual(
            classify_field_status(
                raw_present=False,
                parser_found=False,
                low_confidence=True,
            ),
            (STATUS_LOW_CONFIDENCE_OCR, "LOW_CONFIDENCE_OCR"),
        )
        self.assertEqual(
            STATUS_FRONTEND_MAPPING_MISS,
            "frontend_mapping_miss",
        )

    def test_metrics_calculate_assertiveness_by_case_company_and_field(self):
        cases = []
        for fixture in load_fixtures():
            parsed = parse_company_miles_quote(
                fixture["raw_text"],
                airline_mode=fixture["company"],
            )
            self.assertTrue(all(evaluate_case(parsed, fixture["expected"]).values()))
            cases.append(
                {
                    "name": fixture["name"],
                    "company": fixture["company"],
                    "parsed": parsed,
                    "expected": fixture["expected"],
                }
            )

        metrics = calculate_assertiveness(cases)

        self.assertEqual(metrics["by_company"]["latam"]["origem"], "100%")
        self.assertEqual(metrics["by_company"]["azul"]["taxa"], "100%")
        self.assertEqual(metrics["by_company"]["smiles_gol"]["milhas"], "100%")
        self.assertEqual(metrics["by_field"]["datas"], "100%")
        self.assertEqual(metrics["by_field"]["horarios"], "100%")


if __name__ == "__main__":
    unittest.main()
