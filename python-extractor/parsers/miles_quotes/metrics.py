from parsers.miles_quotes.diagnostics import FIELD_GROUPS, is_present


def normalize_metric_value(value):
    if isinstance(value, float):
        return round(value, 2)

    if isinstance(value, str):
        return value.strip()

    return value


def field_matches(parsed, expected, field):
    expected_value = expected.get(field)

    if not is_present(expected_value):
        return True

    return normalize_metric_value(parsed.get(field)) == normalize_metric_value(expected_value)


def evaluate_case(parsed, expected):
    return {
        group: all(field_matches(parsed, expected, field) for field in fields)
        for group, fields in FIELD_GROUPS.items()
    }


def percent(successes, total):
    if total <= 0:
        return "0%"

    return f"{round((successes / total) * 100)}%"


def calculate_assertiveness(cases):
    by_case = {}
    company_totals = {}
    field_totals = {
        field_group: {"success": 0, "total": 0}
        for field_group in FIELD_GROUPS
    }

    for case in cases:
        name = case.get("name") or case.get("source_type") or "case"
        company = case.get("company") or case.get("companhia") or "unknown"
        parsed = case.get("parsed", {})
        expected = case.get("expected", {})
        result = evaluate_case(parsed, expected)

        by_case[name] = {
            field_group: "100%" if matched else "0%"
            for field_group, matched in result.items()
        }

        company_bucket = company_totals.setdefault(
            company.lower(),
            {
                field_group: {"success": 0, "total": 0}
                for field_group in FIELD_GROUPS
            },
        )

        for field_group, matched in result.items():
            company_bucket[field_group]["success"] += 1 if matched else 0
            company_bucket[field_group]["total"] += 1
            field_totals[field_group]["success"] += 1 if matched else 0
            field_totals[field_group]["total"] += 1

    by_company = {
        company: {
            field_group: percent(values["success"], values["total"])
            for field_group, values in totals.items()
        }
        for company, totals in company_totals.items()
    }

    by_field = {
        field_group: percent(values["success"], values["total"])
        for field_group, values in field_totals.items()
    }

    return {
        "by_case": by_case,
        "by_company": by_company,
        "by_field": by_field,
    }
