import {
  DEFAULT_CPM_BY_AIRLINE,
  EmissoesVipCalculations,
  EmissoesVipData,
} from "@/types/emissoesVip";

const DAY_IN_MS = 24 * 60 * 60 * 1000;

function startOfLocalDay(date: Date): Date {
  return new Date(date.getFullYear(), date.getMonth(), date.getDate());
}

export function parseBrazilianDate(
  value: string,
  currentDate: Date = new Date()
): Date | null {
  const trimmed = value.trim();

  if (!trimmed) return null;

  const isoMatch = trimmed.match(/^(\d{4})-(\d{2})-(\d{2})$/);
  if (isoMatch) {
    const year = Number(isoMatch[1]);
    const month = Number(isoMatch[2]);
    const day = Number(isoMatch[3]);
    return new Date(year, month - 1, day);
  }

  const brMatch = trimmed.match(/^(\d{1,2})\/(\d{1,2})(?:\/(\d{2,4}))?/);
  if (!brMatch) return null;

  const day = Number(brMatch[1]);
  const month = Number(brMatch[2]);
  let year = brMatch[3] ? Number(brMatch[3]) : currentDate.getFullYear();

  if (year < 100) {
    year += 2000;
  }

  let parsed = new Date(year, month - 1, day);

  if (!brMatch[3] && startOfLocalDay(parsed) < startOfLocalDay(currentDate)) {
    parsed = new Date(year + 1, month - 1, day);
  }

  return Number.isNaN(parsed.getTime()) ? null : parsed;
}

export function getDaysUntilDeparture(
  dataIda: string,
  currentDate: Date = new Date()
): number | null {
  const departure = parseBrazilianDate(dataIda, currentDate);

  if (!departure) return null;

  return Math.ceil(
    (startOfLocalDay(departure).getTime() -
      startOfLocalDay(currentDate).getTime()) /
      DAY_IN_MS
  );
}

export function getDefaultCpmForAirline(companhia: string): number {
  if (
    companhia === "LATAM" ||
    companhia === "AZUL" ||
    companhia === "SMILES_GOL"
  ) {
    return DEFAULT_CPM_BY_AIRLINE[companhia];
  }

  return 0;
}

export function shouldApplyAzulAdditional(
  data: Pick<EmissoesVipData, "companhia" | "dataIda">,
  currentDate: Date = new Date()
): boolean {
  const days = getDaysUntilDeparture(data.dataIda, currentDate);
  return data.companhia === "AZUL" && days !== null && days < 90;
}

export function shouldAllowInstallments(
  data: Pick<EmissoesVipData, "dataIda">,
  currentDate: Date = new Date()
): boolean {
  const days = getDaysUntilDeparture(data.dataIda, currentDate);
  return days !== null && days >= 30;
}

export function calculateEmissoesVipQuote(
  data: EmissoesVipData,
  currentDate: Date = new Date()
): EmissoesVipCalculations {
  const milhas = Math.max(0, Number(data.milhas) || 0);
  const taxa = Math.max(0, Number(data.taxa) || 0);
  const cpm = Math.max(0, Number(data.cpm) || 0);
  const lucroPercentual = Math.max(0, Number(data.lucroPercentual) || 0);
  const divisorMaquininha = Number(data.divisorMaquininha) || 0;
  const adicionalAzulValor = Math.max(0, Number(data.adicionalAzulValor) || 0);
  const diasAteIda = getDaysUntilDeparture(data.dataIda, currentDate);

  const custoMilhas = (milhas * cpm) / 1000;
  const subtotal = custoMilhas + taxa;
  const valorComLucro = subtotal * (1 + lucroPercentual / 100);
  const valorComMaquininha =
    divisorMaquininha > 0 ? valorComLucro / divisorMaquininha : 0;
  const adicionalAzulAplicado = data.aplicarAdicionalAzul
    ? adicionalAzulValor
    : 0;
  const valorFinal = Math.ceil(valorComMaquininha + adicionalAzulAplicado);
  const valorParcela = data.parcelamentoPermitido ? valorFinal / 10 : null;

  return {
    custoMilhas,
    subtotal,
    valorComLucro,
    valorComMaquininha,
    adicionalAzulAplicado,
    valorFinal,
    valorParcela,
    diasAteIda,
  };
}

export function formatBRL(value: number): string {
  return new Intl.NumberFormat("pt-BR", {
    style: "currency",
    currency: "BRL",
    minimumFractionDigits: 2,
    maximumFractionDigits: 2,
  }).format(Number.isFinite(value) ? value : 0);
}

export function formatBRLNoCents(value: number): string {
  return new Intl.NumberFormat("pt-BR", {
    style: "currency",
    currency: "BRL",
    minimumFractionDigits: 0,
    maximumFractionDigits: 0,
  }).format(Number.isFinite(value) ? value : 0);
}

export function formatNumberPtBR(value: number): string {
  return new Intl.NumberFormat("pt-BR").format(
    Number.isFinite(value) ? value : 0
  );
}

export function formatDecimalPtBR(value: number, digits = 2): string {
  return new Intl.NumberFormat("pt-BR", {
    minimumFractionDigits: digits,
    maximumFractionDigits: digits,
  }).format(Number.isFinite(value) ? value : 0);
}

export function formatDatePtBR(
  value: string | Date,
  currentDate: Date = new Date()
): string {
  const date = value instanceof Date ? value : parseBrazilianDate(value, currentDate);

  if (!date) return typeof value === "string" ? value : "";

  return new Intl.DateTimeFormat("pt-BR", {
    day: "2-digit",
    month: "2-digit",
    year: "numeric",
  }).format(date);
}
