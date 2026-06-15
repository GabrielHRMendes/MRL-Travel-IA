"use client";

import { Calculator, CalendarClock } from "lucide-react";
import { EmissoesVipCalculations, EmissoesVipData } from "@/types/emissoesVip";
import {
  formatBRL,
  formatBRLNoCents,
} from "@/lib/emissoes-vip/calculateQuote";

interface EmissoesVipCalculationPanelProps {
  data: EmissoesVipData;
  calculations: EmissoesVipCalculations;
}

function ValueRow({
  label,
  value,
  highlight,
}: {
  label: string;
  value: string;
  highlight?: boolean;
}) {
  return (
    <div
      className={`flex items-center justify-between gap-4 rounded-xl px-3 py-2.5 ${
        highlight ? "bg-[#123A68] text-white ring-1 ring-[#2EA7F0]" : "bg-[#111C2E] text-[#C7D2E1]"
      }`}
    >
      <span className="text-xs font-semibold">{label}</span>
      <span className="text-sm font-bold">{value}</span>
    </div>
  );
}

export default function EmissoesVipCalculationPanel({
  data,
  calculations,
}: EmissoesVipCalculationPanelProps) {
  const daysLabel =
    calculations.diasAteIda === null
      ? "Informe a data de ida"
      : `${calculations.diasAteIda} dias até a ida`;

  return (
    <div className="rounded-3xl border border-[#314158] bg-[#172338]/95 p-5 shadow-[0_18px_45px_rgba(0,0,0,0.28)] backdrop-blur-sm">
      <div className="mb-4 flex items-center justify-between gap-3">
        <div className="flex items-center gap-2">
          <div className="rounded-xl bg-[#38BDF8]/10 p-2">
            <Calculator className="h-4 w-4 text-[#38BDF8]" />
          </div>
          <div>
            <h3 className="text-base font-bold text-slate-100">
              Painel de cálculo
            </h3>
            <p className="text-xs font-medium text-[#93A4B8]">
              Atualizado em tempo real
            </p>
          </div>
        </div>
      </div>

      <div className="mb-4 flex items-center gap-2 rounded-2xl border border-amber-400/30 bg-amber-500/10 px-3 py-2 text-xs font-semibold text-amber-300">
        <CalendarClock className="h-4 w-4" />
        {daysLabel}
      </div>

      <div className="space-y-2">
        <ValueRow label="Custo das milhas" value={formatBRL(calculations.custoMilhas)} />
        <ValueRow label="Subtotal" value={formatBRL(calculations.subtotal)} />
        <ValueRow label="Valor com lucro" value={formatBRL(calculations.valorComLucro)} />
        <ValueRow
          label="Com maquininha"
          value={formatBRL(calculations.valorComMaquininha)}
        />
        <ValueRow
          label="Adicional Azul aplicado"
          value={formatBRL(calculations.adicionalAzulAplicado)}
        />
        <ValueRow
          highlight
          label="Valor final"
          value={formatBRLNoCents(calculations.valorFinal)}
        />
        <ValueRow
          label="Parcela em 10x"
          value={
            calculations.valorParcela
              ? formatBRL(calculations.valorParcela)
              : "Sem parcelamento"
          }
        />
      </div>

      <div className="mt-4 grid grid-cols-1 gap-2 text-xs font-medium text-[#93A4B8] sm:grid-cols-2">
        <div className="rounded-xl border border-[#26364A] bg-[#111C2E] p-3">
          Azul &lt; 90 dias:{" "}
          <span className="font-bold text-slate-100">
            {data.aplicarAdicionalAzul ? "aplicando" : "não aplicando"}
          </span>
        </div>
        <div className="rounded-xl border border-[#26364A] bg-[#111C2E] p-3">
          Ida &gt;= 30 dias:{" "}
          <span className="font-bold text-slate-100">
            {data.parcelamentoPermitido ? "com parcelamento" : "sem parcelamento"}
          </span>
        </div>
      </div>
    </div>
  );
}
