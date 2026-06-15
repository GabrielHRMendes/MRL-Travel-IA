"use client";

import { CheckinData, FlightType, RouteType } from "@/types/checkin";

type Props = {
  data: CheckinData;
  onChange: (data: CheckinData) => void;
};

const inputClass =
  "w-full rounded-xl border border-[#324156] bg-[#111C2E] px-3 py-2.5 text-sm text-slate-100 placeholder:text-[#7F91A8] transition-all duration-200 focus:border-[#38BDF8] focus:outline-none focus:ring-2 focus:ring-[#38BDF8]/25";
const selectClass =
  "w-full appearance-none rounded-xl border border-[#324156] bg-[#111C2E] px-3 py-2.5 text-sm text-slate-100 transition-all duration-200 focus:border-[#38BDF8] focus:outline-none focus:ring-2 focus:ring-[#38BDF8]/25";
const labelClass = "block text-xs font-semibold text-[#C7D2E1] mb-1";

export default function CheckinFieldsForm({ data, onChange }: Props) {
  const update = <K extends keyof CheckinData>(key: K, value: CheckinData[K]) =>
    onChange({ ...data, [key]: value });
  const passengers = data.passengers || [];
  const normalizedFlightType =
    String(data.flightType).toLowerCase() === "internacional"
      ? "internacional"
      : "nacional";
  const selectPassenger = (index: number) => {
    const passenger = passengers[index];
    if (!passenger) {
      return;
    }
    onChange({
      ...data,
      passengerName: passenger.name || data.passengerName,
      seat: passenger.seat || data.seat,
      sequence: passenger.sequence || data.sequence,
    });
  };

  return (
    <div className="space-y-6 animate-fade-in">
      <div className="flex items-center gap-2 mb-2">
        <div className="rounded-lg bg-[#38BDF8]/10 p-1.5">
          <svg className="h-4 w-4 text-[#38BDF8]" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M11 5H6a2 2 0 00-2 2v11a2 2 0 002 2h11a2 2 0 002-2v-5m-1.414-9.414a2 2 0 112.828 2.828L11.828 15H9v-2.828l8.586-8.586z" />
          </svg>
        </div>
        <h3 className="text-base font-bold text-slate-100">
          Campos extraídos — revise antes de gerar
        </h3>
      </div>

      <div className="space-y-5 rounded-2xl border border-[#314158] bg-[#172338] p-5 shadow-[0_12px_35px_rgba(0,0,0,0.22)]">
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

        {passengers.length > 1 && (
          <div className="rounded-xl border border-[#38BDF8]/25 bg-[#0F1B2D] p-4">
            <div className="mb-3 flex items-center justify-between gap-3">
              <div>
                <p className="text-xs font-semibold uppercase tracking-[0.18em] text-[#38BDF8]">
                  Cartões identificados
                </p>
                <p className="text-sm text-slate-300">
                  Selecione o passageiro principal para preencher nome e assento.
                </p>
              </div>
              <span className="rounded-full bg-[#38BDF8]/10 px-3 py-1 text-xs font-bold text-[#7DD3FC]">
                {passengers.length} passageiros
              </span>
            </div>
            <div className="grid gap-2 sm:grid-cols-2">
              {passengers.map((passenger, index) => {
                const active =
                  passenger.name === data.passengerName &&
                  (!passenger.seat || passenger.seat === data.seat);
                return (
                  <button
                    type="button"
                    key={`${passenger.name}-${passenger.seat}-${index}`}
                    onClick={() => selectPassenger(index)}
                    className={`rounded-lg border px-3 py-2 text-left transition ${
                      active
                        ? "border-[#38BDF8] bg-[#38BDF8]/15 text-slate-50"
                        : "border-[#324156] bg-[#111C2E] text-slate-300 hover:border-[#38BDF8]/60"
                    }`}
                  >
                    <span className="block text-sm font-bold">
                      {index + 1}. {passenger.name || "Passageiro"}
                    </span>
                    <span className="text-xs text-slate-400">
                      Assento {passenger.seat || "não informado"}
                      {passenger.sequence ? ` | Seq ${passenger.sequence}` : ""}
                    </span>
                  </button>
                );
              })}
            </div>
          </div>
        )}

        <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
          <div>
            <label className={labelClass}>Número do voo *</label>
            <input type="text" value={data.flightNumber} onChange={(event) => update("flightNumber", event.target.value)} placeholder="LA 3456" className={inputClass} />
          </div>
          <div>
            <label className={labelClass}>Tipo de voo</label>
            <select value={normalizedFlightType} onChange={(event) => update("flightType", event.target.value as FlightType)} className={selectClass}>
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

        <hr className="border-[#26364A]" />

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

        <hr className="border-[#26364A]" />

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
