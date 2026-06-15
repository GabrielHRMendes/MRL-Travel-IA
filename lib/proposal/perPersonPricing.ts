import {
  formatCurrencyBRL,
  parseCurrencyInput,
  type CurrencyValue,
} from "@/lib/currency";

type CountValue = number | string | null | undefined;

export type PerPersonPriceInput = {
  totalPrice: CurrencyValue;
  adultsCount?: CountValue;
  childrenCount?: CountValue;
  infantsCount?: CountValue;
};

export type PerPersonPriceResult = {
  payingPassengers: number;
  nonPayingInfants: number;
  pricePerPerson: number | null;
  pricePerPersonLabel: string;
  passengerBreakdownLabel: string;
  warning?: string;
};

function count(value: CountValue) {
  const numeric = Number(value ?? 0);
  return Number.isFinite(numeric) && numeric > 0 ? numeric : 0;
}

function plural(value: number, singular: string, pluralValue: string) {
  return `${value} ${value === 1 ? singular : pluralValue}`;
}

function joinParts(parts: string[]) {
  if (parts.length <= 1) return parts[0] || "";
  if (parts.length === 2) return `${parts[0]} e ${parts[1]}`;
  return `${parts.slice(0, -1).join(", ")} e ${parts[parts.length - 1]}`;
}

function payingPassengerLabel(adultsCount: number, childrenCount: number) {
  return joinParts(
    [
      adultsCount ? plural(adultsCount, "adulto", "adultos") : "",
      childrenCount ? plural(childrenCount, "crian\u00e7a", "crian\u00e7as") : "",
    ].filter(Boolean)
  );
}

function infantObservation(infantsCount: number) {
  if (infantsCount <= 0) return "";
  if (infantsCount === 1) {
    return "1 beb\u00ea n\u00e3o pagante n\u00e3o entra no c\u00e1lculo.";
  }
  return `${infantsCount} beb\u00eas n\u00e3o pagantes n\u00e3o entram no c\u00e1lculo.`;
}

export function calculatePerPersonPrice({
  totalPrice,
  adultsCount,
  childrenCount,
  infantsCount,
}: PerPersonPriceInput): PerPersonPriceResult {
  const total = parseCurrencyInput(totalPrice);
  const adults = count(adultsCount);
  const children = count(childrenCount);
  const infants = count(infantsCount);
  // Criancas sao consideradas pagantes; bebes/infants nao entram no calculo.
  const payingPassengers = adults + children;
  const passengerLabel = payingPassengerLabel(adults, children);
  const observation = infantObservation(infants);
  const passengerBreakdownLabel = [
    passengerLabel ? `Valor dividido entre ${passengerLabel}` : "",
    observation,
  ]
    .filter(Boolean)
    .join(". ");

  if (total === null) {
    return {
      payingPassengers,
      nonPayingInfants: infants,
      pricePerPerson: null,
      pricePerPersonLabel: "",
      passengerBreakdownLabel,
      warning: "Informe o valor total para calcular o valor por pessoa.",
    };
  }

  if (payingPassengers <= 0) {
    return {
      payingPassengers,
      nonPayingInfants: infants,
      pricePerPerson: null,
      pricePerPersonLabel: "",
      passengerBreakdownLabel,
      warning:
        "N\u00e3o foi poss\u00edvel calcular valor por pessoa sem passageiros pagantes.",
    };
  }

  const pricePerPerson = total / payingPassengers;

  return {
    payingPassengers,
    nonPayingInfants: infants,
    pricePerPerson,
    pricePerPersonLabel: formatCurrencyBRL(pricePerPerson),
    passengerBreakdownLabel,
  };
}

export function selectBudgetTotalForPerPerson({
  porPrice,
  finalPrice,
  totalPrice,
}: {
  porPrice?: CurrencyValue;
  finalPrice?: CurrencyValue;
  totalPrice?: CurrencyValue;
}) {
  if (parseCurrencyInput(porPrice) !== null) return porPrice;
  if (parseCurrencyInput(finalPrice) !== null) return finalPrice;
  return totalPrice;
}

export function selectHotelDoTotalForPerPerson({
  totalPrice,
  finalPrice,
  manualTotalPrice,
}: {
  totalPrice?: CurrencyValue;
  finalPrice?: CurrencyValue;
  manualTotalPrice?: CurrencyValue;
}) {
  if (parseCurrencyInput(totalPrice) !== null) return totalPrice;
  if (parseCurrencyInput(finalPrice) !== null) return finalPrice;
  return manualTotalPrice;
}
