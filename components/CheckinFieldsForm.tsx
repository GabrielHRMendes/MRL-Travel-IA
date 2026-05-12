"use client";

import { CheckinData, FlightType, RouteType } from "@/types/checkin";

type Props = {
  data: CheckinData;
  onChange: (data: CheckinData) => void;
};

const inputClass =
  "w-full rounded-xl border border-slate-200 bg-[#F7F8FA] px-3 py-2.5 text-sm text-[#344054] focus:outline-none focus:ring-2 focus:ring-[#0B3D91]/30 focus:border-[#0B3D91]/50 transition-all duration-200";
const selectClass =
  "w-full rounded-xl border border-slate-200 bg-[#F7F8FA] px-3 py-2.5 text-sm text-[#344054] focus:outline-none focus:ring-2 focus:ring-[#0B3D91]/30 focus:border-[#0B3D91]/50 transition-all duration-200 appearance-none";
const labelClass = "block text-xs font-semibold text-[#344054] mb-1";

export default function CheckinFieldsForm({ data, onChange }: Props) {
  const update = <K extends keyof CheckinData>(key: K, value: CheckinData[K]) =>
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
            <label className={labelClass}>Nome do passageiro *</label>
            <input type="text" value={data.passengerName} onChange={(event) => update("passengerName", event.target.value)} placeholder="João da Silva" className={inputClass} />
          </div>
          <div>
            <label className={labelClass}>Companhia aérea *</label>
            <input type="text" value={data.airline} onChange={(event) => update("airline", event.target.value)} placeholder="LATAM Airlines" className={inputClass} />
          </div>
        </div>

        <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
          <div>
            <label className={labelClass}>Número do voo *</label>
            <input type="text" value={data.flightNumber} onChange={(event) => update("flightNumber", event.target.value)} placeholder="LA 3456" className={inputClass} />
          </div>
          <div>
            <label className={labelClass}>Tipo de voo</label>
            <select value={data.flightType} onChange={(event) => update("flightType", event.target.value as FlightType)} className={selectClass}>
              <option value="nacional">Nacional</option>
              <option value="internacional">Internacional</option>
            </select>
          </div>
          <div>
            <label className={labelClass}>Tipo de rota</label>
            <select value={data.routeType} onChange={(event) => update("routeType", event.target.value as RouteType)} className={selectClass}>
              <option value="DIRETO">DIRETO</option>
              <option value="COM CONEXÃO">COM CONEXÃO</option>
            </select>
          </div>
        </div>

        <hr className="border-slate-100" />

        <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
          <div>
            <label className={labelClass}>Origem *</label>
            <input type="text" value={data.origin} onChange={(event) => update("origin", event.target.value)} placeholder="São Paulo" className={inputClass} />
          </div>
          <div>
            <label className={labelClass}>Aeroporto de origem</label>
            <input type="text" value={data.originAirport} onChange={(event) => update("originAirport", event.target.value)} placeholder="GRU" className={inputClass} />
          </div>
          <div>
            <label className={labelClass}>Destino *</label>
            <input type="text" value={data.destination} onChange={(event) => update("destination", event.target.value)} placeholder="Salvador" className={inputClass} />
          </div>
          <div>
            <label className={labelClass}>Aeroporto de destino</label>
            <input type="text" value={data.destinationAirport} onChange={(event) => update("destinationAirport", event.target.value)} placeholder="SSA" className={inputClass} />
          </div>
        </div>

        <hr className="border-slate-100" />

        <div className="grid grid-cols-2 sm:grid-cols-4 gap-4">
          <div>
            <label className={labelClass}>Horário do voo</label>
            <input type="text" value={data.flightTime} onChange={(event) => update("flightTime", event.target.value)} placeholder="08:30" className={inputClass} />
          </div>
          <div>
            <label className={labelClass}>Início embarque</label>
            <input type="text" value={data.boardingStartTime} onChange={(event) => update("boardingStartTime", event.target.value)} placeholder="07:50" className={inputClass} />
          </div>
          <div>
            <label className={labelClass}>Término embarque</label>
            <input type="text" value={data.boardingEndTime} onChange={(event) => update("boardingEndTime", event.target.value)} placeholder="08:10" className={inputClass} />
          </div>
          <div>
            <label className={labelClass}>Despacho bagagem</label>
            <input type="text" value={data.baggageDropEndTime} onChange={(event) => update("baggageDropEndTime", event.target.value)} placeholder="07:30" className={inputClass} />
          </div>
        </div>

        <div className="sm:w-1/4">
          <label className={labelClass}>Assento</label>
          <input type="text" value={data.seat} onChange={(event) => update("seat", event.target.value)} placeholder="12A" className={inputClass} />
        </div>
      </div>

      <p className="text-xs text-slate-400 text-center">* Campos obrigatórios</p>
    </div>
  );
}
