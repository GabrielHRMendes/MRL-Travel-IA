export type PassengerCounts = {
  adultsCount?: number;
  childrenCount?: number;
  infantsCount?: number;
};

function count(value: unknown) {
  const parsed = Number(value);
  return Number.isFinite(parsed) ? Math.max(0, Math.trunc(parsed)) : 0;
}

export function formatPassengersLabel({
  adultsCount,
  childrenCount,
  infantsCount,
}: PassengerCounts) {
  const groups = [
    { value: count(adultsCount), singular: "adulto", plural: "adultos" },
    { value: count(childrenCount), singular: "criança", plural: "crianças" },
    { value: count(infantsCount), singular: "bebê", plural: "bebês" },
  ]
    .filter((group) => group.value > 0)
    .map(
      (group) =>
        `${group.value} ${group.value === 1 ? group.singular : group.plural}`
    );

  if (groups.length < 2) return groups[0] || "";
  if (groups.length === 2) return groups.join(" e ");
  return `${groups.slice(0, -1).join(", ")} e ${groups.at(-1)}`;
}

export function passengerSummary(counts: PassengerCounts) {
  const adultsCount = count(counts.adultsCount);
  const childrenCount = count(counts.childrenCount);
  const infantsCount = count(counts.infantsCount);
  const passengersTotal = adultsCount + childrenCount + infantsCount;
  const baggageEligiblePassengers = adultsCount + childrenCount;

  return {
    adultsCount,
    childrenCount,
    infantsCount,
    passengersTotal,
    passengersLabel: formatPassengersLabel({
      adultsCount,
      childrenCount,
      infantsCount,
    }),
    baggageEligiblePassengers,
  };
}

export function passengerLabelWithFallback(
  counts: PassengerCounts,
  ...fallbacks: Array<string | undefined>
) {
  return (
    formatPassengersLabel(counts) ||
    fallbacks.find((fallback) => Boolean(fallback?.trim()))?.trim() ||
    ""
  );
}
