import type { BudgetData } from "@/types/budget";
import type { HotelDoData } from "@/types/hotelDo";
import type { IncludedItem, IncludedItemKey } from "@/types/proposal";
import { normalizeMealPlan } from "./proposalTextSanitizer";

export const defaultIncludedItems: IncludedItem[] = [
  { key: "airfare", label: "Passagem Aérea", enabled: true },
  { key: "hosting", label: "Hospedagem", enabled: true },
  { key: "resort_all_inclusive", label: "Resort All Inclusive", enabled: false },
  { key: "transfer", label: "Transfer", enabled: false },
  { key: "boarding_fees", label: "Taxas de embarque", enabled: true },
  { key: "carry_on", label: "Bagagem de mão", enabled: true },
  { key: "personal_item", label: "Mochila ou bolsa", enabled: true },
  { key: "breakfast", label: "Café da manhã", enabled: true },
  { key: "other", label: "Outros", enabled: false },
];

function hasBudgetFlight(data: BudgetData) {
  return Boolean(
    data.outboundFlight.origin &&
      data.outboundFlight.destination &&
      data.returnFlight.origin &&
      data.returnFlight.destination
  );
}

function hasHotelDoFlight(data: HotelDoData) {
  return Boolean(
    data.origem_ida &&
      data.destino_ida &&
      data.origem_volta &&
      data.destino_volta
  );
}

function getMealAutoState(mealPlanValue: string) {
  const mealPlan = normalizeMealPlan(mealPlanValue);

  return {
    resort_all_inclusive: mealPlan === "All Inclusive",
    breakfast:
      mealPlan === "All Inclusive"
        ? false
        : mealPlan === "Café da manhã"
          ? true
          : undefined,
  };
}

function getBudgetAutoState(
  data: BudgetData
): Partial<Record<IncludedItemKey, boolean>> {
  return {
    airfare: hasBudgetFlight(data) ? true : undefined,
    hosting: data.hotel.trim() ? true : undefined,
    transfer: data.transferIncluded,
    ...getMealAutoState(data.mealPlan),
  };
}

function getHotelDoAutoState(
  data: HotelDoData
): Partial<Record<IncludedItemKey, boolean>> {
  return {
    airfare: hasHotelDoFlight(data) ? true : undefined,
    hosting: data.hotel.trim() ? true : undefined,
    transfer: data.translado_incluso,
    ...getMealAutoState(data.alimentacao),
  };
}

function syncIncludedItems(
  items: IncludedItem[],
  autoState: Partial<Record<IncludedItemKey, boolean>>,
  manualKeys: IncludedItemKey[] = []
) {
  const manualKeySet = new Set(manualKeys);
  let changed = false;

  const nextItems = items.map((item) => {
    if (manualKeySet.has(item.key) || autoState[item.key] === undefined) {
      return item;
    }

    const enabled = Boolean(autoState[item.key]);

    if (item.enabled === enabled) {
      return item;
    }

    changed = true;
    return { ...item, enabled };
  });

  return changed ? nextItems : items;
}

export function createIncludedItemsForBudget(data: BudgetData) {
  return syncIncludedItemsWithBudgetData(defaultIncludedItems, data);
}

export function syncIncludedItemsWithBudgetData(
  items: IncludedItem[],
  data: BudgetData,
  manualKeys: IncludedItemKey[] = []
) {
  return syncIncludedItems(items, getBudgetAutoState(data), manualKeys);
}

export function createIncludedItemsForHotelDo(data: HotelDoData) {
  return syncIncludedItemsWithHotelDoData(defaultIncludedItems, data);
}

export function syncIncludedItemsWithHotelDoData(
  items: IncludedItem[],
  data: HotelDoData,
  manualKeys: IncludedItemKey[] = []
) {
  return syncIncludedItems(items, getHotelDoAutoState(data), manualKeys);
}
