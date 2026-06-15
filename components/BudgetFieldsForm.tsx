"use client";

import { BudgetData, FlightInfo } from "@/types/budget";
import { passengerSummary } from "@/lib/passengers";
import {
  calculatePerPersonPrice,
  selectBudgetTotalForPerPerson,
} from "@/lib/proposal/perPersonPricing";
import { formatCurrencyBRL, parseCurrencyInput } from "@/lib/currency";
import CurrencyInput from "./shared/CurrencyInput";

interface BudgetFieldsFormProps {
  data: BudgetData;
  onChange: (data: BudgetData) => void;
}

const inputClass =
  "w-full rounded-xl border border-[#324156] bg-[#111C2E] px-3 py-2.5 text-sm text-slate-100 placeholder:text-[#7F91A8] transition-all duration-200 focus:border-[#38BDF8] focus:outline-none focus:ring-2 focus:ring-[#38BDF8]/25";
const labelClass = "block text-xs font-semibold text-[#C7D2E1] mb-1";
const sectionClass = "space-y-3";

function shouldSyncLuggage(currentValue: string, previousCount: number) {
  const current = String(currentValue || "").trim();
  return !current || (previousCount > 0 && current === String(previousCount));
}

function roundCurrency(value: number) {
  return Math.round((value + Number.EPSILON) * 100) / 100;
}

function numericPercent(value: BudgetData["couponPercent"]) {
  const parsed = Number(String(value ?? "").replace(",", "."));
  return Number.isFinite(parsed) && parsed > 0 ? parsed : 0;
}

function hasPreCouponPricing(data: BudgetData) {
  return (
    data.layout === "azul_viagens_pre_coupon" ||
    data.sourceType === "azul_viagens_pre_coupon" ||
    parseCurrencyInput(data.basePackagePrice) !== null ||
    parseCurrencyInput(data.chargesPrice) !== null ||
    parseCurrencyInput(data.boardingTaxPrice) !== null ||
    parseCurrencyInput(data.originalTotalPrice) !== null
  );
}

