import { HotelDoData } from "@/types/hotelDo";

export function validateHotelDoData(data: HotelDoData): string | null {
  const requiredFields = [
    data.destino,
    data.periodo,
    String(data.quantidade_passageiros || ""),
    data.data_ida,
    data.origem_ida,
    data.horario_saida_ida,
    data.destino_ida,
    data.horario_chegada_ida,
    data.data_volta,
    data.origem_volta,
    data.horario_saida_volta,
    data.destino_volta,
    data.horario_chegada_volta,
    data.hotel,
    data.alimentacao,
    data.quarto,
    data.valor_total,
  ];

  if (requiredFields.some((field) => !String(field).trim())) {
    return "Preencha os campos obrigatorios antes de gerar a mensagem.";
  }

  return null;
}

export function generateHotelDoMessage(data: HotelDoData): string {
  const linhaTranslado = data.translado_incluso
    ? "🚌 Translado Ida e Volta incluso.\n"
    : "";

  return `*Destino:* ${data.destino}

*Período:* ${data.periodo}

👤 ${data.quantidade_passageiros}

Os itens abaixo já estão inclusos

> ✈️ *Taxas de embarque*
> 🛄 *Bagagem de mão (10kg): ${data.quantidade_passageiros}*
> 🎒 *Mochila ou bolsa: ${data.quantidade_passageiros}*

🛫 *IDA:* ${data.data_ida} | ${data.origem_ida} ${data.horario_saida_ida} → ${data.destino_ida} ${data.horario_chegada_ida} | ${data.tipo_voo_ida}
🛬 *VOLTA:* ${data.data_volta} | ${data.origem_volta} ${data.horario_saida_volta} → ${data.destino_volta} ${data.horario_chegada_volta} | ${data.tipo_voo_volta}

🏨 *Hospedagem:* ${data.hotel}

☕ *Alimentação:* ${data.alimentacao} 

🛌 *Quarto:* ${data.quarto}

${linhaTranslado}💰💳 Condição promocional:

Por: *${data.valor_total} em até ${data.parcelas}x sem juros no cartão de crédito* 

> • Parcelamento no boleto sujeito a análise de crédito

❗️Cotação sujeita a alteração
⚠️ Bilhete com tarifa não reembolsável e alterável mediante custo`;
}
