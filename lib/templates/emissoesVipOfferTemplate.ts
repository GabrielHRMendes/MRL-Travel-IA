import { AIRLINE_LABELS, EmissoesVipCalculations, EmissoesVipData } from "@/types/emissoesVip";
import {
  formatBRL,
  formatBRLNoCents,
  formatDatePtBR,
} from "@/lib/emissoes-vip/calculateQuote";

const WHATSAPP_PHONE = "5537998128584";

function formatRouteType(value: string): string {
  return value.trim() || "DIRETO";
}

function airlineLabel(companhia: EmissoesVipData["companhia"]): string {
  return companhia ? AIRLINE_LABELS[companhia] : "";
}

export function generateEmissoesVipOfferText(
  data: EmissoesVipData,
  calculations: EmissoesVipCalculations,
  currentDate: Date = new Date()
): string {
  const destino = data.destino.trim();
  const origem = data.origem.trim();
  const cidadeDestino = data.cidadeDestino.trim() || destino;
  const today = formatDatePtBR(currentDate);
  const whatsappText = encodeURIComponent(`${cidadeDestino} - ${today}`);
  const whatsappUrl = `https://api.whatsapp.com/send?text=${whatsappText}&phone=${WHATSAPP_PHONE}`;
  const parcelamento = calculations.valorParcela
    ? ` em até 10x de ${formatBRL(calculations.valorParcela)}`
    : "";
  const isOneWay = data.tripType === "one_way";
  const tripLabel = isOneWay ? "somente ida" : "ida e volta";
  const returnDateLine = isOneWay
    ? ""
    : `\n🗓 Data de volta: ${formatDatePtBR(data.dataVolta, currentDate)}\n`;
  const returnFlightLine = isOneWay
    ? ""
    : `\n🛬 ${data.aeroportoOrigemVolta} ${data.horarioVoltaSaida} - ${data.aeroportoDestinoVolta} ${data.horarioVoltaChegada} (${formatRouteType(data.tipoVolta)})\n`;

  return `${destino} por ${formatBRLNoCents(calculations.valorFinal)} ${tripLabel} 🏝

${origem} ✈ ${destino}

✈ ${airlineLabel(data.companhia)}

🗓 Data de Ida: ${formatDatePtBR(data.dataIda, currentDate)}
${returnDateLine}

🛫 ${data.aeroportoOrigemIda} ${data.horarioIdaSaida} - ${data.aeroportoDestinoIda} ${data.horarioIdaChegada} (${formatRouteType(data.tipoIda)})
${returnFlightLine}

💰 ${formatBRLNoCents(calculations.valorFinal)}${parcelamento} ${tripLabel} por pessoa!

Responda essa mensagem em particular ou chame nossa equipe no link: ⤵

${whatsappUrl}

🚨 Valores e disponibilidade podem mudar a qualquer momento!

💬 Quer viajar em outro mês? Me chama no PV que vejo as melhores opções pra você! 😉

Se conhece alguém sonhando com essa viagem, compartilha essa oferta com ela! ✈️💙

📲 Nos siga no Instagram: https://instagram.com/mrltravel`;
}

export function validateEmissoesVipData(data: EmissoesVipData): string | null {
  const requiredFields = [
    data.companhia,
    data.destino,
    data.origem,
    data.dataIda,
    data.aeroportoOrigemIda,
    data.horarioIdaSaida,
    data.aeroportoDestinoIda,
    data.horarioIdaChegada,
  ];
  const returnFields = [
    data.dataVolta,
    data.aeroportoOrigemVolta,
    data.horarioVoltaSaida,
    data.aeroportoDestinoVolta,
    data.horarioVoltaChegada,
  ];
  const fieldsToValidate =
    data.tripType === "one_way" ? requiredFields : [...requiredFields, ...returnFields];

  if (
    fieldsToValidate.some((field) => !String(field).trim()) ||
    data.milhas <= 0 ||
    data.taxa <= 0 ||
    data.cpm <= 0
  ) {
    return "Preencha os campos obrigatórios antes de gerar a oferta.";
  }

  return null;
}