function recalculatePreCouponPricing(data: BudgetData): BudgetData {
  if (!hasPreCouponPricing(data)) return data;

  const basePackagePrice = parseCurrencyInput(data.basePackagePrice);
  const chargesPrice = parseCurrencyInput(data.chargesPrice) ?? 0;
  const boardingTaxPrice = parseCurrencyInput(data.boardingTaxPrice) ?? 0;
  const explicitOriginal = parseCurrencyInput(data.originalTotalPrice);

  if (basePackagePrice === null) return data;

  const originalTotalPrice =
    explicitOriginal ?? roundCurrency(basePackagePrice + chargesPrice + boardingTaxPrice);
  const couponPercent = numericPercent(data.couponPercent);
  const couponApplied =
    Boolean(data.usedDiscountCoupon || data.usedCouponDiscount) && couponPercent > 0;
  const payingPassengers = Math.max(0, Number(data.adultsCount || 0)) +
    Math.max(0, Number(data.childrenCount || 0));

  if (!couponApplied) {
    return {
      ...data,
      originalTotalPrice,
      dePrice: originalTotalPrice,
      porPrice: "",
      couponDiscountValue: "",
      promotionalBasePrice: "",
      finalPrice: originalTotalPrice,
      pricePerPerson: payingPassengers > 0 ? roundCurrency(originalTotalPrice / payingPassengers) : "",
      totalPrice: originalTotalPrice,
      usedDiscountCoupon: false,
      usedCouponDiscount: false,
    };
  }

  const couponDiscountValue = roundCurrency(basePackagePrice * (couponPercent / 100));
  const promotionalBasePrice = roundCurrency(basePackagePrice - couponDiscountValue);
  const finalPrice = roundCurrency(
    promotionalBasePrice + chargesPrice + boardingTaxPrice
  );

  return {
    ...data,
    originalTotalPrice,
    couponPercent,
    couponDiscountValue,
    promotionalBasePrice,
    finalPrice,
    pricePerPerson: payingPassengers > 0 ? roundCurrency(finalPrice / payingPassengers) : "",
    dePrice: originalTotalPrice,
    porPrice: finalPrice,
    totalPrice: finalPrice,
    discountAmount: roundCurrency(originalTotalPrice - finalPrice),
    usedDiscountCoupon: true,
    usedCouponDiscount: true,
  };
}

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
      <p className="flex items-center gap-1.5 text-sm font-bold text-[#38BDF8]">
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
  const update = <K extends keyof BudgetData>(key: K, value: BudgetData[K]) => {
    onChange({ ...data, [key]: value });
  };
  const updateCouponDiscount = (checked: boolean) => {
    const nextData = {
      ...data,
      usedDiscountCoupon: checked,
      usedCouponDiscount: checked,
    };
    onChange(recalculatePreCouponPricing(nextData));
  };
  const updatePreCouponField = <K extends keyof BudgetData>(
    key: K,
    value: BudgetData[K]
  ) => {
    onChange(recalculatePreCouponPricing({ ...data, [key]: value }));
  };

  const updatePassengerCount = (
    key: "adultsCount" | "childrenCount" | "infantsCount",
    value: number
  ) => {
    const previousEligible =
      data.adultsCount + data.childrenCount || data.passengersCount;
    const summary = passengerSummary({ ...data, [key]: value });
    const nextData: BudgetData = {
      ...data,
      [key]: value,
      adultsCount: summary.adultsCount,
      childrenCount: summary.childrenCount,
      infantsCount: summary.infantsCount,
      passengersTotal: summary.passengersTotal,
      passengersLabel: summary.passengersLabel,
      passengers: summary.passengersLabel,
      passengersCount: summary.passengersTotal,
    };

    if (shouldSyncLuggage(data.carryOnBags, previousEligible)) {
      nextData.carryOnBags = summary.baggageEligiblePassengers
        ? String(summary.baggageEligiblePassengers)
        : "";
    }
    if (shouldSyncLuggage(data.personalItems, previousEligible)) {
      nextData.personalItems = summary.baggageEligiblePassengers
        ? String(summary.baggageEligiblePassengers)
        : "";
    }

    onChange(recalculatePreCouponPricing(nextData));
  };

  const updatePassengerLabel = (value: string) => {
    onChange({
      ...data,
      passengers: value,
      passengersLabel: value,
    });
  };
  const updateTransferIncluded = (checked: boolean) => {
    onChange({
      ...data,
      transferIncluded: checked,
      transferIncludedSource: "manual",
      transferDescription:
        checked && !data.transferDescription
          ? data.transferDescriptionCandidate || ""
          : data.transferDescription,
    });
  };
  const perPerson = calculatePerPersonPrice({
    totalPrice: selectBudgetTotalForPerPerson({
      porPrice: data.porPrice,
      finalPrice: data.finalPrice,
      totalPrice: data.totalPrice,
    }),
    adultsCount: data.adultsCount,
    childrenCount: data.childrenCount,
    infantsCount: data.infantsCount,
  });
  const showPreCouponPricing = hasPreCouponPricing(data);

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
            <label className={labelClass}>Destino *</label>
            <input type="text" value={data.destination} onChange={(event) => update("destination", event.target.value)} placeholder="Porto Seguro" className={inputClass} />
          </div>
          <div>
            <label className={labelClass}>Período *</label>
            <input type="text" value={data.period} onChange={(event) => update("period", event.target.value)} placeholder="24/08/2026 a 28/08/2026" className={inputClass} />
          </div>
          <div>
            <label className={labelClass}>Valor total *</label>
            <CurrencyInput value={data.totalPrice} onValueChange={(value) => update("totalPrice", value)} placeholder="R$ 2.940,00" className={inputClass} />
          </div>
          <div>
            <label className={labelClass}>Valor original / De</label>
            <CurrencyInput value={data.dePrice} onValueChange={(value) => update("dePrice", value)} placeholder="R$ 4.425,64" className={inputClass} />
          </div>
          <div>
            <label className={labelClass}>Valor promocional / Por</label>
            <CurrencyInput value={data.porPrice} onValueChange={(value) => update("porPrice", value)} placeholder="R$ 4.007,66" className={inputClass} />
          </div>
          <div>
            <label className={labelClass}>Código do cupom</label>
            <input type="text" value={data.couponCode} onChange={(event) => update("couponCode", event.target.value.toUpperCase())} placeholder="OFERTA10" className={inputClass} />
          </div>
          <div className="flex items-end">
            <label className="flex items-center gap-2 cursor-pointer py-2.5">
              <input
                type="checkbox"
                checked={data.usedDiscountCoupon || Boolean(data.usedCouponDiscount)}
                onChange={(event) => updateCouponDiscount(event.target.checked)}
                className="h-4 w-4 rounded border-[#324156] bg-[#111C2E] text-[#38BDF8] focus:ring-[#38BDF8]/25"
              />
              <span className="text-sm font-medium text-[#C7D2E1]">
                Cupom de desconto aplicado
              </span>
            </label>
          </div>
          {showPreCouponPricing && (
            <div className="sm:col-span-2 rounded-xl border border-[#38BDF8]/20 bg-[#0B1628]/70 p-4">
              <div className="mb-3 flex flex-wrap items-center justify-between gap-2">
                <p className="text-sm font-bold text-[#38BDF8]">
                  Azul Viagens pre-cupom
                </p>
                <span className="rounded-full bg-[#38BDF8]/10 px-2.5 py-1 text-[11px] font-semibold text-[#93DDFE]">
                  Cupom aplicado sobre a base do pacote
                </span>
              </div>
              <div className="grid grid-cols-1 gap-4 sm:grid-cols-4">
                <div>
                  <label className={labelClass}>Base do pacote</label>
                  <CurrencyInput
                    value={data.basePackagePrice}
                    onValueChange={(value) =>
                      updatePreCouponField("basePackagePrice", value)
                    }
                    placeholder="R$ 3.050,07"
                    className={inputClass}
                  />
                </div>
                <div>
                  <label className={labelClass}>Encargos</label>
                  <CurrencyInput
                    value={data.chargesPrice}
                    onValueChange={(value) =>
                      updatePreCouponField("chargesPrice", value)
                    }
                    placeholder="R$ 83,96"
                    className={inputClass}
                  />
                </div>
                <div>
                  <label className={labelClass}>Taxa embarque/imposto</label>
                  <CurrencyInput
                    value={data.boardingTaxPrice}
                    onValueChange={(value) =>
                      updatePreCouponField("boardingTaxPrice", value)
                    }
                    placeholder="R$ 189,22"
                    className={inputClass}
                  />
                </div>
                <div>
                  <label className={labelClass}>Percentual do cupom (%)</label>
                  <input
                    type="number"
                    min={0}
                    step="0.01"
                    value={data.couponPercent ?? ""}
                    onChange={(event) =>
                      updatePreCouponField("couponPercent", event.target.value)
                    }
                    placeholder="10"
                    className={inputClass}
                  />
                </div>
                <div>
                  <label className={labelClass}>Valor original</label>
                  <CurrencyInput
                    value={data.originalTotalPrice}
                    onValueChange={(value) =>
                      updatePreCouponField("originalTotalPrice", value)
                    }
                    placeholder="R$ 3.323,25"
                    className={inputClass}
                  />
                </div>
                <div>
                  <label className={labelClass}>Valor do desconto</label>
                  <input
                    type="text"
                    readOnly
                    value={formatCurrencyBRL(data.couponDiscountValue)}
                    className={`${inputClass} opacity-80`}
                  />
                </div>
                <div>
                  <label className={labelClass}>Base com cupom</label>
                  <input
                    type="text"
                    readOnly
                    value={formatCurrencyBRL(data.promotionalBasePrice)}
                    className={`${inputClass} opacity-80`}
                  />
                </div>
                <div>
                  <label className={labelClass}>Valor final com cupom</label>
                  <input
                    type="text"
                    readOnly
                    value={formatCurrencyBRL(data.finalPrice)}
                    className={`${inputClass} opacity-80`}
                  />
                </div>
              </div>
            </div>
          )}
          <div className="sm:col-span-2">
            <label className={labelClass}>Companhia aérea</label>
            <input type="text" value={data.airline} onChange={(event) => update("airline", event.target.value)} placeholder="Ex: Azul Linhas Aéreas, LATAM, GOL" className={inputClass} />
          </div>
        </div>

        <div className="space-y-3 rounded-xl border border-[#26364A] bg-[#111C2E]/55 p-4">
          <p className="text-sm font-bold text-[#38BDF8]">Passageiros</p>
          <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
            <div>
              <label className={labelClass}>Adultos *</label>
              <input type="number" min={0} value={data.adultsCount} onChange={(event) => updatePassengerCount("adultsCount", Number(event.target.value) || 0)} className={inputClass} />
            </div>
            <div>
              <label className={labelClass}>Crianças</label>
              <input type="number" min={0} value={data.childrenCount} onChange={(event) => updatePassengerCount("childrenCount", Number(event.target.value) || 0)} className={inputClass} />
            </div>
            <div>
              <label className={labelClass}>Bebês/infantes</label>
              <input type="number" min={0} value={data.infantsCount} onChange={(event) => updatePassengerCount("infantsCount", Number(event.target.value) || 0)} className={inputClass} />
            </div>
          </div>
          <div>
            <label className={labelClass}>Label final dos passageiros *</label>
            <input
              type="text"
              value={data.passengersLabel || data.passengers}
              onChange={(event) => updatePassengerLabel(event.target.value)}
              placeholder="2 adultos e 1 criança"
              className={inputClass}
            />
            <p className="mt-1 text-[11px] text-[#93A4B8]">
              Atualizado automaticamente pelas quantidades; também aceita ajuste manual.
            </p>
          </div>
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

        <hr className="border-[#26364A]" />
        <FlightFields label="IDA" flight={data.outboundFlight} onChange={(flight) => update("outboundFlight", flight)} />
        <hr className="border-[#26364A]" />
        <FlightFields label="VOLTA" flight={data.returnFlight} onChange={(flight) => update("returnFlight", flight)} />
        <hr className="border-[#26364A]" />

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
                onChange={(event) => updateTransferIncluded(event.target.checked)}
                className="h-4 w-4 rounded border-[#324156] bg-[#111C2E] text-[#38BDF8] focus:ring-[#38BDF8]/25"
              />
              <span className="text-sm font-medium text-[#C7D2E1]">
                Translado incluso
              </span>
            </label>
            {data.transferDetected && !data.transferIncluded && (
              <p className="ml-6 text-xs text-[#93A4B8]">
                Traslado detectado no print. Marque a opção para incluir na proposta.
              </p>
            )}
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
