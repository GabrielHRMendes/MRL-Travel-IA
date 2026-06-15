import type { BudgetData, FlightInfo } from "@/types/budget";
import type { HotelDoData } from "@/types/hotelDo";
import type {
  IncludedItem,
  IncludedItemKey,
  VisualProposalData,
  VisualProposalFlight,
  VisualProposalHotel,
} from "@/types/proposal";
import { passengerLabelWithFallback } from "@/lib/passengers";
import { formatCurrencyBRL } from "@/lib/currency";
import { formatEventDistanceLabel } from "@/lib/hotelDoEvent";
import { calculateNightsFromPeriod } from "./dateUtils";
import { normalizeProposalPricing } from "./discountPricing";
import {
  calculatePerPersonPrice,
  selectBudgetTotalForPerPerson,
  selectHotelDoTotalForPerPerson,
} from "./perPersonPricing";
import { cleanDisplayText, normalizeMealPlan } from "./proposalTextSanitizer";

const visualProposalRequiredMessage =
  "Preencha os campos obrigatórios antes de gerar a proposta visual.";

function clean(value?: string | number) {
  return cleanDisplayText(String(value ?? ""));
}

function budgetPricing(data: BudgetData) {
  return normalizeProposalPricing({
    usedDiscountCoupon: data.usedDiscountCoupon,
    usedCouponDiscount: data.usedCouponDiscount,
    couponCode: data.couponCode,
    dePrice: data.dePrice,
    porPrice: data.porPrice,
    totalPrice: data.totalPrice,
  });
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
  const eventDistanceLabel = formatEventDistanceLabel(data);

  return {
    name: clean(data.hotel),
    room: clean(data.quarto),
    mealPlan: normalizeMealPlan(data.alimentacao),
    nights: nights ? `${nights} noites` : "A confirmar",
    eventDistanceLabel: eventDistanceLabel || undefined,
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
  const eligiblePassengers =
    data.adultsCount + data.childrenCount || data.quantidade_passageiros || 0;
  const carryOnBags = data.carryOnBags || String(eligiblePassengers || "");
  const personalItems = data.personalItems || String(eligiblePassengers || "");
  const mealPlan = normalizeMealPlan(data.alimentacao);
  const labels: Partial<Record<IncludedItemKey, string>> = {
    carry_on: carryOnBags
      ? `Bagagem de mão (10kg): ${carryOnBags}`
      : item.label,
    personal_item: personalItems ? `Mochila ou bolsa: ${personalItems}` : item.label,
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
    (data.carryOnBags || data.quantidade_passageiros)
      ? `Bagagem de mão (10kg): ${data.carryOnBags || data.quantidade_passageiros}`
      : "Bagagem de mão",
    (data.personalItems || data.quantidade_passageiros)
      ? `Mochila ou bolsa: ${data.personalItems || data.quantidade_passageiros}`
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
    !passengerLabelWithFallback(data, data.passengersLabel, data.passengers) ||
    isFlightIncomplete(data.outboundFlight) ||
    isFlightIncomplete(data.returnFlight) ||
    !budgetPricing(data).finalFormatted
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
    !formatCurrencyBRL(data.valor_total)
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
  const pricing = budgetPricing(data);
  const perPerson = calculatePerPersonPrice({
    totalPrice: selectBudgetTotalForPerPerson({
      porPrice: data.porPrice,
      totalPrice: data.totalPrice,
    }),
    adultsCount: data.adultsCount,
    childrenCount: data.childrenCount,
    infantsCount: data.infantsCount,
  });

  return {
    agencyName: "MRL Travel",
    title: "PROPOSTA DE VIAGEM",
    destination: clean(data.destination),
    period: clean(data.period),
    passengers: clean(
      passengerLabelWithFallback(data, data.passengersLabel, data.passengers)
    ),
    proposalTemplate: "compact",
    flights: [
      mapFlight("IDA", data.outboundFlight, airline),
      mapFlight("VOLTA", data.returnFlight, airline),
    ],
    hotel: mapHotel(data),
    includedItems: buildBudgetIncludedItems(data, includedItems),
    price: {
      total: clean(pricing.finalFormatted),
      originalTotal: pricing.showDiscountBlock
        ? clean(pricing.originalFormatted)
        : undefined,
      promotionalTotal: clean(pricing.promotionalFormatted) || undefined,
      dePrice: pricing.originalAmount,
      porPrice: pricing.promotionalAmount,
      originalPrice: pricing.originalAmount,
      promotionalPrice: pricing.promotionalAmount,
      usedDiscountCoupon: pricing.usedDiscountCoupon,
      couponCode: pricing.couponCode || undefined,
      hasDiscountCoupon: pricing.showDiscountBlock,
      promotionLabel: pricing.showDiscountBlock
        ? data.couponCode
          ? `Cupom ${clean(data.couponCode)} aplicado`
          : "Cupom de desconto aplicado"
        : undefined,
      installments: "10x sem juros no cartão",
      cashLabel: "Melhor opção",
      cardLabel: "Parcelamento no cartão",
      payingPassengers: perPerson.payingPassengers,
      nonPayingInfants: perPerson.nonPayingInfants,
      pricePerPerson: perPerson.pricePerPerson,
      pricePerPersonLabel: perPerson.pricePerPersonLabel,
      passengerBreakdownLabel: perPerson.passengerBreakdownLabel,
      perPersonWarning: perPerson.warning,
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
  const perPerson = calculatePerPersonPrice({
    totalPrice: selectHotelDoTotalForPerPerson({
      totalPrice: data.valor_total,
      finalPrice: data.totalPrice,
      manualTotalPrice: (
        data as HotelDoData & { manualTotalPrice?: string | number | null }
      ).manualTotalPrice,
    }),
    adultsCount: data.adultsCount,
    childrenCount: data.childrenCount,
    infantsCount: data.infantsCount,
  });

  return {
    agencyName: "MRL Travel",
    title: "PROPOSTA DE VIAGEM",
    destination: clean(data.destino),
    period: clean(data.periodo),
    passengers:
      passengerLabelWithFallback(data, data.passengersLabel, data.passengers) ||
      getPassengerLabel(data.quantidade_passageiros),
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
      total: clean(formatCurrencyBRL(data.valor_total)),
      installments: `${data.parcelas || 10}x sem juros no cartão`,
      cashLabel: "Melhor opção",
      cardLabel: "Parcelamento no cartão",
      payingPassengers: perPerson.payingPassengers,
      nonPayingInfants: perPerson.nonPayingInfants,
      pricePerPerson: perPerson.pricePerPerson,
      pricePerPersonLabel: perPerson.pricePerPersonLabel,
      passengerBreakdownLabel: perPerson.passengerBreakdownLabel,
      perPersonWarning: perPerson.warning,
    },
    notes: [
      "Cotação sujeita a alteração",
      "Tarifa não reembolsável e alterável mediante custo",
    ].map((note) => cleanDisplayText(note)),
  };
}
