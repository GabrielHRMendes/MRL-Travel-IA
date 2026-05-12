import { BudgetData, BudgetMode, FlightInfo, createEmptyBudgetData } from "@/types/budget";

const AIRPORT_TO_CITY: Record<string, string> = {
  CNF: "Belo Horizonte",
  BPS: "Porto Seguro",
  AJU: "Aracaju",
  REC: "Recife",
  SSA: "Salvador",
  MCZ: "Maceió",
  FOR: "Fortaleza",
  NAT: "Natal",
  GIG: "Rio de Janeiro",
  SDU: "Rio de Janeiro",
  GRU: "São Paulo",
  CGH: "São Paulo",
  VCP: "Campinas",
};

function stripAccents(value: string) {
  return value.normalize("NFD").replace(/[\u0300-\u036f]/g, "");
}

function normalizeSpaces(value: string) {
  return value.replace(/[ \t]{2,}/g, " ").trim();
}

function isFlightRouteLine(line: string) {
  return (
    /\b(?:CPF|[A-Z]{3})\s+\d{2}\/\d{2}\/\d{4}\s+\d{1,2}:\d{2}/i.test(line) &&
    /-\s*(?:CPF|[A-Z]{3})\s+\d{2}\/\d{2}\/\d{4}\s+\d{1,2}:\d{2}/i.test(line)
  );
}

function normalizeFlightLine(line: string) {
  if (!isFlightRouteLine(line)) {
    return line;
  }

  return line.replace(/\bCPF\b/g, "CNF");
}

export function normalizeBudgetText(text: string) {
  return (text || "")
    .replace(/\r/g, "\n")
    .replace(/\u00a0/g, " ")
    .split("\n")
    .map((line) => normalizeFlightLine(normalizeSpaces(line)))
    .filter(Boolean)
    .join("\n");
}

function normalizeTime(time: string) {
  const [hour = "", minute = ""] = time.split(":");
  return `${hour.padStart(2, "0")}:${minute.padStart(2, "0")}`;
}

function normalizeStops(value: string) {
  const normalized = stripAccents(value).toLowerCase();

  if (/sem escalas?|direto/.test(normalized)) {
    return "DIRETO";
  }

  const countMatch = normalized.match(/\b(\d+)\s+escalas?\b/);
  if (countMatch) {
    const count = countMatch[1];
    return `${count} escala${count === "1" ? "" : "s"}`;
  }

  if (/\buma escala\b/.test(normalized)) {
    return "1 escala";
  }

  if (/escala/.test(normalized)) {
    return "Com escala";
  }

  return "";
}

function extractAirline(text: string) {
  const normalized = stripAccents(text).toLowerCase();

  if (/azul\s+(?:linhas\s+aereas|viagens)|\bazul\b/.test(normalized)) {
    return "Azul Linhas Aéreas";
  }

  if (/latam|lan airlines/.test(normalized)) {
    return "LATAM Airlines";
  }

  if (/gol\s+linhas\s+aereas|\bgol\b|smiles/.test(normalized)) {
    return "GOL Linhas Aéreas";
  }

  if (/tap\s+air\s+portugal|\btap\b/.test(normalized)) {
    return "TAP Air Portugal";
  }

  if (/copa\s+airlines|\bcopa\b/.test(normalized)) {
    return "Copa Airlines";
  }

  if (/avianca/.test(normalized)) {
    return "Avianca";
  }

  return "";
}

function extractSection(text: string, startPattern: RegExp, endPattern?: RegExp) {
  const lines = text.split("\n");
  const startIndex = lines.findIndex((line) => startPattern.test(line));

  if (startIndex === -1) {
    return "";
  }

  const rest = lines.slice(startIndex + 1);
  const endIndex = endPattern
    ? rest.findIndex((line) => endPattern.test(line))
    : -1;

  return (endIndex === -1 ? rest : rest.slice(0, endIndex)).join("\n");
}

