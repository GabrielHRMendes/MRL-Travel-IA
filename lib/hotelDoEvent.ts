export type EventDistanceUnit = "m" | "km";

export type EventQuoteFields = {
  isEventQuote?: boolean;
  eventDistanceValue?: number | null;
  eventDistanceUnit?: EventDistanceUnit;
};

export function parsePositiveDistance(value: string | number | null | undefined) {
  const text = String(value ?? "").trim().replace(",", ".");
  if (!text) return null;

  const amount = Number(text);
  return Number.isFinite(amount) && amount > 0 ? amount : null;
}

export function formatEventDistanceLabel(data: EventQuoteFields): string {
  if (!data.isEventQuote) return "";

  const distance = parsePositiveDistance(data.eventDistanceValue);
  if (distance === null) return "";

  const formatted = new Intl.NumberFormat("pt-BR", {
    maximumFractionDigits: 2,
  }).format(distance);

  if ((data.eventDistanceUnit || "m") === "km") {
    return `${formatted} km`;
  }

  return `${formatted} ${distance === 1 ? "metro" : "metros"}`;
}
