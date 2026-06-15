def non_negative_count(value):
    try:
        return max(0, int(value or 0))
    except (TypeError, ValueError):
        return 0


def format_passengers_label(adults=0, children=0, infants=0):
    counts = [
        (non_negative_count(adults), "adulto", "adultos"),
        (non_negative_count(children), "criança", "crianças"),
        (non_negative_count(infants), "bebê", "bebês"),
    ]
    parts = [
        f"{count} {singular if count == 1 else plural}"
        for count, singular, plural in counts
        if count
    ]

    if len(parts) <= 1:
        return parts[0] if parts else ""
    if len(parts) == 2:
        return " e ".join(parts)
    return f"{', '.join(parts[:-1])} e {parts[-1]}"


def passenger_summary(adults=0, children=0, infants=0):
    adults_count = non_negative_count(adults)
    children_count = non_negative_count(children)
    infants_count = non_negative_count(infants)
    passengers_total = adults_count + children_count + infants_count
    baggage_eligible = adults_count + children_count
    label = format_passengers_label(adults_count, children_count, infants_count)

    return {
        "adultsCount": adults_count,
        "childrenCount": children_count,
        "infantsCount": infants_count,
        "passengersTotal": passengers_total,
        "passengersCount": passengers_total,
        "passengersLabel": label,
        "passengers": label,
        "carryOnBags": str(baggage_eligible) if baggage_eligible else "",
        "personalItems": str(baggage_eligible) if baggage_eligible else "",
    }
