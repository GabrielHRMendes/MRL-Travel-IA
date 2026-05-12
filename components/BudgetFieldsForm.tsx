"use client";

import { BudgetData, FlightInfo } from "@/types/budget";

interface BudgetFieldsFormProps {
  data: BudgetData;
  onChange: (data: BudgetData) => void;
}

const inputClass =
  "w-full rounded-xl border border-slate-200 bg-[#F7F8FA] px-3 py-2.5 text-sm text-[#344054] focus:outline-none focus:ring-2 focus:ring-[#0B3D91]/30 focus:border-[#0B3D91]/50 transition-all duration-200";
const labelClass = "block text-xs font-semibold text-[#344054] mb-1";
const sectionClass = "space-y-3";

function FlightFields({
  label,
  flight,
  onChange,
}: {
  label: string;
  flight: FlightInfo;
  onChange: (flight: FlightInfo) => void;
}) {
  const update = (key: keyof FlightInfo, value: string) =>
    onChange({ ...flight, [key]: value });

  return (
    <div className={sectionClass}>
      <p className="text-sm font-bold text-[#0B3D91] flex items-center gap-1.5">
        {label === "IDA" ? "🛫" : "🛬"} {label}
      </p>
      <div className="grid grid-cols-2 sm:grid-cols-4 gap-3">
        <div className="col-span-2 sm:col-span-4">
          <label className={labelClass}>Companhia aérea</label>
          <input type="text" value={flight.airline || ""} onChange={(event) => update("airline", event.target.value)} placeholder="Azul, LATAM, GOL..." className={inputClass} />
        </div>
        <div>
          <label className={labelClass}>Data</label>
          <input type="text" value={flight.date} onChange={(event) => update("date", event.target.value)} placeholder="dd/mm/aaaa" className={inputClass} />
        </div>
        <div>
          <label className={labelClass}>Origem</label>
          <input type="text" value={flight.origin} onChange={(event) => update("origin", event.target.value)} placeholder="CNF" className={inputClass} />
        </div>
        <div>
          <label className={labelClass}>Hora origem</label>
          <input type="text" value={flight.originTime} onChange={(event) => update("originTime", event.target.value)} placeholder="06:05" className={inputClass} />
        </div>
        <div>
          <label className={labelClass}>Destino</label>
          <input type="text" value={flight.destination} onChange={(event) => update("destination", event.target.value)} placeholder="BPS" className={inputClass} />
        </div>
        <div>
          <label className={labelClass}>Hora destino</label>
          <input type="text" value={flight.destinationTime} onChange={(event) => update("destinationTime", event.target.value)} placeholder="07:30" className={inputClass} />
        </div>
        <div>
          <label className={labelClass}>Escalas</label>
          <input type="text" value={flight.stops} onChange={(event) => update("stops", event.target.value)} placeholder="DIRETO" className={inputClass} />
        </div>
      </div>
    </div>
  );
}

export default function BudgetFieldsForm({ data, onChange }: BudgetFieldsFormProps) {
  const update = <K extends keyof BudgetData>(key: K, value: BudgetData[K]) =>
    onChange({ ...data, [key]: value });

  return (
    <div className="space-y-6 animate-fade-in">
      <div className="flex items-center gap-2 mb-2">
        <div className="p-1.5 rounded-lg bg-[#0B3D91]/10">
          <svg className="w-4 h-4 text-[#0B3D91]" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M11 5H6a2 2 0 00-2 2v11a2 2 0 002 2h11a2 2 0 002-2v-5m-1.414-9.414a2 2 0 112.828 2.828L11.828 15H9v-2.828l8.586-8.586z" />
          </svg>
        </div>
        <h3 className="text-base font-bold text-[#344054]">
          Campos extraídos — revise antes de gerar
        </h3>
      </div>

      <div className="bg-white rounded-2xl border border-slate-200 p-5 space-y-5 shadow-sm">
        <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
          <div>
            <label className={labelClass}>Destino *</label>
            <input type="text" value={data.destination} onChange={(event) => update("destination", event.target.value)} placeholder="Porto Seguro" className={inputClass} />
          </div>
          <div>
            <label className={labelClass}>Período *</label>
            <input type="text" value={data.period} onChange={(event) => update("period", event.target.value)} placeholder="24/08/2026 a 28/08/2026" className={inputClass} />
          </div>
          <div>
            <label className={labelClass}>Passageiros *</label>
            <input type="text" value={data.passengers} onChange={(event) => update("passengers", event.target.value)} placeholder="2 adultos" className={inputClass} />
          </div>
          <div>
            <label className={labelClass}>Valor total *</label>
            <input type="text" value={data.totalPrice} onChange={(event) => update("totalPrice", event.target.value)} placeholder="R$ 2.940,00" className={inputClass} />
          </div>
          <div className="sm:col-span-2">
            <label className={labelClass}>Companhia aérea</label>
            <input type="text" value={data.airline} onChange={(event) => update("airline", event.target.value)} placeholder="Ex: Azul Linhas Aéreas, LATAM, GOL" className={inputClass} />
          </div>
        </div>

        <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
          <div>
            <label className={labelClass}>Bagagem de mão (10kg)</label>
            <input type="text" value={data.carryOnBags} onChange={(event) => update("carryOnBags", event.target.value)} placeholder="2" className={inputClass} />
          </div>
          <div>
            <label className={labelClass}>Mochila ou bolsa</label>
            <input type="text" value={data.personalItems} onChange={(event) => update("personalItems", event.target.value)} placeholder="2" className={inputClass} />
          </div>
        </div>

        <hr className="border-slate-100" />
        <FlightFields label="IDA" flight={data.outboundFlight} onChange={(flight) => update("outboundFlight", flight)} />
        <hr className="border-slate-100" />
        <FlightFields label="VOLTA" flight={data.returnFlight} onChange={(flight) => update("returnFlight", flight)} />
        <hr className="border-slate-100" />

        <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
          <div>
            <label className={labelClass}>Hotel</label>
            <input type="text" value={data.hotel} onChange={(event) => update("hotel", event.target.value)} placeholder="Atlântida Park Hotel" className={inputClass} />
          </div>
          <div>
            <label className={labelClass}>Alimentação</label>
            <input type="text" value={data.mealPlan} onChange={(event) => update("mealPlan", event.target.value)} placeholder="Café da manhã" className={inputClass} />
          </div>
          <div>
            <label className={labelClass}>Quarto</label>
            <input type="text" value={data.room} onChange={(event) => update("room", event.target.value)} placeholder="LUXO Café da Manhã" className={inputClass} />
          </div>
          <div className="flex items-end">
            <label className="flex items-center gap-2 cursor-pointer py-2.5">
              <input
                type="checkbox"
                checked={data.transferIncluded}
                onChange={(event) => update("transferIncluded", event.target.checked)}
                className="w-4 h-4 rounded border-slate-300 text-[#0B3D91] focus:ring-[#0B3D91]/30"
              />
              <span className="text-sm font-medium text-[#344054]">
                Translado incluso
              </span>
            </label>
          </div>
        </div>

        {data.mode === "GRUPO" && (
          <div className="sm:w-1/2">
            <label className={labelClass}>Data da postagem *</label>
            <input type="text" value={data.postDate || ""} onChange={(event) => update("postDate", event.target.value)} placeholder="dd/mm/aaaa" className={inputClass} />
          </div>
        )}
      </div>

      <p className="text-xs text-slate-400 text-center">* Campos obrigatórios</p>
    </div>
  );
}
