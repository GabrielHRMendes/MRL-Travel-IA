import { parseBudgetText } from "@/lib/parsers/budgetParser";
import { BudgetData } from "@/types/budget";

export const budgetPackageSampleText = `Pacote Voo + Hotel 24/08/2026 - 28/08/2026
Adulto 1: MICHAEL SOUSA CPF: 09250918631 Data de aniversário: 10/05/1991
Adulto 2: GABRIEL MENDES CPF: 15738672682 Data de aniversário: 15/03/2005
Atlântida Park Hotel - 24/08/2026 - 28/08/2026
Rua do Telegrafo, 1023, Praia de Taperapuã, Porto Seguro, CEP 45810-000, Brasil, Taperapuan
Tipo de acomodação: Café da manhã
Quarto: LUXO Café da Manhã
Descrição: No Atlântida Park Hotel você se sente em casa
Ida
CNF 24/08/2026 6:05 - BPS 24/08/2026 7:30 - Sem escalas
Partida 24/08/2026 - 6:05
Chegada 24/08/2026 - 7:30
Azul Linhas Aéreas Brasileiras; Confins Aeroporto Internacional(CNF) - Porto Seguro Aeroporto(BPS)
Voo: 2474
Volta
BPS 28/08/2026 8:05 - CNF 28/08/2026 9:25 - Sem escalas
Partida 28/08/2026 - 8:05
Chegada 28/08/2026 - 9:25
Azul Linhas Aéreas Brasileiras; Porto Seguro Aeroporto(BPS) - Confins Aeroporto Internacional(CNF)
Voo: 2475`;

export const expectedBudgetPackageFields = {
  destination: "Porto Seguro",
  period: "24/08/2026 a 28/08/2026",
  passengers: "2 adultos",
  carryOnBags: "2",
  personalItems: "2",
  "outboundFlight.origin": "CNF",
  "outboundFlight.originTime": "06:05",
  "outboundFlight.destination": "BPS",
  "outboundFlight.destinationTime": "07:30",
  "outboundFlight.stops": "DIRETO",
  "returnFlight.origin": "BPS",
  "returnFlight.originTime": "08:05",
  "returnFlight.destination": "CNF",
  "returnFlight.destinationTime": "09:25",
  "returnFlight.stops": "DIRETO",
  hotel: "Atlântida Park Hotel",
  mealPlan: "Café da manhã",
  room: "LUXO Café da Manhã",
  totalPrice: "",
} as const;

function readPath(data: BudgetData, path: string) {
  return path
    .split(".")
    .reduce<unknown>((current, key) => {
      if (current && typeof current === "object" && key in current) {
        return (current as Record<string, unknown>)[key];
      }

      return undefined;
    }, data);
}

export function runBudgetPackageParserDebugCheck() {
  const parsed = parseBudgetText(budgetPackageSampleText, "ORÇAMENTO");

  for (const [path, expected] of Object.entries(expectedBudgetPackageFields)) {
    const actual = readPath(parsed, path);

    if (actual !== expected) {
      throw new Error(
        `budgetParser debug failed for ${path}: expected "${expected}", got "${String(actual)}"`
      );
    }
  }

  return parsed;
}
