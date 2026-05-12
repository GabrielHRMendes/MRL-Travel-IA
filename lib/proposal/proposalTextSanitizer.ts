export function normalizeMealPlan(value: string): string {
  const clean = cleanDisplayText(value);

  const normalized = clean
    .normalize("NFD")
    .replace(/[\u0300-\u036f]/g, "")
    .toLowerCase();

  if (
    normalized.includes("cafe da manha") ||
    normalized.includes("cate da manha")
  ) {
    return "Café da manhã";
  }

  if (normalized.includes("all inclusive")) {
    return "All Inclusive";
  }

  if (normalized.includes("meia pensao")) {
    return "Meia pensão";
  }

  if (normalized.includes("pensao completa")) {
    return "Pensão completa";
  }

  if (normalized.includes("sem alimentacao")) {
    return "Sem alimentação";
  }

  return clean;
}

export function cleanDisplayText(value: string): string {
  return value
    .replace(/\s+/g, " ")
    .replace(/caté da manhã/gi, "Café da manhã")
    .replace(/cate da manha/gi, "Café da manhã")
    .trim();
}
