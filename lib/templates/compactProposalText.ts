import type { VisualProposalData } from "@/types/proposal";

function flightLine(flight: VisualProposalData["flights"][number]) {
  return `${flight.type}: ${flight.origin} ${flight.originTime} -> ${flight.destination} ${flight.destinationTime} | ${flight.stops}`;
}

export function generateCompactProposalText(data: VisualProposalData) {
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
  }

  if (data.includedItems.length > 0) {
    lines.push("", `Incluso: ${data.includedItems.join(", ")}`);
  }

  lines.push("", `Valor total: ${data.price.total}`);

  if (data.price.installments) {
    lines.push(`Parcelamento: ${data.price.installments}`);
  }

  if (data.notes?.length) {
    lines.push("", ...data.notes);
  }

  return lines.join("\n");
}
