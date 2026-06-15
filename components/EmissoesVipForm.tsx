"use client";

import {
  AIRLINE_LABELS,
  DEFAULT_CPM_BY_AIRLINE,
  AirlineMilesMode,
  EmissoesVipData,
} from "@/types/emissoesVip";
import CurrencyInput from "./shared/CurrencyInput";

interface EmissoesVipFormProps {
  data: EmissoesVipData;
  onChange: (
    data: EmissoesVipData,
    options?: { manualFlag?: "azul" | "parcelamento" }
  ) => void;
}

const inputClass =
  "w-full rounded-xl border border-[#324156] bg-[#111C2E] px-3 py-2.5 text-sm text-slate-100 placeholder:text-[#7F91A8] transition-all duration-200 focus:border-[#38BDF8] focus:outline-none focus:ring-2 focus:ring-[#38BDF8]/25";
const labelClass = "mb-1 block text-xs font-semibold text-[#C7D2E1]";
const sectionClass =
  "space-y-4 rounded-2xl border border-[#314158] bg-[#172338] p-5 shadow-[0_12px_35px_rgba(0,0,0,0.22)]";

const flightTypes = [
  "DIRETO",
  "1 PARADA",
  "1 CONEXÃO",
  "2 PARADAS",
  "2 CONEXÕES",
];

function toNumber(value: string): number {
  return Number(value.replace(",", ".")) || 0;
}

