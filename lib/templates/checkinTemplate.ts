import { CheckinData } from "@/types/checkin";
export { validateCheckinData } from "@/lib/validators";

function valueOrDefault(value: string, fallback = "Conforme bilhete") {
  return value && value.trim() ? value.trim() : fallback;
}

export function generateCheckinMessage(data: CheckinData): string {
  const passengerName = valueOrDefault(data.passengerName, "Cliente");
  const airline = valueOrDefault(data.airline);
  const flightNumber = valueOrDefault(data.flightNumber);
  const origin = valueOrDefault(data.origin);
  const destination = valueOrDefault(data.destination);
  const originAirport = valueOrDefault(
    data.originAirport,
    data.origin || "Conforme bilhete"
  );
  const destinationAirport = valueOrDefault(
    data.destinationAirport,
    data.destination || "Conforme bilhete"
  );
  const flightTime = valueOrDefault(data.flightTime);
  const boardingStartTime = valueOrDefault(data.boardingStartTime);
  const boardingEndTime = valueOrDefault(data.boardingEndTime);
  const baggageDropEndTime = valueOrDefault(data.baggageDropEndTime);
  const seat = valueOrDefault(data.seat);

  const carryOn =
    data.flightType.toLowerCase() === "internacional"
      ? "Verifique condições"
      : "1 Bagagem de 10kg";

  return `Olá, ${passengerName} 👋

Sua viagem está chegando! 🎉 Estou encaminhando os detalhes do seu voo:

📍Recomendamos chegar às *1h30 antes do embarque* ao aeroporto para evitar imprevistos.

✈️ Voo ${data.routeType}: *${origin} – ${originAirport}* ➝ *${destination} – ${destinationAirport}*

- Companhia Aérea: ${airline}
- Voo: ${flightNumber}
- Horário do voo: *${flightTime}*
- Horário do término do despacho de bagagem às *${baggageDropEndTime}*
- Horário de início de embarque às *${boardingStartTime}* e término às *${boardingEndTime}*
- Assento reservado: *${seat}*

🧳 Bagagem:

- Item pessoal: 1 bolsa ou mochila
- Bagagem de mão: ${carryOn}
- Bagagem despachada: *Conforme bilhete*

📑 Documentos necessários:

- RG, CNH ou Passaporte válidos.

📞 Contatos de emergências:

- Agência: 37 99967-8786 ou 37 99812-8584

📸 Não se esqueça de nos marcar nas redes sociais! Boa viagem e conte com a MRL Travel! ✈️`;
}
