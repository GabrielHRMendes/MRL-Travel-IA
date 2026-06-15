import { BudgetData, FlightInfo } from "@/types/budget";
import { passengerLabelWithFallback } from "@/lib/passengers";
import { formatCurrencyBRL, parseCurrencyInput } from "@/lib/currency";

function valueOrDefault(value: string, fallback = "") {
  return value && value.trim() ? value.trim() : fallback;
}

function formatBudgetPrice(value: unknown) {
  return formatCurrencyBRL(value as string | number | null | undefined);
}

function numericBudgetPrice(value: unknown) {
  return parseCurrencyInput(value as string | number | null | undefined);
}

function flightLine(label: "IDA" | "VOLTA", icon: string, flight: FlightInfo) {
  const stops = valueOrDefault(flight.stops, "DIRETO");

  return `${icon} *${label}:* ${flight.date} | ${flight.origin} ${flight.originTime} → ${flight.destination} ${flight.destinationTime} | ${stops}`;
}

export function generateBudgetMessage(data: BudgetData): string {
  const lines: string[] = [];
  const passengers = passengerLabelWithFallback(
    data,
    data.passengersLabel,
    data.passengers
  );

  lines.push(`*Destino:* ${data.destination}`);
  lines.push("");
  lines.push(`*Período:* ${data.period}`);
  lines.push("");
  lines.push(`👤 ${passengers}`);
  lines.push("");
  lines.push("Os itens abaixo já estão inclusos");
  lines.push("");
  lines.push("> ✈️ *Taxas de embarque*");
  lines.push(`> 🛄 *Bagagem de mão (10kg): ${data.carryOnBags}*`);
  lines.push(`> 🎒 *Mochila ou bolsa: ${data.personalItems}*`);
  lines.push("");
  lines.push(flightLine("IDA", "🛫", data.outboundFlight));
  lines.push(flightLine("VOLTA", "🛬", data.returnFlight));
  lines.push("");
  lines.push(`🏨 *Hospedagem:* ${data.hotel}`);
  lines.push("");
  lines.push(`☕ *Alimentação:* ${data.mealPlan}`);
  lines.push("");
  lines.push(`🛌 *Quarto:* ${data.room}`);
  lines.push("");

  if (data.transferIncluded) {
    lines.push("🚌 Translado Ida e Volta incluso.");
    lines.push("");
  }

  const dePrice = formatBudgetPrice(data.dePrice);
  const porPrice =
    formatBudgetPrice(data.porPrice) || formatBudgetPrice(data.totalPrice);
  const originalAmount = numericBudgetPrice(data.dePrice);
  const promotionalAmount = numericBudgetPrice(data.porPrice);
  const hasValidCouponDiscount =
    (data.usedDiscountCoupon || data.usedCouponDiscount) &&
    originalAmount !== null &&
    promotionalAmount !== null &&
    originalAmount > promotionalAmount;

  lines.push("💰💳 Condição promocional:");
  lines.push("");

  if (hasValidCouponDiscount && dePrice && porPrice) {
    lines.push(
      data.couponCode
        ? `Cupom aplicado: *${data.couponCode}*`
        : "Cupom de desconto aplicado"
    );
    lines.push(`De: ~${dePrice}~`);
    lines.push(`Por: *${porPrice} em até 10x sem juros no cartão de crédito*`);
  } else {
    lines.push(
      `Por: *${porPrice} em até 10x sem juros no cartão de crédito*`
    );
  }
  lines.push("");
  lines.push("> • Parcelamento no boleto sujeito a análise de crédito");
  lines.push("");
  lines.push("❗️Cotação sujeita a alteração");
  lines.push("⚠️ Bilhete com tarifa não reembolsável e alterável mediante custo");

  if (data.mode === "GRUPO") {
    lines.push("");
    lines.push("Responda essa mensagem em particular ou chame nossa equipe no link: ⤵");
    lines.push("");
    const destEnc = data.destination.replace(/\s+/g, "%20");
    lines.push(
      `https://api.whatsapp.com/send?text=${destEnc}%20-%20${data.postDate || ""}&phone=5537998128584`
    );
    lines.push("");
    lines.push(
      "Se conhece alguém sonhando com essa viagem, compartilha essa oferta com ela! ✈️💙"
    );
    lines.push("");
    lines.push("📲 *Nos siga no Instagram:*");
    lines.push("https://instagram.com/mrltravel");
  }

  return lines.join("\n");
}

export function validateBudgetData(data: BudgetData): string | null {
  const missing: string[] = [];
  const outbound = data.outboundFlight;
  const returnFlightData = data.returnFlight;

  if (!data.destination.trim()) missing.push("Destino");
  if (!data.period.trim()) missing.push("Período");
  if (!passengerLabelWithFallback(data, data.passengersLabel, data.passengers)) {
    missing.push("Passageiros");
  }
  if (!outbound.origin.trim()) missing.push("Origem da ida");
  if (!outbound.destination.trim()) missing.push("Destino da ida");
  if (!outbound.originTime.trim()) missing.push("Horário de saída da ida");
  if (!outbound.destinationTime.trim()) missing.push("Horário de chegada da ida");
  if (!returnFlightData.origin.trim()) missing.push("Origem da volta");
  if (!returnFlightData.destination.trim()) missing.push("Destino da volta");
  if (!returnFlightData.originTime.trim()) missing.push("Horário de saída da volta");
  if (!returnFlightData.destinationTime.trim()) {
    missing.push("Horário de chegada da volta");
  }
  if (!data.hotel.trim()) missing.push("Hotel");
  if (!data.mealPlan.trim()) missing.push("Alimentação");
  if (!data.room.trim()) missing.push("Quarto");
  if (data.mode === "GRUPO" && !data.postDate?.trim()) {
    missing.push("Data da postagem");
  }

  if (missing.length > 0) {
    return `Preencha os campos obrigatórios antes de gerar a mensagem: ${missing.join(", ")}.`;
  }

  if (!formatBudgetPrice(data.totalPrice) && !formatBudgetPrice(data.porPrice)) {
    return "Preencha o valor total antes de gerar a mensagem.";
  }

  return null;
}
