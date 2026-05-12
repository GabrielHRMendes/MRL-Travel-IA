import type { BudgetData, FlightInfo } from "@/types/budget";
import type { HotelDoData } from "@/types/hotelDo";
import type {
  IncludedItem,
  IncludedItemKey,
  VisualProposalData,
  VisualProposalFlight,
  VisualProposalHotel,
} from "@/types/proposal";
import { calculateNightsFromPeriod } from "./dateUtils";
import { cleanDisplayText, normalizeMealPlan } from "./proposalTextSanitizer";

const visualProposalRequiredMessage =
  "Preencha os campos obrigatórios antes de gerar a proposta visual.";

function clean(value?: string | number) {
  return cleanDisplayText(String(value ?? ""));
}

function getPassengerLabel(count: number) {
  if (!count) return "";
  return count === 1 ? "1 passageiro" : `${count} passageiros`;
}

function mapFlight(
  type: VisualProposalFlight["type"],
  flight: FlightInfo,
  fallbackAirline: string
): VisualProposalFlight {
  return {
    type,
    airline: clean(flight.airline) || fallbackAirline || "Companhia a confirmar",
    date: clean(flight.date),
    origin: clean(flight.origin),
    originTime: clean(flight.originTime),
    destination: clean(flight.destination),
    destinationTime: clean(flight.destinationTime),
    stops: clean(flight.stops) || "Direto",
  };
}

function mapHotel(data: BudgetData): VisualProposalHotel | undefined {
  const hasHotelInfo =
    clean(data.hotel) || clean(data.room) || clean(data.mealPlan);

  if (!hasHotelInfo) {
    return undefined;
  }

  const nights = calculateNightsFromPeriod(data.period);

  return {
    name: clean(data.hotel),
    room: clean(data.room),
    mealPlan: normalizeMealPlan(data.mealPlan),
    nights: nights ? `${nights} noites` : "A confirmar",
  };
}

function mapHotelDoHotel(data: HotelDoData): VisualProposalHotel | undefined {
  const hasHotelInfo =
    clean(data.hotel) || clean(data.quarto) || clean(data.alimentacao);

  if (!hasHotelInfo) {
    return undefined;
  }

  const nights = calculateNightsFromPeriod(data.periodo);

  return {
    name: clean(data.hotel),
    room: clean(data.quarto),
    mealPlan: normalizeMealPlan(data.alimentacao),
    nights: nights ? `${nights} noites` : "A confirmar",
  };
}

function itemLabelForBudget(item: IncludedItem, data: BudgetData) {
  const mealPlan = normalizeMealPlan(data.mealPlan);
  const labels: Partial<Record<IncludedItemKey, string>> = {
    carry_on: clean(data.carryOnBags)
      ? `Bagagem de mão (10kg): ${clean(data.carryOnBags)}`
      : item.label,
    personal_item: clean(data.personalItems)
      ? `Mochila ou bolsa: ${clean(data.personalItems)}`
      : item.label,
    breakfast: mealPlan || item.label,
  };

  return cleanDisplayText(labels[item.key] || item.label);
}

function itemLabelForHotelDo(item: IncludedItem, data: HotelDoData) {
  const passengers = data.quantidade_passageiros || 0;
  const mealPlan = normalizeMealPlan(data.alimentacao);
  const labels: Partial<Record<IncludedItemKey, string>> = {
    carry_on: passengers
      ? `Bagagem de mão (10kg): ${passengers}`
      : item.label,
    personal_item: passengers ? `Mochila ou bolsa: ${passengers}` : item.label,
    breakfast: mealPlan || item.label,
  };

  return cleanDisplayText(labels[item.key] || item.label);
}

function uniqueItems(items: string[]) {
  return Array.from(new Set(items.filter(Boolean)));
}

function buildBudgetIncludedItems(
  data: BudgetData,
  includedItems?: IncludedItem[]
) {
  const mealPlan = normalizeMealPlan(data.mealPlan);

  if (includedItems) {
    return uniqueItems(
      includedItems
        .filter((item) => item.enabled)
        .map((item) => itemLabelForBudget(item, data))
    );
  }

  return [
    "Passagem aérea",
    clean(data.hotel) ? "Hospedagem" : "",
    "Taxas de embarque",
    clean(data.carryOnBags)
      ? `Bagagem de mão (10kg): ${clean(data.carryOnBags)}`
      : "Bagagem de mão",
    clean(data.personalItems)
      ? `Mochila ou bolsa: ${clean(data.personalItems)}`
      : "Mochila ou bolsa",
    mealPlan,
    data.transferIncluded ? "Transfer" : "",
  ]
    .filter((item): item is string => Boolean(item))
    .map((item) => cleanDisplayText(item));
}

function buildHotelDoIncludedItems(
  data: HotelDoData,
  includedItems?: IncludedItem[]
) {
  const mealPlan = normalizeMealPlan(data.alimentacao);

  if (includedItems) {
    return uniqueItems(
      includedItems
        .filter((item) => item.enabled)
        .map((item) => itemLabelForHotelDo(item, data))
    );
  }

  return [
    "Passagem aérea",
    clean(data.hotel) ? "Hospedagem" : "",
    "Taxas de embarque",
    data.quantidade_passageiros
      ? `Bagagem de mão (10kg): ${data.quantidade_passageiros}`
      : "Bagagem de mão",
    data.quantidade_passageiros
      ? `Mochila ou bolsa: ${data.quantidade_passageiros}`
      : "Mochila ou bolsa",
    mealPlan,
    data.translado_incluso ? "Transfer" : "",
  ]
    .filter((item): item is string => Boolean(item))
    .map((item) => cleanDisplayText(item));
}