function parseFlightLine(block: string): FlightInfo {
  const flight = {
    date: "",
    origin: "",
    originTime: "",
    destination: "",
    destinationTime: "",
    stops: "",
    airline: "",
    flightNumber: "",
  };

  const pattern =
    /\b([A-Z]{3})\s+(\d{2}\/\d{2}\/\d{4})\s+(\d{1,2}:\d{2})\s*-\s*([A-Z]{3})\s+(\d{2}\/\d{2}\/\d{4})\s+(\d{1,2}:\d{2})\s*-\s*([^\n]+)/i;

  const lines = block
    .split("\n")
    .map((line) => normalizeFlightLine(normalizeSpaces(line)));

  for (const line of lines) {
    const match = line.match(pattern);

    if (match) {
      return {
        date: match[2],
        origin: match[1].toUpperCase(),
        originTime: normalizeTime(match[3]),
        destination: match[4].toUpperCase(),
        destinationTime: normalizeTime(match[6]),
        stops: normalizeStops(match[7]) || "DIRETO",
      };
    }
  }

  const joinedMatch = lines.join("\n").match(pattern);
  if (joinedMatch) {
    return {
      date: joinedMatch[2],
      origin: joinedMatch[1].toUpperCase(),
      originTime: normalizeTime(joinedMatch[3]),
      destination: joinedMatch[4].toUpperCase(),
      destinationTime: normalizeTime(joinedMatch[6]),
      stops: normalizeStops(joinedMatch[7]) || "DIRETO",
    };
  }

  return flight;
}

function extractPeriod(text: string) {
  const packageMatch = text.match(
    /Pacote\s+Voo\s*\+\s*Hotel\s+(\d{2}\/\d{2}\/\d{4})\s*-\s*(\d{2}\/\d{2}\/\d{4})/i
  );

  if (packageMatch) {
    return `${packageMatch[1]} a ${packageMatch[2]}`;
  }

  const labelMatch = text.match(
    /(?:per[ií]odo|datas?)\s*[:\-]?\s*(\d{2}\/\d{2}\/\d{4})\s*(?:a|até|-)\s*(\d{2}\/\d{2}\/\d{4})/i
  );

  if (labelMatch) {
    return `${labelMatch[1]} a ${labelMatch[2]}`;
  }

  const rangeMatch = text.match(
    /(\d{2}\/\d{2}\/\d{4})\s*-\s*(\d{2}\/\d{2}\/\d{4})/
  );

  return rangeMatch ? `${rangeMatch[1]} a ${rangeMatch[2]}` : "";
}

function extractPassengerCount(text: string) {
  const adults = text.match(/Adulto\s+\d+\s*:/gi) || [];

  if (adults.length > 0) {
    return {
      passengers: `${adults.length} adulto${adults.length === 1 ? "" : "s"}`,
      carryOnBags: String(adults.length),
      personalItems: String(adults.length),
    };
  }

  const lineMatch = text.match(/\b(\d+)\s+(adultos?|passageiros?|pax)\b/i);
  if (lineMatch) {
    const count = lineMatch[1];
    return {
      passengers: `${count} ${Number(count) === 1 ? "adulto" : "adultos"}`,
      carryOnBags: count,
      personalItems: count,
    };
  }

  return {
    passengers: "",
    carryOnBags: "",
    personalItems: "",
  };
}

function cleanFieldLine(value: string) {
  return normalizeSpaces(
    value.replace(/\s*(?:Quarto|Descrição|Endereco|Endereço)\s*:.*$/i, "")
  );
}

function extractHotel(text: string) {
  const lines = text.split("\n");

  for (const line of lines) {
    const match = line.match(
      /(?:🏨|É|Hotel)?\s*([A-ZÀ-Úa-zà-ú0-9\s.'-]*Hotel[A-ZÀ-Úa-zà-ú0-9\s.'-]*)\s*-\s*\d{2}\/\d{2}\/\d{4}\s*-\s*\d{2}\/\d{2}\/\d{4}/i
    );

    if (match?.[1]) {
      return cleanFieldLine(match[1]);
    }
  }

  const labelMatch = text.match(/(?:hotel|hospedagem)\s*:\s*([^\n,;]+)/i);
  return labelMatch?.[1] ? cleanFieldLine(labelMatch[1]) : "";
}

function extractMealPlan(text: string) {
  const labelMatch = text.match(/Tipo\s+de\s+acomoda[cç][aã]o:\s*([^\n]+)/i);

  if (labelMatch?.[1]) {
    return cleanFieldLine(labelMatch[1]);
  }

  const normalized = stripAccents(text).toLowerCase();

  if (/all\s*inclusive/.test(normalized)) return "All Inclusive";
  if (/meia\s+pensao/.test(normalized)) return "Meia pensão";
  if (/pensao\s+completa/.test(normalized)) return "Pensão completa";
  if (/cafe\s+da\s+manha/.test(normalized)) return "Café da manhã";
  if (/sem\s+alimentacao/.test(normalized)) return "Sem alimentação";

  const fallback = text.match(/(?:alimenta[cç][aã]o|refei[cç][aã]o)\s*:\s*([^\n,;]+)/i);
  return fallback?.[1] ? cleanFieldLine(fallback[1]) : "";
}

