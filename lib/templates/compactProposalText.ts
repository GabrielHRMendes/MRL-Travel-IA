import type { VisualProposalData } from "@/types/proposal";
import { normalizeVisualProposalPrice } from "@/lib/proposal/discountPricing";

function flightLine(flight: VisualProposalData["flights"][number]) {
  return `${flight.type}: ${flight.origin} ${flight.originTime} -> ${flight.destination} ${flight.destinationTime} | ${flight.stops}`;
}

export function generateCompactProposalText(data: VisualProposalData) {
  const pricing = normalizeVisualProposalPrice(data.price);
  const total = data.price.total || pricing.finalFormatted;
  const lines = [
    `PROPOSTA DE VIAGEM - ${data.agencyName}`,
    "",
    `Destino: ${data.destination}`,
    `Período: ${data.period}`,
    `Passageiros: ${data.passengers}`,
    "",
    ...data.flights.map(flightLine),
  ];

  if (data.hotel) {
    lines.push(
      "",
      `Hotel: ${data.hotel.name}`,
      `Quarto: ${data.hotel.room}`,
      `Alimentação: ${data.hotel.mealPlan}`,
      `Noites: ${data.hotel.nights || "A confirmar"}`
    );

    if (data.hotel.eventDistanceLabel) {
      lines.push(`Distância até o evento: ${data.hotel.eventDistanceLabel}`);
    }
  }

  if (data.includedItems.length > 0) {
    lines.push("", `Incluso: ${data.includedItems.join(", ")}`);
  }

  if (pricing.showDiscountBlock) {
    lines.push(
      "",
      data.price.promotionLabel || "Cupom de desconto aplicado",
      `De: ${pricing.originalFormatted}`,
      `Por: ${pricing.promotionalFormatted || total}`
    );
  } else {
    lines.push("", `Valor total: ${total}`);
  }

  if (data.price.pricePerPersonLabel) {
    lines.push(
      `Valor por pessoa: ${data.price.pricePerPersonLabel}`,
      `Base: ${data.price.payingPassengers || 0} pagante${
        data.price.payingPassengers === 1 ? "" : "s"
      }`
    );
    if (data.price.passengerBreakdownLabel) {
      lines.push(data.price.passengerBreakdownLabel);
    }
  }

  if (data.price.installments) {
    lines.push(`Parcelamento: ${data.price.installments}`);
  }

  if (data.notes?.length) {
    lines.push("", ...data.notes);
  }

  return lines.join("\n");
}
