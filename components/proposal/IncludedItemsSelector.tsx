"use client";

import {
  BedDouble,
  Bus,
  CheckCircle2,
  Coffee,
  Hotel,
  Luggage,
  Plane,
  Plus,
  Receipt,
} from "lucide-react";
import type { IncludedItem, IncludedItemKey } from "@/types/proposal";

type Props = {
  items: IncludedItem[];
  onChange: (items: IncludedItem[]) => void;
};

const iconByKey: Record<IncludedItemKey, typeof Plane> = {
  airfare: Plane,
  hosting: Hotel,
  resort_all_inclusive: BedDouble,
  transfer: Bus,
  boarding_fees: Receipt,
  carry_on: Luggage,
  personal_item: Luggage,
  breakfast: Coffee,
  other: Plus,
};

export default function IncludedItemsSelector({ items, onChange }: Props) {
  const toggleItem = (key: IncludedItemKey) => {
    onChange(
      items.map((item) =>
        item.key === key ? { ...item, enabled: !item.enabled } : item
      )
    );
  };

  return (
    <section className="space-y-3 rounded-2xl border border-slate-200 bg-white p-5 shadow-sm">
      <div>
        <h3 className="text-base font-bold text-[#344054]">
          O que está incluso
        </h3>
        <p className="mt-1 text-xs font-medium text-slate-500">
          Marque os itens que devem aparecer na proposta visual.
        </p>
      </div>

      <div className="grid grid-cols-1 gap-2 sm:grid-cols-2">
        {items.map((item) => {
          const Icon = iconByKey[item.key];

          return (
            <button
              className={`flex min-h-11 items-center gap-3 rounded-xl border px-3 py-2 text-left text-sm font-semibold transition-all ${
                item.enabled
                  ? "border-[#16A34A]/35 bg-[#16A34A]/8 text-slate-800 shadow-sm"
                  : "border-slate-200 bg-slate-50 text-slate-500 hover:border-slate-300 hover:bg-white"
              }`}
              key={item.key}
              onClick={() => toggleItem(item.key)}
              type="button"
            >
              <span
                className={`flex h-7 w-7 shrink-0 items-center justify-center rounded-lg ${
                  item.enabled
                    ? "bg-[#16A34A] text-white"
                    : "bg-white text-slate-400"
                }`}
              >
                {item.enabled ? (
                  <CheckCircle2 className="h-4 w-4" strokeWidth={2.4} />
                ) : (
                  <Icon className="h-4 w-4" strokeWidth={2.2} />
                )}
              </span>
              <span className="leading-tight">{item.label}</span>
            </button>
          );
        })}
      </div>
    </section>
  );
}