function isFlightIncomplete(flight: FlightInfo) {
  return (
    !clean(flight.origin) ||
    !clean(flight.originTime) ||
    !clean(flight.destination) ||
    !clean(flight.destinationTime)
  );
}

function isHotelDoFlightIncomplete(data: HotelDoData, direction: "ida" | "volta") {
  if (direction === "ida") {
    return (
      !clean(data.origem_ida) ||
      !clean(data.horario_saida_ida) ||
      !clean(data.destino_ida) ||
      !clean(data.horario_chegada_ida)
    );
  }

  return (
    !clean(data.origem_volta) ||
    !clean(data.horario_saida_volta) ||
    !clean(data.destino_volta) ||
    !clean(data.horario_chegada_volta)
  );
}

export function validateBudgetForVisualProposal(
  data: BudgetData
): string | null {
  if (
    !clean(data.destination) ||
    !clean(data.period) ||
    !clean(data.passengers) ||
    isFlightIncomplete(data.outboundFlight) ||
    isFlightIncomplete(data.returnFlight) ||
    !clean(data.totalPrice)
  ) {
    return visualProposalRequiredMessage;
  }

  const hasLodgingFields =
    clean(data.hotel) || clean(data.room) || clean(data.mealPlan);

  if (hasLodgingFields && !clean(data.hotel)) {
    return visualProposalRequiredMessage;
  }

  return null;
}

export function validateHotelDoForVisualProposal(
  data: HotelDoData
): string | null {
  if (
    !clean(data.destino) ||
    !clean(data.periodo) ||
    !data.quantidade_passageiros ||
    isHotelDoFlightIncomplete(data, "ida") ||
    isHotelDoFlightIncomplete(data, "volta") ||
    !clean(data.valor_total)
  ) {
    return visualProposalRequiredMessage;
  }

  const hasLodgingFields =
    clean(data.hotel) || clean(data.quarto) || clean(data.alimentacao);

  if (hasLodgingFields && !clean(data.hotel)) {
    return visualProposalRequiredMessage;
  }

  return null;
}

export function mapBudgetToVisualProposal(
  data: BudgetData,
  includedItems?: IncludedItem[]
): VisualProposalData {
  const airline = clean(data.airline) || "Companhia a confirmar";

  return {
    agencyName: "MRL Travel",
    title: "PROPOSTA DE VIAGEM",
    destination: clean(data.destination),
    period: clean(data.period),
    passengers: clean(data.passengers),
    proposalTemplate: "compact",
    flights: [
      mapFlight("IDA", data.outboundFlight, airline),
      mapFlight("VOLTA", data.returnFlight, airline),
    ],
    hotel: mapHotel(data),
    includedItems: buildBudgetIncludedItems(data, includedItems),
    price: {
      total: clean(data.totalPrice),
      installments: "10x sem juros no cartão",
      cashLabel: "Melhor opção",
      cardLabel: "Parcelamento no cartão",
    },
    notes: [
      "Cotação sujeita a alteração",
      "Tarifa não reembolsável e alterável mediante custo",
    ].map((note) => cleanDisplayText(note)),
  };
}

export function mapHotelDoToVisualProposal(
  data: HotelDoData,
  includedItems?: IncludedItem[]
): VisualProposalData {
  const airline = clean(data.airline) || "Companhia a confirmar";

  return {
    agencyName: "MRL Travel",
    title: "PROPOSTA DE VIAGEM",
    destination: clean(data.destino),
    period: clean(data.periodo),
    passengers: getPassengerLabel(data.quantidade_passageiros),
    proposalTemplate: "compact",
    flights: [
      {
        type: "IDA",
        airline:
          clean(data.airline_ida) || airline || "Companhia a confirmar",
        date: clean(data.data_ida),
        origin: clean(data.origem_ida),
        originTime: clean(data.horario_saida_ida),
        destination: clean(data.destino_ida),
        destinationTime: clean(data.horario_chegada_ida),
        stops: clean(data.tipo_voo_ida) || "Direto",
      },
      {
        type: "VOLTA",
        airline:
          clean(data.airline_volta) || airline || "Companhia a confirmar",
        date: clean(data.data_volta),
        origin: clean(data.origem_volta),
        originTime: clean(data.horario_saida_volta),
        destination: clean(data.destino_volta),
        destinationTime: clean(data.horario_chegada_volta),
        stops: clean(data.tipo_voo_volta) || "Direto",
      },
    ],
    hotel: mapHotelDoHotel(data),
    includedItems: buildHotelDoIncludedItems(data, includedItems),
    price: {
      total: clean(data.valor_total),
      installments: `${data.parcelas || 10}x sem juros no cartão`,
      cashLabel: "Melhor opção",
      cardLabel: "Parcelamento no cartão",
    },
    notes: [
      "Cotação sujeita a alteração",
      "Tarifa não reembolsável e alterável mediante custo",
    ].map((note) => cleanDisplayText(note)),
  };
}
