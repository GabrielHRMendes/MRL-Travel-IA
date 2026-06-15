export type CurrencyValue = string | number | null | undefined;

const brlFormatter = new Intl.NumberFormat("pt-BR", {
  style: "currency",
  currency: "BRL",
});

export function parseCurrencyInput(value: CurrencyValue): number | null {
  if (typeof value === "number") {
    return Number.isFinite(value) ? value : null;
  }

  const text = String(value ?? "").trim();
  if (!text) return null;

  const numericText = text.replace(/[^\d,.-]/g, "");
  if (!numericText) return null;

  let normalizedNumber = numericText;
  if (numericText.includes(",")) {
    normalizedNumber = numericText.replace(/\./g, "").replace(",", ".");
  } else if (/^-?\d{1,3}(\.\d{3})+$/.test(numericText)) {
    normalizedNumber = numericText.replace(/\./g, "");
  }

  const amount = Number(normalizedNumber);
  return Number.isFinite(amount) ? amount : null;
}

export function normalizeCurrencyValue(value: CurrencyValue): number | null {
  return parseCurrencyInput(value);
}

export function formatCurrencyBRL(value: CurrencyValue): string {
  const amount = parseCurrencyInput(value);
  if (amount !== null) return brlFormatter.format(amount);
  return String(value ?? "").trim();
}

export function currencyEditingValue(value: CurrencyValue): string {
  const amount = parseCurrencyInput(value);
  if (amount === null) return "";
  return String(amount).replace(".", ",");
}
