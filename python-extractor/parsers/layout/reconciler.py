def value_present(value):
    if isinstance(value, str):
        return bool(value.strip())
    if isinstance(value, bool):
        return value
    if isinstance(value, (int, float)):
        return value != 0
    if isinstance(value, dict):
        return any(value_present(item) for item in value.values())
    if isinstance(value, list):
        return bool(value)
    return value is not None


def prevent_overwrite_with_empty(current_value, incoming_value):
    return value_present(current_value) and not value_present(incoming_value)


def reconcile_extracted_fields(semantic_result, legacy_result):
    result = dict(legacy_result or {})
    debug = {
        "fieldsExtracted": [],
        "fieldsFromFallback": [],
        "discardedCandidates": [],
        "confidenceByField": {},
    }
    for field, semantic_value in (semantic_result or {}).items():
        if field.startswith("_"):
            continue
        legacy_value = result.get(field)
        if value_present(semantic_value):
            result[field] = semantic_value
            debug["fieldsExtracted"].append(field)
            debug["confidenceByField"][field] = (
                (semantic_result.get("_confidence") or {}).get(field, 0.9)
                if isinstance(semantic_result, dict)
                else 0.9
            )
        elif value_present(legacy_value):
            debug["fieldsFromFallback"].append(field)
        elif prevent_overwrite_with_empty(legacy_value, semantic_value):
            debug["discardedCandidates"].append(
                {
                    "field": field,
                    "reason": "Semantic candidate empty; preserved legacy value.",
                }
            )
    for field, legacy_value in (legacy_result or {}).items():
        if field.startswith("_") or field in (semantic_result or {}):
            continue
        if value_present(legacy_value):
            debug["fieldsFromFallback"].append(field)
    result["_semantic_reconciliation"] = debug
    return result