function extractRoom(text: string) {
  const roomMatch = text.match(/Quarto:\s*([^\n]+)/i);

  if (roomMatch?.[1]) {
    return cleanFieldLine(roomMatch[1]);
  }

  const fallback = text.match(/(?:apto|apartamento|su[ií]te|room)\s*:\s*([^\n,;]+)/i);
  return fallback?.[1] ? cleanFieldLine(fallback[1]) : "";
}

function extractDestination(text: string, outboundFlight: FlightInfo) {
  const accentless = stripAccents(text).toLowerCase();

  if (accentless.includes("porto seguro")) {
    return "Porto Seguro";
  }

  const mappedCity = AIRPORT_TO_CITY[outboundFlight.destination];
  if (mappedCity) {
    return mappedCity;
  }

  const cityBeforeCep = text.match(/,\s*([A-ZÀ-Ú][^,\n]+),\s*CEP\b/i);
  if (cityBeforeCep?.[1]) {
    return cleanFieldLine(cityBeforeCep[1]);
  }

  const labelMatch = text.match(/(?:destino|cidade)\s*:\s*([^\n,;]+)/i);
  return labelMatch?.[1] ? cleanFieldLine(labelMatch[1]) : "";
}

function extractTotalPrice(text: string) {
  const pricePattern = /(R\$\s?\d{1,3}(?:\.\d{3})*,\d{2})/i;
  const keywordPattern =
    /(?:total|valor total|total a pagar|pre[cç]o final|valor da reserva)/i;
  const lines = text.split("\n");

  for (const line of lines) {
    if (keywordPattern.test(line)) {
      const priceMatch = line.match(pricePattern);

      if (priceMatch?.[1]) {
        return priceMatch[1].replace(/\s+/, " ");
      }
    }
  }

  const contextualMatch = text.match(
    /(?:Total|Valor total|Total a pagar|Pre[cç]o final|Valor da reserva)[^\dR$]*(R\$\s?\d{1,3}(?:\.\d{3})*,\d{2})/i
  );

  return contextualMatch?.[1] ? contextualMatch[1].replace(/\s+/, " ") : "";
}

function extractPostDate(text: string, mode: BudgetMode) {
  if (mode !== "GRUPO") {
    return "";
  }

  const match = text.match(
    /(?:postagem|publica[cç][aã]o|data\s*(?:do|da)\s*post)\s*:\s*(\d{2}\/\d{2}\/\d{4})/i
  );

  return match?.[1] || "";
}

export function parseBudgetText(text: string, mode: BudgetMode): BudgetData {
  const data = createEmptyBudgetData(mode);
  const normalized = normalizeBudgetText(text);

  if (!normalized) {
    return data;
  }

  const idaBlock = extractSection(normalized, /^\s*Ida\s*:?\s*$/i, /^\s*Volta\s*:?\s*$/i);
  const voltaBlock = extractSection(normalized, /^\s*Volta\s*:?\s*$/i);
  const outboundFlight = parseFlightLine(idaBlock || normalized);
  const returnFlight = parseFlightLine(voltaBlock);
  const passengerData = extractPassengerCount(normalized);

  data.period = extractPeriod(normalized);
  data.airline = extractAirline(normalized);
  data.passengers = passengerData.passengers;
  data.carryOnBags = passengerData.carryOnBags;
  data.personalItems = passengerData.personalItems;
  data.outboundFlight = outboundFlight;
  data.returnFlight = returnFlight;
  data.hotel = extractHotel(normalized);
  data.mealPlan = extractMealPlan(normalized);
  data.room = extractRoom(normalized);
  data.destination = extractDestination(normalized, outboundFlight);
  data.transferIncluded =
    /translado|transfer(?:\s+(?:inclus|incluso|ida\s*e\s*volta))/i.test(
      normalized
    );
  data.totalPrice = extractTotalPrice(normalized);
  data.postDate = extractPostDate(normalized, mode);

  return data;
}
