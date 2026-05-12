"use client";

import { HotelDoData } from "@/types/hotelDo";

interface HotelDoFieldsFormProps {
  data: HotelDoData;
  onChange: (data: HotelDoData) => void;
}

const inputClass =
  "w-full rounded-xl border border-slate-200 bg-[#F7F8FA] px-3 py-2.5 text-sm text-[#344054] focus:outline-none focus:ring-2 focus:ring-[#0B3D91]/30 focus:border-[#0B3D91]/50 transition-all duration-200";
const labelClass = "mb-1 block text-xs font-semibold text-[#344054]";

export default function HotelDoFieldsForm({
  data,
  onChange,
}: HotelDoFieldsFormProps) {
  const update = <K extends keyof HotelDoData>(key: K, value: HotelDoData[K]) =>
    onChange({ ...data, [key]: value });

  return (
    <div className="animate-fade-in space-y-6">
      <div className="mb-2 flex items-center gap-2">
        <div className="rounded-lg bg-[#0B3D91]/10 p-1.5">
          <svg
            className="h-4 w-4 text-[#0B3D91]"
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
        <h3 className="text-base font-bold text-[#344054]">
          Campos extraidos - revise antes de gerar
        </h3>
      </div>

      <div className="space-y-5 rounded-2xl border border-slate-200 bg-white p-5 shadow-sm">
        <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
          <div>
            <label className={labelClass}>Destino *</label>
            <input
              className={inputClass}
              onChange={(event) => update("destino", event.target.value)}
              type="text"
              value={data.destino}
            />
          </div>
          <div>
            <label className={labelClass}>Periodo *</label>
            <input
              className={inputClass}
              onChange={(event) => update("periodo", event.target.value)}
              type="text"
              value={data.periodo}
            />
          </div>
          <div>
            <label className={labelClass}>Quantidade de passageiros *</label>
            <input
              className={inputClass}
              min={0}
              onChange={(event) =>
                update("quantidade_passageiros", Number(event.target.value) || 0)
              }
              type="number"
              value={data.quantidade_passageiros}
            />
          </div>
          <div>
            <label className={labelClass}>Companhia aérea principal</label>
            <input
              className={inputClass}
              onChange={(event) => update("airline", event.target.value)}
              placeholder="Ex: Azul, LATAM, GOL"
              type="text"
              value={data.airline}
            />
          </div>
          <div>
            <label className={labelClass}>Valor total *</label>
            <input
              className={inputClass}
              onChange={(event) => update("valor_total", event.target.value)}
              type="text"
              value={data.valor_total}
            />
          </div>
        </div>

        <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
          <div>
            <label className={labelClass}>Parcelas</label>
            <input
              className={inputClass}
              min={1}
              onChange={(event) =>
                update("parcelas", Number(event.target.value) || 1)
              }
              type="number"
              value={data.parcelas}
            />
          </div>
          <div className="flex items-end">
            <label className="flex cursor-pointer items-center gap-2 py-2.5">
              <input
                checked={data.translado_incluso}
                className="h-4 w-4 rounded border-slate-300 text-[#0B3D91] focus:ring-[#0B3D91]/30"
                onChange={(event) =>
                  update("translado_incluso", event.target.checked)
                }
                type="checkbox"
              />
              <span className="text-sm font-medium text-[#344054]">
                Translado incluso
              </span>
            </label>
          </div>
        </div>

        <hr className="border-slate-100" />

        <div className="grid grid-cols-1 gap-4 sm:grid-cols-3">
          <div>
            <label className={labelClass}>Companhia aérea da ida</label>
            <input
              className={inputClass}
              onChange={(event) => update("airline_ida", event.target.value)}
              placeholder="Ex: Azul"
              type="text"
              value={data.airline_ida}
            />
          </div>
          <div>
            <label className={labelClass}>Data da ida *</label>
            <input
              className={inputClass}
              onChange={(event) => update("data_ida", event.target.value)}
              type="text"
              value={data.data_ida}
            />
          </div>
          <div>
            <label className={labelClass}>Origem da ida *</label>
            <input
              className={inputClass}
              onChange={(event) => update("origem_ida", event.target.value)}
              type="text"
              value={data.origem_ida}
            />
          </div>
          <div>
            <label className={labelClass}>Horario de saida da ida *</label>
            <input
              className={inputClass}
              onChange={(event) =>
                update("horario_saida_ida", event.target.value)
              }
              type="text"
              value={data.horario_saida_ida}
            />
          </div>
          <div>
            <label className={labelClass}>Destino da ida *</label>
            <input
              className={inputClass}
              onChange={(event) => update("destino_ida", event.target.value)}
              type="text"
              value={data.destino_ida}
            />
          </div>
          <div>
            <label className={labelClass}>Horario de chegada da ida *</label>
            <input
              className={inputClass}
              onChange={(event) =>
                update("horario_chegada_ida", event.target.value)
              }
              type="text"
              value={data.horario_chegada_ida}
            />
          </div>
          <div>
            <label className={labelClass}>Tipo de voo da ida</label>
            <input
              className={inputClass}
              onChange={(event) => update("tipo_voo_ida", event.target.value)}
              type="text"
              value={data.tipo_voo_ida}
            />
          </div>
        </div>

        <hr className="border-slate-100" />

        <div className="grid grid-cols-1 gap-4 sm:grid-cols-3">
          <div>
            <label className={labelClass}>Companhia aérea da volta</label>
            <input
              className={inputClass}
              onChange={(event) => update("airline_volta", event.target.value)}
              placeholder="Ex: LATAM"
              type="text"
              value={data.airline_volta}
            />
          </div>
          <div>
            <label className={labelClass}>Data da volta *</label>
            <input
              className={inputClass}
              onChange={(event) => update("data_volta", event.target.value)}
              type="text"
              value={data.data_volta}
            />
          </div>
          <div>
            <label className={labelClass}>Origem da volta *</label>
            <input
              className={inputClass}
              onChange={(event) => update("origem_volta", event.target.value)}
              type="text"
              value={data.origem_volta}
            />
          </div>
          <div>
            <label className={labelClass}>Horario de saida da volta *</label>
            <input
              className={inputClass}
              onChange={(event) =>
                update("horario_saida_volta", event.target.value)
              }
              type="text"
              value={data.horario_saida_volta}
            />
          </div>
          <div>
            <label className={labelClass}>Destino da volta *</label>
            <input
              className={inputClass}
              onChange={(event) => update("destino_volta", event.target.value)}
              type="text"
              value={data.destino_volta}
            />
          </div>
          <div>
            <label className={labelClass}>Horario de chegada da volta *</label>
            <input
              className={inputClass}
              onChange={(event) =>
                update("horario_chegada_volta", event.target.value)
              }
              type="text"
              value={data.horario_chegada_volta}
            />
          </div>
          <div>
            <label className={labelClass}>Tipo de voo da volta</label>
            <input
              className={inputClass}
              onChange={(event) =>
                update("tipo_voo_volta", event.target.value)
              }
              type="text"
              value={data.tipo_voo_volta}
            />
          </div>
        </div>

        <hr className="border-slate-100" />

        <div className="grid grid-cols-1 gap-4 sm:grid-cols-3">
          <div>
            <label className={labelClass}>Hotel *</label>
            <input
              className={inputClass}
              onChange={(event) => update("hotel", event.target.value)}
              type="text"
              value={data.hotel}
            />
          </div>
          <div>
            <label className={labelClass}>Alimentacao *</label>
            <input
              className={inputClass}
              onChange={(event) => update("alimentacao", event.target.value)}
              type="text"
              value={data.alimentacao}
            />
          </div>
          <div>
            <label className={labelClass}>Quarto *</label>
            <input
              className={inputClass}
              onChange={(event) => update("quarto", event.target.value)}
              type="text"
              value={data.quarto}
            />
          </div>
        </div>
      </div>

      <p className="text-center text-xs text-slate-400">* Campos obrigatorios</p>
    </div>
  );
}
