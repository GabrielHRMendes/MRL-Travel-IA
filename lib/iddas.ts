import type {
  IddasHistoryEntry,
  IddasReservation,
  IddasResult,
} from "@/types/iddas";

export const IDDAS_HISTORY_KEY = "mrl_iddas_history";
export const IDDAS_RESERVATIONS_KEY = "mrl_iddas_reservations";

export function formatIddasDate(date: string) {
  if (!date) return "";

  const [day, month, year] = date.includes("/")
    ? date.split("/")
    : date.split("-").reverse();
  if (!day || !month || !year) return date;

  const parsed = new Date(`${year}-${month}-${day}T12:00:00`);
  if (Number.isNaN(parsed.getTime())) return date;

  return new Intl.DateTimeFormat("pt-BR", {
    weekday: "long",
    day: "2-digit",
    month: "2-digit",
    year: "numeric",
  }).format(parsed);
}

function newLocalId() {
  if (typeof crypto !== "undefined" && "randomUUID" in crypto) {
    return crypto.randomUUID();
  }

  return `${Date.now()}-${Math.random().toString(36).slice(2)}`;
}

function money(value: number) {
  return new Intl.NumberFormat("pt-BR", {
    style: "currency",
    currency: "BRL",
  }).format(value || 0);
}

export function generateIddasWhatsappMessage(result: IddasResult) {
  const reservation = result.reservation;
  const flights = reservation.flights.length
    ? reservation.flights
        .map((flight) =>
          [
            `*${flight.direction.toUpperCase()} - ${flight.airline} ${flight.flightNumber}*`,
            `${flight.originCity || flight.origin} (${flight.origin}) -> ${flight.destinationCity || flight.destination} (${flight.destination})`,
            `${formatIddasDate(flight.departureDate)} | ${flight.departureTime} -> ${flight.arrivalTime}`,
            `${flight.stops || "Tipo nao informado"}${flight.locator ? ` | Localizador: ${flight.locator}` : ""}`,
          ].join("\n")
        )
        .join("\n\n")
    : "Nenhum voo identificado.";
  const hotels = reservation.hotels.length
    ? reservation.hotels
        .map((hotel) =>
          [
            `*${hotel.name}*`,
            `Check-in: ${hotel.checkIn || "Nao informado"}`,
            `Check-out: ${hotel.checkOut || "Nao informado"}`,
          ].join("\n")
        )
        .join("\n\n")
    : "Nenhuma hospedagem identificada.";
  const passengers = reservation.passengers.length
    ? reservation.passengers
        .map((passenger) => `- ${passenger.name}${passenger.cpf ? ` | CPF: ${passenger.cpf}` : ""}`)
        .join("\n")
    : "- Passageiro nao informado";

  return [
    `*Reserva IDDAS - ${reservation.company}*`,
    "",
    `*Titulo:* ${reservation.title || "Nao informado"}`,
    `*Passageiro principal:* ${reservation.mainPassengerName || "Nao informado"}`,
    `*Passageiros:* ${reservation.passengersLabel || "Nao informado"}`,
    `*Valor pago:* ${money(reservation.paidValue)}`,
    `*Valor na cia:* ${money(reservation.airlineValue)}`,
    "",
    "*Voos:*",
    flights,
    "",
    "*Hospedagem:*",
    hotels,
    "",
    "*Passageiros identificados:*",
    passengers,
    "",
    "_MRL Travel - Reserva importada via IDDAS_",
  ].join("\n");
}

export function historyEntryFromResult(result: IddasResult): IddasHistoryEntry {
  const reservation = result.reservation;
  const firstFlight = reservation.flights[0];

  return {
    id: newLocalId(),
    timestamp: new Date().toISOString(),
    title: reservation.title,
    company: reservation.company,
    sourceUrl: reservation.sourceUrl,
    passenger: reservation.mainPassengerName,
    route: firstFlight
      ? `${firstFlight.origin || ""} -> ${firstFlight.destination || ""}`
      : reservation.hotels[0]?.name || "",
    result,
  };
}

export function readIddasHistory(): IddasHistoryEntry[] {
  if (typeof window === "undefined") return [];

  try {
    const raw = window.localStorage.getItem(IDDAS_HISTORY_KEY);
    const parsed = raw ? JSON.parse(raw) : [];
    return Array.isArray(parsed) ? parsed : [];
  } catch {
    return [];
  }
}

export function saveIddasHistoryEntry(result: IddasResult) {
  if (typeof window === "undefined") return [];

  const entry = historyEntryFromResult(result);
  const current = readIddasHistory();
  const next = [
    entry,
    ...current.filter((item) => item.sourceUrl !== entry.sourceUrl),
  ].slice(0, 20);

  window.localStorage.setItem(IDDAS_HISTORY_KEY, JSON.stringify(next));
  return next;
}

export function saveLocalIddasReservation(reservation: IddasReservation) {
  if (typeof window === "undefined") return null;

  const record = {
    id: newLocalId(),
    createdAt: new Date().toISOString(),
    reservation,
  };

  try {
    const raw = window.localStorage.getItem(IDDAS_RESERVATIONS_KEY);
    const current = raw ? JSON.parse(raw) : [];
    const list = Array.isArray(current) ? current : [];
    window.localStorage.setItem(
      IDDAS_RESERVATIONS_KEY,
      JSON.stringify([record, ...list].slice(0, 100))
    );
    return record;
  } catch {
    window.localStorage.setItem(IDDAS_RESERVATIONS_KEY, JSON.stringify([record]));
    return record;
  }
}
