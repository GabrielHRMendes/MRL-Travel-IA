import { BudgetData, BudgetMode, FlightInfo, createEmptyBudgetData } from "@/types/budget";
import { passengerSummary } from "@/lib/passengers";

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

function normalizeForCompare(value: string) {
  return stripAccents(value || "")
    .toLowerCase()
    .replace(/[^a-z0-9]+/g, " ")
    .trim();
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

function isPackageHeaderLine(line: string) {
  return normalizeForCompare(line).includes("pacote voo hotel");
}

function passengerCategoryMatch(line: string) {
  const normalized = stripAccents(line || "").toLowerCase();
  const patterns = {
    adultsCount: /^\W*(?:adulto|aduto|adul[dt]o|adult0)\s*([1-9]\d?)\s*:?/i,
    childrenCount: /^\W*(?:crianca|menor|infantil)\s*([1-9]\d?)\s*:?/i,
    infantsCount: /^\W*(?:bebe|infante|infant)\s*([1-9]\d?)\s*:?/i,
  };

  for (const [category, pattern] of Object.entries(patterns)) {
    const match = normalized.match(pattern);
    if (match?.[1]) {
      return { category, number: Number(match[1]) };
    }
  }

  return null;
}

function isInitialPackageSectionBoundary(line: string, hasPassengers: boolean) {
  if (!hasPassengers) return false;

  const normalized = normalizeForCompare(line);
  return (
    normalized === "ida" ||
    normalized === "volta" ||
    normalized.startsWith("tipo de acomodacao") ||
    normalized.startsWith("quarto") ||
    normalized.startsWith("descricao") ||
    /\s-\s*\d{2}\/\d{2}\/\d{4}\s*-\s*\d{2}\/\d{2}\/\d{4}\s*$/i.test(line)
  );
}

function packageInitialSections(text: string) {
  const lines = text.split("\n");
  const sections: string[] = [];

  lines.forEach((line, startIndex) => {
    if (!isPackageHeaderLine(line)) return;

    const sectionLines = [line];
    let hasPassengers = false;

    for (const nextLine of lines.slice(startIndex + 1, startIndex + 22)) {
      if (isInitialPackageSectionBoundary(nextLine, hasPassengers)) break;

      sectionLines.push(nextLine);
      if (passengerCategoryMatch(nextLine)) {
        hasPassengers = true;
      }
    }

    sections.push(sectionLines.join("\n"));
  });

  return sections;
}

function passengerResult(
  adultsCount = 0,
  childrenCount = 0,
  infantsCount = 0,
  matchedText = "",
  strategy = ""
) {
  const summary = passengerSummary({ adultsCount, childrenCount, infantsCount });
  return {
    ...summary,
    passengers: summary.passengersLabel,
    passengersCount: summary.passengersTotal,
    carryOnBags: summary.baggageEligiblePassengers
      ? String(summary.baggageEligiblePassengers)
      : "",
    personalItems: summary.baggageEligiblePassengers
      ? String(summary.baggageEligiblePassengers)
      : "",
    matchedText,
    strategy,
  };
}

function extractPassengerCount(text: string) {
  const sections = packageInitialSections(text);
  const passengerNumbers = {
    adultsCount: new Set<number>(),
    childrenCount: new Set<number>(),
    infantsCount: new Set<number>(),
  };
  const matchedLines: string[] = [];

  for (const section of sections) {
    for (const line of section.split("\n").slice(1)) {
      const match = passengerCategoryMatch(line);
      if (!match) continue;

      passengerNumbers[match.category as keyof typeof passengerNumbers].add(match.number);
      matchedLines.push(normalizeSpaces(line));
    }
  }

  if (Object.values(passengerNumbers).some((numbers) => numbers.size > 0)) {
    return passengerResult(
      passengerNumbers.adultsCount.size,
      passengerNumbers.childrenCount.size,
      passengerNumbers.infantsCount.size,
      Array.from(new Set(matchedLines)).join("\n"),
      "Contagem de Adulto/Criança/Bebê N na seção inicial do pacote."
    );
  }

  for (const line of text.split("\n")) {
    const match = passengerCategoryMatch(line);
    if (!match) continue;

    passengerNumbers[match.category as keyof typeof passengerNumbers].add(match.number);
    matchedLines.push(normalizeSpaces(line));
  }

  if (Object.values(passengerNumbers).some((numbers) => numbers.size > 0)) {
    return passengerResult(
      passengerNumbers.adultsCount.size,
      passengerNumbers.childrenCount.size,
      passengerNumbers.infantsCount.size,
      Array.from(new Set(matchedLines)).join("\n"),
      "Contagem de linhas Adulto/Criança/Bebê N no OCR."
    );
  }

  const comparableText = stripAccents(text).toLowerCase();
  const adults = comparableText.match(/\b(\d+)\s+adultos?\b/i);
  const children = comparableText.match(/\b(\d+)\s+(?:criancas?|menores?|infantis?)\b/i);
  const infants = comparableText.match(/\b(\d+)\s+(?:bebes?|infantes?|infants?)\b/i);
  if (adults || children || infants) {
    return passengerResult(
      Number(adults?.[1] || 0),
      Number(children?.[1] || 0),
      Number(infants?.[1] || 0),
      [adults?.[0], children?.[0], infants?.[0]].filter(Boolean).join(", "),
      "Fallback por quantidades explícitas de adultos, crianças e bebês no OCR."
    );
  }

  const lineMatch = text.match(/\b(\d+)\s+(passageiros?|pax)\b/i);
  if (lineMatch) {
    const count = Number(lineMatch[1]);
    const label = `${count} passageiro${count === 1 ? "" : "s"}`;
    return {
      ...passengerResult(),
      passengers: label,
      passengersCount: count,
      passengersTotal: count,
      passengersLabel: label,
      carryOnBags: String(count),
      personalItems: String(count),
      matchedText: normalizeSpaces(lineMatch[0]),
      strategy: "Fallback por quantidade explícita de passageiros no OCR.",
    };
  }

  return passengerResult(
    0,
    0,
    0,
    "",
    "Contagem de Adulto/Criança/Bebê N na seção inicial do pacote."
  );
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

function extractTransferDescriptionCandidate(text: string) {
  const lines = text
    .split("\n")
    .map((line) => cleanFieldLine(line))
    .filter(Boolean);

  const description = lines.find((line) =>
    /(?:traslado|translado|transfer).*(?:regular|compartilhado|privativo|ida\s*e\s*volta|aeroporto)/i.test(
      line
    )
  );

  if (description) {
    return description;
  }

  return (
    lines.find((line) => /(?:traslado|translado|transfer)/i.test(line)) || ""
  );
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

const pricePattern =
  /R(?:\$|S)\s*-?\s*(?:\d{1,3}(?:[.\s]\d{3})+|\d+)(?:,\d{2}|\.\d{2})/i;
const dePriceLabelPattern = /pre(?:c|\W)?o\s+total\s+da\s+reserva/i;
const porPriceLabelPattern =
  /pre(?:c|\W)?o\s+de\s+reserva\s+com\s+codig\w*\s+promocion\w*\s+aplicad\w*/i;
const promotionalPriceScopeKinds = new Set([
  "promo_summary_region",
  "promotional_label_window",
]);

function parseBRLPrice(value: string, absolute = false) {
  const match = value.match(pricePattern);
  if (!match?.[0]) return null;

  const price = match[0];
  const negative = /R(?:\$|S)\s*-/i.test(price);
  let normalized = price.replace(/R(?:\$|S)|\s|-/gi, "");

  if (normalized.includes(",")) {
    normalized = normalized.replace(/\./g, "").replace(",", ".");
  } else if (normalized.includes(".")) {
    const parts = normalized.split(".");
    normalized =
      parts.at(-1)?.length === 2
        ? `${parts.slice(0, -1).join("")}.${parts.at(-1)}`
        : parts.join("");
  }

  const amount = Number(normalized);

  if (!Number.isFinite(amount)) return null;
  const signedAmount = negative ? -amount : amount;
  return absolute ? Math.abs(signedAmount) : signedAmount;
}

function formatBRLPrice(value: number) {
  return new Intl.NumberFormat("pt-BR", {
    style: "currency",
    currency: "BRL",
  }).format(value);
}

function annotatedRegionBodies(text: string, regionName: string) {
  const pattern = new RegExp(
    `---\\s*REGION:\\s*${regionName}\\s*---\\s*\\n(?<body>[\\s\\S]*?)(?=\\n---\\s*REGION:|$)`,
    "gi"
  );
  return Array.from(text.matchAll(pattern))
    .map((match) => match.groups?.body?.trim() || "")
    .filter(Boolean);
}

function commercialPriceScopes(text: string) {
  const scopes: Array<{ text: string; kind: string }> = [];
  const promoRegions = annotatedRegionBodies(text, "promo_summary_region");
  if (promoRegions.length > 0) {
    scopes.push({
      text: promoRegions.join("\n\n"),
      kind: "promo_summary_region",
    });
  }

  const normalized = stripAccents(text).toLowerCase();
  const porMatches = Array.from(normalized.matchAll(new RegExp(porPriceLabelPattern.source, "gi")));
  const porMatch = porMatches.at(-1);

  if (porMatch?.index === undefined) {
    scopes.push({ text, kind: "standalone_or_unknown" });
    return scopes;
  }

  const deMatches = Array.from(
    normalized.slice(0, porMatch.index).matchAll(new RegExp(dePriceLabelPattern.source, "gi"))
  );
  const start = deMatches.at(-1)?.index ?? Math.max(0, porMatch.index - 450);
  const end = Math.min(text.length, porMatch.index + porMatch[0].length + 600);

  scopes.push({
    text: text.slice(start, end),
    kind: "promotional_label_window",
  });
  return scopes;
}

function labeledPriceCandidates(text: string, labelPattern: RegExp) {
  const normalized = stripAccents(text).toLowerCase();
  const candidates: Array<{
    amount: number;
    matchedText: string;
    labelStart: number;
    priceEnd: number;
  }> = [];
  const globalPattern = new RegExp(labelPattern.source, "gi");

  for (const labelMatch of normalized.matchAll(globalPattern)) {
    const labelStart = labelMatch.index || 0;
    const labelEnd = labelStart + labelMatch[0].length;
    const segment = text.slice(labelEnd, labelEnd + 600);
    const priceMatch = segment.match(pricePattern);
    const amount = priceMatch?.[0] ? parseBRLPrice(priceMatch[0], true) : null;

    if (amount === null || !priceMatch?.[0]) continue;

    candidates.push({
      amount,
      matchedText: normalizeSpaces(
        text.slice(
          labelStart,
          labelEnd + (priceMatch.index || 0) + priceMatch[0].length
        )
      ),
      labelStart,
      priceEnd: labelEnd + (priceMatch.index || 0) + priceMatch[0].length,
    });
  }

  return candidates;
}

function extractCommercialPricesFromScope(scopeText: string, scopeKind: string) {
  const deCandidates = labeledPriceCandidates(scopeText, dePriceLabelPattern);
  const porCandidates = labeledPriceCandidates(scopeText, porPriceLabelPattern);
  const porCandidate = porCandidates.at(-1);
  const deCandidate = porCandidate && scopeKind !== "promo_summary_region"
    ? deCandidates
        .filter((candidate) => candidate.labelStart < porCandidate.labelStart)
        .filter((candidate) => {
          const between = normalizeForCompare(
            scopeText.slice(candidate.priceEnd, porCandidate.labelStart)
          );
          return (
            scopeText.slice(candidate.priceEnd, porCandidate.labelStart).length <= 260 &&
            ![
              "comissao",
              "preco final",
              "encargos",
              "taxa",
              "desconto",
              "codigo promocional",
              "codigos promocionais",
              "oferta",
              "festa",
              "esquenta",
              "consumidor",
              "transfer",
              "traslado",
              "translado",
            ].some((keyword) => between.includes(keyword))
          );
        })
        .at(-1)
    : porCandidate
      ? deCandidates
          .filter((candidate) => candidate.labelStart < porCandidate.labelStart)
          .at(-1)
    : deCandidates.at(-1);
  const dePrice = deCandidate?.amount ?? null;
  const porPrice = porCandidate?.amount ?? null;
  const explicitPromotionalScope = promotionalPriceScopeKinds.has(scopeKind);

  return {
    dePrice,
    porPrice,
    deMatchedText: deCandidate?.matchedText || "",
    porMatchedText: porCandidate?.matchedText || "",
    scope: scopeKind,
    explicitPromotionalScope,
    discountAmount:
      dePrice !== null && porPrice !== null && dePrice > porPrice
        ? Number((dePrice - porPrice).toFixed(2))
        : null,
  };
}

function extractCommercialPrices(text: string) {
  const results = commercialPriceScopes(text).map((scope) =>
    extractCommercialPricesFromScope(scope.text, scope.kind)
  );
  const hasPromotionalScope = results.some((result) => result.explicitPromotionalScope);
  const eligibleResults = hasPromotionalScope
    ? results.filter((result) => result.explicitPromotionalScope)
    : results;
  const deResult = eligibleResults.find((result) => result.dePrice !== null);
  const porResult = eligibleResults.find((result) => result.porPrice !== null);
  const dePrice = deResult?.dePrice ?? null;
  const porPrice = porResult?.porPrice ?? null;

  return {
    dePrice,
    porPrice,
    deMatchedText: deResult?.deMatchedText || "",
    porMatchedText: porResult?.porMatchedText || "",
    scope: (deResult || porResult || results[0])?.scope || "standalone_or_unknown",
    explicitPromotionalScope: hasPromotionalScope,
    discountAmount:
      dePrice !== null && porPrice !== null && dePrice > porPrice
        ? Number((dePrice - porPrice).toFixed(2))
        : null,
  };
}

function extractDiscountCoupon(text: string) {
  const normalized = normalizeForCompare(text);
  const codeMatch = text.match(
    /(?:c[oó]digo|cupom)\s+promocional\s*:?\s*(?:\n\s*)?([A-Z0-9_-]{3,})/i
  );
  return {
    usedDiscountCoupon: [
      "codigo promocional",
      "cupom promocional",
      "codigos promocionais aplicada",
      "codigos promocionais aplicados",
      "desconto",
    ].some((signal) => normalized.includes(signal)),
    usedCouponDiscount: [
      "codigo promocional",
      "cupom promocional",
      "codigos promocionais aplicada",
      "codigos promocionais aplicados",
      "desconto",
    ].some((signal) => normalized.includes(signal)),
    couponCode: codeMatch?.[1]?.toUpperCase() || "",
  };
}

function extractTotalPrice(text: string) {
  const keywordPattern =
    /(?:total|valor total|total a pagar|pre[cç]o final|valor da reserva)/i;
  const lines = text.split("\n");

  for (const line of lines) {
    if (keywordPattern.test(line)) {
      const priceMatch = line.match(pricePattern);

      if (priceMatch?.[0]) {
        return priceMatch[0].replace(/\s+/, " ");
      }
    }
  }

  const contextualMatch = text.match(
    new RegExp(
      `(?:Total|Valor total|Total a pagar|Pre[cç]o final|Valor da reserva)[^\\dR$]*(${pricePattern.source})`,
      "i"
    )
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
  const commercialPrices = extractCommercialPrices(normalized);
  const couponData = extractDiscountCoupon(normalized);

  data.period = extractPeriod(normalized);
  data.airline = extractAirline(normalized);
  data.passengers = passengerData.passengers;
  data.passengersCount = passengerData.passengersCount;
  data.passengersLabel = passengerData.passengersLabel;
  data.adultsCount = passengerData.adultsCount;
  data.childrenCount = passengerData.childrenCount;
  data.infantsCount = passengerData.infantsCount;
  data.passengersTotal = passengerData.passengersTotal;
  data.carryOnBags = passengerData.carryOnBags;
  data.personalItems = passengerData.personalItems;
  data.outboundFlight = outboundFlight;
  data.returnFlight = returnFlight;
  data.hotel = extractHotel(normalized);
  data.mealPlan = extractMealPlan(normalized);
  data.room = extractRoom(normalized);
  data.destination = extractDestination(normalized, outboundFlight);
  const transferDescriptionCandidate =
    extractTransferDescriptionCandidate(normalized);
  data.transferDetected = Boolean(transferDescriptionCandidate);
  data.transferIncluded = false;
  data.transferIncludedSource = "default";
  data.transferDescriptionCandidate = transferDescriptionCandidate;
  data.totalPrice = extractTotalPrice(normalized);
  if (!data.totalPrice && commercialPrices.porPrice !== null) {
    data.totalPrice = formatBRLPrice(commercialPrices.porPrice);
  }
  data.dePrice = commercialPrices.dePrice;
  data.porPrice = commercialPrices.porPrice;
  data.discountAmount = commercialPrices.discountAmount;
  data.usedDiscountCoupon =
    couponData.usedDiscountCoupon ||
    (commercialPrices.dePrice !== null && commercialPrices.porPrice !== null);
  data.usedCouponDiscount = data.usedDiscountCoupon;
  data.couponCode = couponData.couponCode;
  data.postDate = extractPostDate(normalized, mode);

  return data;
}
