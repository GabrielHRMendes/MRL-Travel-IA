import { CheckinData } from "@/types/checkin";
import { getEmptyCheckinData } from "@/lib/defaults";

function normalizeText(text: string) {
  return text.replace(/\r/g, "\n").replace(/[ ]{2,}/g, " ").trim();
}

function findFirstMatch(text: string, patterns: RegExp[]): string {
  for (const pattern of patterns) {
    const match = text.match(pattern);

    if (match?.[1]) {
      return match[1].trim();
    }

    if (match?.[0]) {
      return match[0].trim();
    }
  }

  return "";
}

function detectAirline(text: string): string {
  const upper = text.toUpperCase();

  if (upper.includes("AZUL") || /\bAD\s?\d{3,4}\b/i.test(text)) {
    return "Azul Linhas Aéreas";
  }

  if (upper.includes("LATAM") || /\bLA\s?\d{3,4}\b/i.test(text)) {
    return "LATAM Airlines";
  }

  if (upper.includes("GOL") || /\bG3\s?\d{3,4}\b/i.test(text)) {
    return "GOL Linhas Aéreas";
  }

  if (upper.includes("TAP") || /\bTP\s?\d{2,4}\b/i.test(text)) {
    return "TAP Air Portugal";
  }

  if (upper.includes("COPA") || /\bCM\s?\d{2,4}\b/i.test(text)) {
    return "Copa Airlines";
  }

  if (upper.includes("AVIANCA") || /\bAV\s?\d{2,4}\b/i.test(text)) {
    return "Avianca";
  }

  return "";
}

function detectFlightNumber(text: string): string {
  return findFirstMatch(text, [
    /\b(AD\s?\d{3,4})\b/i,
    /\b(LA\s?\d{3,4})\b/i,
    /\b(G3\s?\d{3,4})\b/i,
    /\b(TP\s?\d{2,4})\b/i,
    /\b(CM\s?\d{2,4})\b/i,
    /\b(AV\s?\d{2,4})\b/i,
    /voo[:\s]*([A-Z0-9]{2}\s?\d{2,4})/i,
    /flight[:\s]*([A-Z0-9]{2}\s?\d{2,4})/i,
  ]).toUpperCase();
}

function findAirports(text: string): string[] {
  const matches = text.match(/\b[A-Z]{3}\b/g) || [];
  const ignored = new Set([
    "THE",
    "AND",
    "FOR",
    "COM",
    "POR",
    "CPF",
    "VIP",
    "APP",
    "RGG",
  ]);

  return matches.filter((code) => !ignored.has(code));
}

function detectPassengerName(text: string): string {
  const byLabel = findFirstMatch(text, [
    /passageiro[:\s]*([A-ZÀ-Ú\s]{5,})/i,
    /passenger[:\s]*([A-ZÀ-Ú\s]{5,})/i,
    /nome[:\s]*([A-ZÀ-Ú\s]{5,})/i,
    /name[:\s]*([A-ZÀ-Ú\s]{5,})/i,
  ]);

  if (byLabel) {
    return byLabel
      .replace(/VOO|FLIGHT|ASSENTO|SEAT|EMBARQUE|BOARDING/gi, "")
      .trim();
  }

  const lines = text
    .split("\n")
    .map((line) => line.trim())
    .filter(Boolean);

  const possibleName = lines.find((line) => {
    const clean = line.replace(/[^A-ZÀ-Ú\s]/gi, "").trim();
    const words = clean.split(/\s+/);

    return (
      words.length >= 2 &&
      clean.length >= 8 &&
      !/AZUL|LATAM|GOL|TAP|COPA|AVIANCA|VOO|FLIGHT|BOARDING|EMBARQUE/i.test(
        clean
      )
    );
  });

  return possibleName || "";
}

function detectTimes(text: string): string[] {
  return text.match(/\b([01]?\d|2[0-3]):[0-5]\d\b/g) || [];
}

function detectSeat(text: string): string {
  return findFirstMatch(text, [
    /assento[:\s]*([0-9]{1,2}[A-F])/i,
    /seat[:\s]*([0-9]{1,2}[A-F])/i,
    /\b([0-9]{1,2}[A-F])\b/i,
  ]).toUpperCase();
}

export function parseCheckinText(text: string): CheckinData {
  const data = getEmptyCheckinData();
  const normalized = normalizeText(text || "");

  if (!normalized) {
    return data;
  }

  const airports = findAirports(normalized);
  const times = detectTimes(normalized);

  data.passengerName = detectPassengerName(normalized);
  data.airline = detectAirline(normalized);
  data.flightNumber = detectFlightNumber(normalized);
  data.origin = airports[0] || "";
  data.destination = airports[1] || "";
  data.originAirport = data.origin;
  data.destinationAirport = data.destination;
  data.flightTime = times[0] || "";
  data.boardingStartTime = times[1] || "";
  data.boardingEndTime = times[2] || "";
  data.baggageDropEndTime = "";
  data.seat = detectSeat(normalized);

  if (/internacional|international|passport|passaporte/i.test(normalized)) {
    data.flightType = "internacional";
  }

  if (/conex[aã]o|escala|connection|stopover/i.test(normalized)) {
    data.routeType = "COM CONEXÃO";
  }

  return data;
}