export default function EmissoesVipForm({
  data,
  onChange,
}: EmissoesVipFormProps) {
  const update = <K extends keyof EmissoesVipData>(
    key: K,
    value: EmissoesVipData[K]
  ) => onChange({ ...data, [key]: value });

  const updateCompany = (companhia: AirlineMilesMode | "") => {
    onChange({
      ...data,
      companhia,
      cpm: companhia ? DEFAULT_CPM_BY_AIRLINE[companhia] : data.cpm,
    });
  };

  const updateDestino = (destino: string) => {
    onChange({
      ...data,
      destino,
      cidadeDestino:
        !data.cidadeDestino || data.cidadeDestino === data.destino
          ? destino
          : data.cidadeDestino,
    });
  };

  const isOneWay = data.tripType === "one_way";

  return (
    <div className="animate-fade-in space-y-5">
      <div className="mb-2 flex items-center gap-2">
        <div className="rounded-lg bg-[#38BDF8]/10 p-1.5">
          <svg
            className="h-4 w-4 text-[#38BDF8]"
            fill="none"
            stroke="currentColor"
            viewBox="0 0 24 24"
          >
            <path
              d="M11 5H6a2 2 0 00-2 2v11a2 2 0 002 2h11a2 2 0 002-2v-5m-1.414-9.414a2 2 0 112.828 2.828L11.828 15H9v-2.828l8.586-8.586z"
              strokeLinecap="round"
              strokeLinejoin="round"
              strokeWidth={2}
            />
          </svg>
        </div>
        <h3 className="text-base font-bold text-slate-100">
          Campos da oferta em milhas
        </h3>
      </div>

      <section className={sectionClass}>
        <h4 className="text-sm font-bold text-[#38BDF8]">Identificação</h4>
        <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
          <div>
            <label className={labelClass}>Companhia aérea *</label>
            <select
              className={inputClass}
              onChange={(event) =>
                updateCompany(event.target.value as AirlineMilesMode | "")
              }
              value={data.companhia}
            >
              <option value="">Selecione</option>
              <option value="LATAM">{AIRLINE_LABELS.LATAM}</option>
              <option value="AZUL">{AIRLINE_LABELS.AZUL}</option>
              <option value="SMILES_GOL">{AIRLINE_LABELS.SMILES_GOL}</option>
            </select>
          </div>
          <div>
            <label className={labelClass}>Tipo da viagem</label>
            <select
              className={inputClass}
              onChange={(event) =>
                update(
                  "tripType",
                  event.target.value as EmissoesVipData["tripType"]
                )
              }
              value={data.tripType}
            >
              <option value="">Auto</option>
              <option value="round_trip">Ida e volta</option>
              <option value="one_way">Somente ida</option>
            </select>
          </div>
          <div>
            <label className={labelClass}>Origem comercial *</label>
            <input
              className={inputClass}
              onChange={(event) => update("origem", event.target.value)}
              placeholder="Ex: Belo Horizonte"
              type="text"
              value={data.origem}
            />
          </div>
          <div>
            <label className={labelClass}>Destino comercial *</label>
            <input
              className={inputClass}
              onChange={(event) => updateDestino(event.target.value)}
              placeholder="Ex: Maceió"
              type="text"
              value={data.destino}
            />
          </div>
          <div>
            <label className={labelClass}>Cidade de destino para link</label>
            <input
              className={inputClass}
              onChange={(event) =>
                update("cidadeDestino", event.target.value)
              }
              placeholder="Default: destino comercial"
              type="text"
              value={data.cidadeDestino}
            />
          </div>
        </div>
      </section>

      <section className={sectionClass}>
        <h4 className="text-sm font-bold text-[#38BDF8]">Ida</h4>
        <div className="grid grid-cols-1 gap-4 sm:grid-cols-3">
          <div>
            <label className={labelClass}>Data de ida *</label>
            <input
              className={inputClass}
              onChange={(event) => update("dataIda", event.target.value)}
              placeholder="DD/MM/AAAA"
              type="text"
              value={data.dataIda}
            />
          </div>
          <div>
            <label className={labelClass}>Aeroporto origem ida *</label>
            <input
              className={inputClass}
              onChange={(event) =>
                update("aeroportoOrigemIda", event.target.value.toUpperCase())
              }
              placeholder="CNF"
              type="text"
              value={data.aeroportoOrigemIda}
            />
          </div>
          <div>
            <label className={labelClass}>Horário saída ida *</label>
            <input
              className={inputClass}
              onChange={(event) =>
                update("horarioIdaSaida", event.target.value)
              }
              placeholder="07:55"
              type="text"
              value={data.horarioIdaSaida}
            />
          </div>
          <div>
            <label className={labelClass}>Aeroporto destino ida *</label>
            <input
              className={inputClass}
              onChange={(event) =>
                update("aeroportoDestinoIda", event.target.value.toUpperCase())
              }
              placeholder="MCZ"
              type="text"
              value={data.aeroportoDestinoIda}
            />
          </div>
          <div>
            <label className={labelClass}>Horário chegada ida *</label>
            <input
              className={inputClass}
              onChange={(event) =>
                update("horarioIdaChegada", event.target.value)
              }
              placeholder="10:10"
              type="text"
              value={data.horarioIdaChegada}
            />
          </div>
          <div>
            <label className={labelClass}>Tipo da ida</label>
            <input
              className={inputClass}
              list="emissoes-vip-flight-types"
              onChange={(event) => update("tipoIda", event.target.value)}
              placeholder="DIRETO"
              type="text"
              value={data.tipoIda}
            />
          </div>
        </div>
      </section>

      <section className={sectionClass}>
        <h4 className="text-sm font-bold text-[#38BDF8]">
          Volta{isOneWay ? " (opcional)" : ""}
        </h4>
        <div className="grid grid-cols-1 gap-4 sm:grid-cols-3">
          <div>
            <label className={labelClass}>Data de volta{isOneWay ? "" : " *"}</label>
            <input
              className={inputClass}
              onChange={(event) => update("dataVolta", event.target.value)}
              placeholder="DD/MM/AAAA"
              type="text"
              value={data.dataVolta}
            />
          </div>
          <div>
            <label className={labelClass}>
              Aeroporto origem volta{isOneWay ? "" : " *"}
            </label>
            <input
              className={inputClass}
              onChange={(event) =>
                update("aeroportoOrigemVolta", event.target.value.toUpperCase())
              }
              placeholder="MCZ"
              type="text"
              value={data.aeroportoOrigemVolta}
            />
          </div>
          <div>
            <label className={labelClass}>
              Horário saída volta{isOneWay ? "" : " *"}
            </label>
            <input
              className={inputClass}
              onChange={(event) =>
                update("horarioVoltaSaida", event.target.value)
              }
              placeholder="18:05"
              type="text"
              value={data.horarioVoltaSaida}
            />
          </div>
          <div>
            <label className={labelClass}>
              Aeroporto destino volta{isOneWay ? "" : " *"}
            </label>
            <input
              className={inputClass}
              onChange={(event) =>
                update(
                  "aeroportoDestinoVolta",
                  event.target.value.toUpperCase()
                )
              }
              placeholder="CNF"
              type="text"
              value={data.aeroportoDestinoVolta}
            />
          </div>
          <div>
            <label className={labelClass}>
              Horário chegada volta{isOneWay ? "" : " *"}
            </label>
            <input
              className={inputClass}
              onChange={(event) =>
                update("horarioVoltaChegada", event.target.value)
              }
              placeholder="20:20"
              type="text"
              value={data.horarioVoltaChegada}
            />
          </div>
          <div>
            <label className={labelClass}>Tipo da volta</label>
            <input
              className={inputClass}
              list="emissoes-vip-flight-types"
              onChange={(event) => update("tipoVolta", event.target.value)}
              placeholder="DIRETO"
              type="text"
              value={data.tipoVolta}
            />
          </div>
        </div>
      </section>

      <section className={sectionClass}>
        <h4 className="text-sm font-bold text-[#38BDF8]">Precificação</h4>
        <div className="grid grid-cols-1 gap-4 sm:grid-cols-3">
          <div>
            <label className={labelClass}>Milhas identificadas *</label>
            <input
              className={inputClass}
              min={0}
              onChange={(event) => update("milhas", toNumber(event.target.value))}
              type="number"
              value={data.milhas}
            />
          </div>
          <div>
            <label className={labelClass}>Taxa de embarque *</label>
            <CurrencyInput
              className={inputClass}
              min={0}
              onValueChange={(value) => update("taxa", value ?? 0)}
              value={data.taxa}
            />
          </div>
          <div>
            <label className={labelClass}>CPM aplicado *</label>
            <input
              className={inputClass}
              min={0}
              onChange={(event) => update("cpm", toNumber(event.target.value))}
              step="0.01"
              type="number"
              value={data.cpm}
            />
          </div>
          <div>
            <label className={labelClass}>Lucro (%)</label>
            <input
              className={inputClass}
              min={0}
              onChange={(event) =>
                update("lucroPercentual", toNumber(event.target.value))
              }
              step="0.01"
              type="number"
              value={data.lucroPercentual}
            />
          </div>
          <div>
            <label className={labelClass}>Taxa maquininha / divisor</label>
            <input
              className={inputClass}
              min={0}
              onChange={(event) =>
                update("divisorMaquininha", toNumber(event.target.value))
              }
              step="0.0001"
              type="number"
              value={data.divisorMaquininha}
            />
          </div>
          <div>
            <label className={labelClass}>Adicional Azul</label>
            <CurrencyInput
              className={inputClass}
              min={0}
              onValueChange={(value) => update("adicionalAzulValor", value ?? 0)}
              value={data.adicionalAzulValor}
            />
          </div>
        </div>

        <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
          <label className="flex cursor-pointer items-center gap-3 rounded-xl border border-[#324156] bg-[#111C2E] px-4 py-3 text-sm font-medium text-[#C7D2E1]">
            <input
              checked={data.aplicarAdicionalAzul}
              className="h-4 w-4 rounded border-[#324156] bg-[#111C2E] text-[#38BDF8] focus:ring-[#38BDF8]/25"
              onChange={(event) => {
                onChange(
                  { ...data, aplicarAdicionalAzul: event.target.checked },
                  { manualFlag: "azul" }
                );
              }}
              type="checkbox"
            />
            Aplicar adicional Azul
          </label>
          <label className="flex cursor-pointer items-center gap-3 rounded-xl border border-[#324156] bg-[#111C2E] px-4 py-3 text-sm font-medium text-[#C7D2E1]">
            <input
              checked={data.parcelamentoPermitido}
              className="h-4 w-4 rounded border-[#324156] bg-[#111C2E] text-[#38BDF8] focus:ring-[#38BDF8]/25"
              onChange={(event) => {
                onChange(
                  { ...data, parcelamentoPermitido: event.target.checked },
                  { manualFlag: "parcelamento" }
                );
              }}
              type="checkbox"
            />
            Parcelamento permitido
          </label>
        </div>
      </section>

      <datalist id="emissoes-vip-flight-types">
        {flightTypes.map((type) => (
          <option key={type} value={type} />
        ))}
      </datalist>

      <p className="text-center text-xs text-slate-400">* Campos obrigatórios</p>
    </div>
  );
}
