"use client";

import { useState } from "react";
import { HotelDoData } from "@/types/hotelDo";
import { passengerSummary } from "@/lib/passengers";
import {
  formatEventDistanceLabel,
  parsePositiveDistance,
} from "@/lib/hotelDoEvent";
import {
  calculatePerPersonPrice,
  selectHotelDoTotalForPerPerson,
} from "@/lib/proposal/perPersonPricing";
import CurrencyInput from "./shared/CurrencyInput";

interface HotelDoFieldsFormProps {
  data: HotelDoData;
  onChange: (data: HotelDoData) => void;
}

const inputClass =
  "w-full rounded-xl border border-[#324156] bg-[#111C2E] px-3 py-2.5 text-sm text-slate-100 placeholder:text-[#7F91A8] transition-all duration-200 focus:border-[#38BDF8] focus:outline-none focus:ring-2 focus:ring-[#38BDF8]/25";
const labelClass = "mb-1 block text-xs font-semibold text-[#C7D2E1]";

export default function HotelDoFieldsForm({
  data,
  onChange,
}: HotelDoFieldsFormProps) {
  const [distanceFocused, setDistanceFocused] = useState(false);
  const [distanceDraft, setDistanceDraft] = useState(
    String(data.eventDistanceValue ?? "").replace(".", ",")
  );

  const update = <K extends keyof HotelDoData>(key: K, value: HotelDoData[K]) =>
    onChange({ ...data, [key]: value });

  const updateEventFields = (
    changes: Partial<
      Pick<
        HotelDoData,
        "eventDistanceUnit" | "eventDistanceValue" | "isEventQuote"
      >
    >
  ) => {
    const nextData = { ...data, ...changes };
    onChange({
      ...nextData,
      eventDistanceLabel: formatEventDistanceLabel(nextData),
    });
  };

  const updatePassengerCount = (
    key: "adultsCount" | "childrenCount" | "infantsCount",
    value: number
  ) => {
    const summary = passengerSummary({ ...data, [key]: value });

    onChange({
      ...data,
      [key]: value,
      adultsCount: summary.adultsCount,
      childrenCount: summary.childrenCount,
      infantsCount: summary.infantsCount,
      quantidade_passageiros: summary.passengersTotal,
      passengersTotal: summary.passengersTotal,
      passengersCount: summary.passengersTotal,
      passengersLabel: summary.passengersLabel,
      passengers: summary.passengersLabel,
      carryOnBags: summary.baggageEligiblePassengers
        ? String(summary.baggageEligiblePassengers)
        : "",
      personalItems: summary.baggageEligiblePassengers
        ? String(summary.baggageEligiblePassengers)
        : "",
    });
  };

  const updateLegacyPassengerTotal = (value: number) => {
    const label =
      value > 0 ? `${value} passageiro${value === 1 ? "" : "s"}` : "";

    onChange({
      ...data,
      quantidade_passageiros: value,
      adultsCount: 0,
      childrenCount: 0,
      infantsCount: 0,
      passengersTotal: value,
      passengersCount: value,
      passengersLabel: label,
      passengers: label,
      carryOnBags: value ? String(value) : "",
      personalItems: value ? String(value) : "",
    });
  };
  const updateTransferIncluded = (checked: boolean) => {
    onChange({
      ...data,
      translado_incluso: checked,
      transferIncluded: checked,
      transferIncludedSource: "manual",
      transferDescription:
        checked && !data.transferDescription
          ? data.transferDescriptionCandidate || ""
          : data.transferDescription,
      transferOutboundDate:
        checked && !data.transferOutboundDate
          ? data.transferOutboundDateCandidate || ""
          : data.transferOutboundDate,
      transferOutboundTime:
        checked && !data.transferOutboundTime
          ? data.transferOutboundTimeCandidate || ""
          : data.transferOutboundTime,
      transferReturnDate:
        checked && !data.transferReturnDate
          ? data.transferReturnDateCandidate || ""
          : data.transferReturnDate,
      transferReturnTime:
        checked && !data.transferReturnTime
          ? data.transferReturnTimeCandidate || ""
          : data.transferReturnTime,
    });
  };
  const perPerson = calculatePerPersonPrice({
    totalPrice: selectHotelDoTotalForPerPerson({
      totalPrice: data.valor_total,
      finalPrice: data.totalPrice,
      manualTotalPrice: (
        data as HotelDoData & { manualTotalPrice?: string | number | null }
      ).manualTotalPrice,
    }),
    adultsCount: data.adultsCount,
    childrenCount: data.childrenCount,
    infantsCount: data.infantsCount,
  });

  return (
    <div className="animate-fade-in space-y-6">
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
          Campos extraidos - revise antes de gerar
        </h3>
      </div>

      <div className="space-y-5 rounded-2xl border border-[#314158] bg-[#172338] p-5 shadow-[0_12px_35px_rgba(0,0,0,0.22)]">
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
            <CurrencyInput
              className={inputClass}
              onValueChange={(value) => update("valor_total", value)}
              value={data.valor_total}
            />
          </div>
        </div>

        <div className="space-y-3 rounded-xl border border-[#26364A] bg-[#111C2E]/55 p-4">
          <p className="text-sm font-bold text-[#38BDF8]">Passageiros</p>
          <div className="grid grid-cols-1 gap-4 sm:grid-cols-4">
            <div>
              <label className={labelClass}>Adultos *</label>
              <input
                className={inputClass}
                min={0}
                onChange={(event) =>
                  updatePassengerCount("adultsCount", Number(event.target.value) || 0)
                }
                type="number"
                value={data.adultsCount}
              />
            </div>
            <div>
              <label className={labelClass}>Crianças</label>
              <input
                className={inputClass}
                min={0}
                onChange={(event) =>
                  updatePassengerCount("childrenCount", Number(event.target.value) || 0)
                }
                type="number"
                value={data.childrenCount}
              />
            </div>
            <div>
              <label className={labelClass}>Bebês/infantes</label>
              <input
                className={inputClass}
                min={0}
                onChange={(event) =>
                  updatePassengerCount("infantsCount", Number(event.target.value) || 0)
                }
                type="number"
                value={data.infantsCount}
              />
            </div>
            <div>
              <label className={labelClass}>Total sem classificação</label>
              <input
                className={inputClass}
                min={0}
                onChange={(event) =>
                  updateLegacyPassengerTotal(Number(event.target.value) || 0)
                }
                type="number"
                value={data.quantidade_passageiros}
              />
            </div>
          </div>
          <p className="text-sm font-semibold text-[#C7D2E1]">
            Label final: {data.passengersLabel || data.passengers || "Não informado"}
          </p>
          <p className="text-[11px] text-[#93A4B8]">
            Editar o total sem classificação mantém o fluxo legado quando o print não informa as categorias.
          </p>
        </div>

        <div className="rounded-xl border border-[#38BDF8]/25 bg-[#0EA5E9]/10 p-4">
          <p className="text-sm font-bold text-[#38BDF8]">Valor por pessoa</p>
          {perPerson.pricePerPersonLabel ? (
            <div className="mt-2 grid grid-cols-1 gap-3 text-sm text-[#C7D2E1] sm:grid-cols-3">
              <p>
                <span className="block text-[11px] font-bold uppercase text-[#93A4B8]">
                  Valor
                </span>
                <strong className="text-base text-slate-100">
                  {perPerson.pricePerPersonLabel}
                </strong>
              </p>
              <p>
                <span className="block text-[11px] font-bold uppercase text-[#93A4B8]">
                  Base de calculo
                </span>
                {perPerson.payingPassengers} pagante
                {perPerson.payingPassengers === 1 ? "" : "s"}
              </p>
              <p>
                <span className="block text-[11px] font-bold uppercase text-[#93A4B8]">
                  Bebes nao pagantes
                </span>
                {perPerson.nonPayingInfants}
              </p>
            </div>
          ) : (
            <p className="mt-2 text-sm text-[#93A4B8]">{perPerson.warning}</p>
          )}
          {perPerson.passengerBreakdownLabel && (
            <p className="mt-2 text-xs font-semibold text-[#93A4B8]">
              {perPerson.passengerBreakdownLabel}
            </p>
          )}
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
            <div>
            <label className="flex cursor-pointer items-center gap-2 py-2.5">
              <input
                checked={data.translado_incluso}
                className="h-4 w-4 rounded border-[#324156] bg-[#111C2E] text-[#38BDF8] focus:ring-[#38BDF8]/25"
                onChange={(event) => updateTransferIncluded(event.target.checked)}
                type="checkbox"
              />
              <span className="text-sm font-medium text-[#C7D2E1]">
                Translado incluso
              </span>
            </label>
            {data.transferDetected && !data.translado_incluso && (
              <p className="text-xs text-[#93A4B8]">
                Traslado detectado no print. Marque a opção acima para incluir na proposta.
              </p>
            )}
            </div>
          </div>
        </div>

        <div className="space-y-3 rounded-xl border border-[#26364A] bg-[#111C2E]/55 p-4">
          <label className="flex cursor-pointer items-center gap-2">
            <input
              checked={Boolean(data.isEventQuote)}
              className="h-4 w-4 rounded border-[#324156] bg-[#111C2E] text-[#38BDF8] focus:ring-[#38BDF8]/25"
              onChange={(event) =>
                updateEventFields({ isEventQuote: event.target.checked })
              }
              type="checkbox"
            />
            <span className="text-sm font-medium text-[#C7D2E1]">
              Cotação para evento?
            </span>
          </label>

          {data.isEventQuote && (
            <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
              <div>
                <label className={labelClass}>Distância até o evento</label>
                <input
                  className={inputClass}
                  inputMode="decimal"
                  min={0}
                  onBlur={() => setDistanceFocused(false)}
                  onChange={(event) => {
                    setDistanceDraft(event.target.value);
                    updateEventFields({
                      eventDistanceValue: parsePositiveDistance(event.target.value),
                    });
                  }}
                  onFocus={() => {
                    setDistanceFocused(true);
                    setDistanceDraft(
                      String(data.eventDistanceValue ?? "").replace(".", ",")
                    );
                  }}
                  placeholder={data.eventDistanceUnit === "km" ? "2,5" : "500"}
                  type="text"
                  value={
                    distanceFocused
                      ? distanceDraft
                      : String(data.eventDistanceValue ?? "").replace(".", ",")
                  }
                />
              </div>
              <div>
                <label className={labelClass}>Unidade</label>
                <select
                  className={inputClass}
                  onChange={(event) =>
                    updateEventFields({
                      eventDistanceUnit: event.target.value as "m" | "km",
                    })
                  }
                  value={data.eventDistanceUnit || "m"}
                >
                  <option value="m">metros</option>
                  <option value="km">km</option>
                </select>
              </div>
              {data.eventDistanceLabel && (
                <p className="text-sm font-semibold text-[#C7D2E1] sm:col-span-2">
                  Distância informada: {data.eventDistanceLabel}
                </p>
              )}
            </div>
          )}
        </div>

        <hr className="border-[#26364A]" />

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

        <hr className="border-[#26364A]" />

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

        <hr className="border-[#26364A]" />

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
