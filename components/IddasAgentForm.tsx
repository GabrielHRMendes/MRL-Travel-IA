"use client";

import { useEffect, useMemo, useRef, useState } from "react";
import {
  AlertCircle,
  Building2,
  CheckCircle2,
  Clock3,
  FileSearch,
  Hotel,
  LinkIcon,
  Plane,
  RotateCcw,
  Save,
  Ticket,
  Users,
} from "lucide-react";
import type { AgentConfig } from "@/types/agent";
import type {
  IddasBuscarPayload,
  IddasBuscarResponse,
  IddasFlight,
  IddasHistoryEntry,
  IddasPassenger,
  IddasResult,
} from "@/types/iddas";
import {
  generateIddasWhatsappMessage,
  readIddasHistory,
  saveIddasHistoryEntry,
  saveLocalIddasReservation,
} from "@/lib/iddas";
import ErrorMessage from "./ErrorMessage";
import ExportButtons from "./proposal/ExportButtons";

type Props = {
  agent: AgentConfig;
};

const inputClass =
  "w-full rounded-xl border border-[#324156] bg-[#111C2E] px-3 py-2.5 text-sm text-slate-100 placeholder:text-[#7F91A8] transition-all duration-200 focus:border-[#38BDF8] focus:outline-none focus:ring-2 focus:ring-[#38BDF8]/25";
const labelClass = "mb-1 block text-xs font-semibold text-[#C7D2E1]";

async function fetchWithTimeout(
  url: string,
  options: RequestInit,
  timeoutMs = 30000
) {
  const controller = new AbortController();
  const timeout = setTimeout(() => controller.abort(), timeoutMs);
  try {
    return await fetch(url, { ...options, signal: controller.signal });
  } finally {
    clearTimeout(timeout);
  }
}

function airlineColor(airline: string) {
  if (airline === "LATAM") return "from-[#5B1BAA] to-[#E2293F]";
  if (airline === "GOL") return "from-[#F97316] to-[#EF4444]";
  if (airline === "Azul") return "from-[#0066B3] to-[#38BDF8]";
  return "from-[#1F2937] to-[#64748B]";
}

function FlightCard({ flight }: { flight: IddasFlight }) {
  return (
    <section className="rounded-2xl border border-[#314158] bg-[#1D2A40] p-4 text-slate-100">
      <div className="flex flex-wrap items-start justify-between gap-3">
        <div className="flex items-center gap-2">
          <Plane className="h-4 w-4 text-[#38BDF8]" />
          <p className="text-sm font-black">
            {flight.airline || "Cia"} {flight.flightNumber || ""}
          </p>
          <span
            className={`rounded-lg px-2 py-1 text-[10px] font-black ${
              flight.direction === "ida"
                ? "bg-blue-100 text-blue-700"
                : "bg-orange-100 text-orange-700"
            }`}
          >
            {flight.direction === "volta" ? "Volta" : "Ida"}
          </span>
        </div>
        {flight.locator && (
          <span className="rounded-lg bg-slate-600 px-2 py-1 text-[10px] font-black">
            {flight.locator}
          </span>
        )}
      </div>

      <div className="mt-4 grid grid-cols-[1fr_auto_1fr] items-center gap-4">
        <div>
          <p className="text-xl font-black">{flight.departureTime || "--:--"}</p>
          <p className="text-lg font-black">{flight.origin || "---"}</p>
          <p className="text-xs font-semibold text-slate-300">
            {flight.originCity || "Origem"}
          </p>
          <p className="text-xs font-semibold text-slate-300">
            {flight.departureDate || "--/--/----"}
          </p>
        </div>
        <div className="text-center text-xs font-black text-slate-300">
          <div className="mb-1">→</div>
          <div>{flight.stops || "tipo nao informado"}</div>
        </div>
        <div className="text-right">
          <p className="text-xl font-black">{flight.arrivalTime || "--:--"}</p>
          <p className="text-lg font-black">{flight.destination || "---"}</p>
          <p className="text-xs font-semibold text-slate-300">
            {flight.destinationCity || "Destino"}
          </p>
          <p className="text-xs font-semibold text-slate-300">
            {flight.arrivalDate || "--/--/----"}
          </p>
        </div>
      </div>
    </section>
  );
}

function PassengerCard({ passenger }: { passenger: IddasPassenger }) {
  return (
    <div className="rounded-xl border border-[#314158] bg-[#111C2E] px-4 py-3">
      <p className="font-black text-slate-100">{passenger.name || "Nome nao informado"}</p>
      <p className="mt-1 text-xs font-semibold text-[#93A4B8]">
        CPF: {passenger.cpf || "nao informado"} | Nasc:{" "}
        {passenger.birthDate || "nao informado"}
      </p>
      <p className="text-xs font-semibold text-[#93A4B8]">
        Tel: {passenger.phone || "nao informado"} | {passenger.email || "e-mail nao informado"}
      </p>
    </div>
  );
}

function ReservationPreview({ result }: { result: IddasResult }) {
  const reservation = result.reservation;
  const firstAirline = reservation.flights[0]?.airline || "";
  const hasFlights = reservation.flights.length > 0;
  const hasHotels = reservation.hotels.length > 0;
  const hasPassengers = reservation.passengersCount > 0;

  return (
    <div className="overflow-hidden rounded-[28px] border border-[#314158] bg-[#172338] shadow-xl">
      <header className={`bg-gradient-to-r ${airlineColor(firstAirline)} px-7 py-6 text-white`}>
        <h3 className="text-2xl font-black">{reservation.title || "Reserva IDDAS"}</h3>
        <p className="mt-1 text-sm font-bold opacity-85">{reservation.company}</p>
      </header>

      <main className="space-y-5 p-5">
        <div className="flex flex-wrap gap-2">
          {hasFlights && (
          <span className="rounded-full bg-[#0EA5E9]/20 px-3 py-1 text-xs font-black text-[#38BDF8]">
            ✈ {reservation.flights.length} voo(s)
          </span>
          )}
          {hasHotels && (
          <span className="rounded-full bg-slate-600/40 px-3 py-1 text-xs font-black text-slate-200">
            🏨 {reservation.hotels.length} hotel(is)
          </span>
          )}
          {hasPassengers && (
          <span className="rounded-full bg-slate-600/40 px-3 py-1 text-xs font-black text-slate-200">
            👥 {reservation.passengersCount} passageiro(s)
          </span>
          )}
        </div>

        <section className="space-y-3">
          <p className="text-sm font-black text-slate-100">Voos Identificados</p>
          {hasFlights ? (
            reservation.flights.map((flight, index) => (
              <FlightCard flight={flight} key={`${flight.direction}-${flight.flightNumber}-${index}`} />
            ))
          ) : (
            <p className="rounded-xl border border-[#314158] bg-[#111C2E] p-3 text-sm text-[#93A4B8]">
              Nenhum voo identificado.
            </p>
          )}
        </section>

        {hasHotels && (
        <section className="space-y-3 border-t border-[#314158] pt-4">
          <p className="flex items-center gap-2 text-sm font-black text-slate-100">
            <Hotel className="h-4 w-4 text-amber-300" />
            Hospedagem Identificada
          </p>
          {reservation.hotels.map((hotel, index) => (
              <div
                className="rounded-xl border border-[#314158] bg-[#111C2E] p-4"
                key={`${hotel.name}-${index}`}
              >
                <p className="font-black text-slate-100">{hotel.name}</p>
                <p className="mt-2 text-xs font-semibold text-slate-200">
                  Check-in: {hotel.checkIn || "nao informado"}{" "}
                  <span className="ml-2">Check-out: {hotel.checkOut || "nao informado"}</span>
                </p>
                {hotel.address && (
                  <p className="mt-1 text-xs font-medium text-[#93A4B8]">{hotel.address}</p>
                )}
              </div>
            ))}
        </section>
        )}

        <section className="space-y-3 border-t border-[#314158] pt-4">
          <p className="flex items-center gap-2 text-sm font-black text-slate-100">
            <Users className="h-4 w-4 text-[#38BDF8]" />
            Passageiros Identificados
          </p>
          {reservation.passengers.map((passenger, index) => (
            <PassengerCard passenger={passenger} key={`${passenger.name}-${index}`} />
          ))}
        </section>
      </main>
    </div>
  );
}

export default function IddasAgentForm({ agent }: Props) {
  const [company, setCompany] = useState("MRL TRAVEL");
  const [reservationUrl, setReservationUrl] = useState("");
  const [paidValue, setPaidValue] = useState("0,00");
  const [airlineValue, setAirlineValue] = useState("0,00");
  const [autoCreate, setAutoCreate] = useState(true);
  const [loading, setLoading] = useState(false);
  const [result, setResult] = useState<IddasResult | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [warning, setWarning] = useState<string | null>(null);
  const [success, setSuccess] = useState<string | null>(null);
  const [history, setHistory] = useState<IddasHistoryEntry[]>([]);
  const previewRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    const timeout = window.setTimeout(() => {
      setHistory(readIddasHistory());
    }, 0);
    return () => window.clearTimeout(timeout);
  }, []);

  const resultWithManualValues = useMemo(() => {
    if (!result) return null;
    const normalizeMoney = (value: string) =>
      Number(value.replace(/\./g, "").replace(",", ".")) || 0;
    return {
      ...result,
      reservation: {
        ...result.reservation,
        company,
        paidValue: normalizeMoney(paidValue),
        airlineValue: normalizeMoney(airlineValue),
      },
    };
  }, [airlineValue, company, paidValue, result]);

  const whatsappText = useMemo(
    () => (resultWithManualValues ? generateIddasWhatsappMessage(resultWithManualValues) : ""),
    [resultWithManualValues]
  );

  const canSearch = reservationUrl.trim().length > 0 && company.trim().length > 0;

  const handleExtract = async () => {
    try {
      setLoading(true);
      setError(null);
      setWarning(null);
      setSuccess(null);
      setResult(null);

      const payload: IddasBuscarPayload = {
        company: company.trim(),
        url: reservationUrl.trim(),
      };
      const response = await fetchWithTimeout("/api/iddas/buscar", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload),
      });
      const parsed = (await response.json()) as IddasBuscarResponse;

      if (!response.ok || !parsed.success || !parsed.data) {
        throw new Error(parsed.error || "Nao foi possivel extrair a reserva IDDAS.");
      }

      setResult(parsed.data);
      setWarning(parsed.warning || null);
      setHistory(saveIddasHistoryEntry(parsed.data));

      if (autoCreate) {
        const record = saveLocalIddasReservation(parsed.data.reservation);
        if (record) {
          setSuccess("Reserva criada localmente com os dados extraidos.");
        }
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : "Nao foi possivel extrair a reserva.");
    } finally {
      setLoading(false);
    }
  };

  const handleCreateReservation = () => {
    if (!resultWithManualValues) return;
    const reservation = resultWithManualValues.reservation;
    if (
      !reservation.company ||
      !reservation.title ||
      !reservation.mainPassengerName ||
      !reservation.passengers.length ||
      (!reservation.flights.length && !reservation.hotels.length)
    ) {
      setError("Revise os campos minimos antes de criar a reserva.");
      return;
    }

    const record = saveLocalIddasReservation(reservation);
    if (record) {
      setSuccess("Reserva criada localmente com sucesso.");
      setHistory(saveIddasHistoryEntry(resultWithManualValues));
    }
  };

  const handleLoadHistory = (entry: IddasHistoryEntry) => {
    setResult(entry.result);
    setCompany(entry.company || "MRL TRAVEL");
    setReservationUrl(entry.sourceUrl || "");
    setError(null);
    setWarning(null);
    setSuccess(null);
  };

  const handleClear = () => {
    setReservationUrl("");
    setResult(null);
    setError(null);
    setWarning(null);
    setSuccess(null);
    setPaidValue("0,00");
    setAirlineValue("0,00");
  };

  return (
    <div className="animate-fade-in space-y-8">
      <div className="space-y-2">
        <h2 className="text-2xl font-bold text-[#38BDF8]">{agent.title}</h2>
        <p className="text-sm leading-relaxed text-[#C7D2E1]">
          Cole o link da reserva IDDAS para extrair HTML diretamente, sem OCR.
        </p>
      </div>

      <div className="grid gap-6 lg:grid-cols-[0.92fr_1.08fr]">
        <section className="space-y-5 rounded-3xl border border-[#314158] bg-[#172338]/95 p-6 shadow-[0_18px_45px_rgba(0,0,0,0.28)]">
          <div>
            <label className={labelClass}>Empresa *</label>
            <div className="relative">
              <Building2 className="pointer-events-none absolute left-3 top-3 h-4 w-4 text-[#93A4B8]" />
              <input
                className={`${inputClass} pl-9`}
                onChange={(event) => setCompany(event.target.value)}
                value={company}
              />
            </div>
          </div>

          <div>
            <label className={labelClass}>Link da Reserva *</label>
            <div className="relative">
              <LinkIcon className="pointer-events-none absolute left-3 top-3 h-4 w-4 text-[#93A4B8]" />
              <input
                className={`${inputClass} pl-9`}
                onChange={(event) => setReservationUrl(event.target.value)}
                placeholder="https://agencia.iddas.com.br/reserva/np8v6"
                value={reservationUrl}
              />
            </div>
            <p className="mt-2 text-xs font-medium text-[#C7D2E1]">
              Cole o link e clique em Extrair. O sistema identificara automaticamente voos,
              hoteis e passageiros.
            </p>
          </div>

          <div className="grid gap-3 sm:grid-cols-2">
            <div>
              <label className={labelClass}>Valor Pago (R$) *</label>
              <input
                className={inputClass}
                onChange={(event) => setPaidValue(event.target.value)}
                value={paidValue}
              />
            </div>
            <div>
              <label className={labelClass}>Valor na Cia (R$) *</label>
              <input
                className={inputClass}
                onChange={(event) => setAirlineValue(event.target.value)}
                value={airlineValue}
              />
            </div>
          </div>

          <label className="flex items-center gap-2 rounded-2xl border border-[#314158] bg-[#111C2E] p-3 text-sm font-bold text-slate-100">
            <input
              checked={autoCreate}
              className="h-4 w-4 accent-[#38BDF8]"
              onChange={(event) => setAutoCreate(event.target.checked)}
              type="checkbox"
            />
            Cadastrar automaticamente
          </label>

          {error && <ErrorMessage error={error} />}
          {warning && (
            <div className="flex gap-2 rounded-2xl border border-amber-400/30 bg-amber-500/10 p-3 text-sm font-semibold text-amber-200">
              <AlertCircle className="mt-0.5 h-4 w-4 shrink-0" />
              <span>{warning}</span>
            </div>
          )}
          {success && (
            <div className="flex gap-2 rounded-2xl border border-emerald-400/30 bg-emerald-500/10 p-3 text-sm font-semibold text-emerald-200">
              <CheckCircle2 className="mt-0.5 h-4 w-4 shrink-0" />
              <span>{success}</span>
            </div>
          )}

          <div className="flex flex-col gap-3 sm:flex-row">
            <button
              className="inline-flex flex-1 items-center justify-center gap-2 rounded-2xl bg-[#0EA5E9] px-5 py-3 text-sm font-black text-white transition hover:bg-[#38BDF8] disabled:cursor-not-allowed disabled:opacity-60"
              disabled={loading || !canSearch}
              onClick={handleExtract}
              type="button"
            >
              <FileSearch className="h-4 w-4" />
              {loading ? "Extraindo..." : "Extrair"}
            </button>
            <button
              className="inline-flex items-center justify-center gap-2 rounded-2xl border border-[#314158] bg-[#111C2E] px-5 py-3 text-sm font-bold text-slate-100 transition hover:border-[#38BDF8]/60"
              onClick={handleClear}
              type="button"
            >
              <RotateCcw className="h-4 w-4" />
              Limpar
            </button>
          </div>

          {resultWithManualValues && (
            <button
              className="inline-flex w-full items-center justify-center gap-2 rounded-2xl bg-[#123A68] px-5 py-3 text-sm font-black text-white transition hover:bg-[#0EA5E9]"
              onClick={handleCreateReservation}
              type="button"
            >
              <Save className="h-4 w-4" />
              Criar Reserva
            </button>
          )}

          <section className="space-y-3 border-t border-[#26364A] pt-5">
            <div className="flex items-center gap-2 text-sm font-black text-slate-100">
              <Clock3 className="h-4 w-4 text-[#38BDF8]" />
              Reservas recentes
            </div>
            {history.length ? (
              <div className="space-y-2">
                {history.slice(0, 5).map((entry) => (
                  <button
                    className="w-full rounded-2xl border border-[#314158] bg-[#111C2E] px-3 py-2 text-left text-xs transition hover:border-[#38BDF8]/60"
                    key={entry.id}
                    onClick={() => handleLoadHistory(entry)}
                    type="button"
                  >
                    <p className="font-black text-slate-100">{entry.title}</p>
                    <p className="mt-0.5 text-[#93A4B8]">
                      {entry.passenger || "Passageiro"} - {entry.route}
                    </p>
                  </button>
                ))}
              </div>
            ) : (
              <p className="text-xs font-medium text-[#93A4B8]">
                Nenhuma reserva salva ainda.
              </p>
            )}
          </section>
        </section>

        <section className="space-y-4 rounded-3xl border border-[#314158] bg-[#172338]/95 p-4 shadow-[0_18px_45px_rgba(0,0,0,0.28)]">
          <div className="flex items-start justify-between gap-3">
            <div className="flex items-center gap-2">
              <Ticket className="h-5 w-5 text-[#38BDF8]" />
              <div>
                <h3 className="text-base font-black text-slate-100">
                  Preview da reserva
                </h3>
                <p className="text-xs font-medium text-[#93A4B8]">
                  Dados agrupados a partir do HTML da reserva.
                </p>
              </div>
            </div>
          </div>

          {resultWithManualValues ? (
            <>
              <ExportButtons
                filenameBase={`reserva-iddas-${resultWithManualValues.reservation.title || "importada"}`}
                targetRef={previewRef}
                textToCopy={whatsappText}
              />
              <div ref={previewRef}>
                <ReservationPreview result={resultWithManualValues} />
              </div>
            </>
          ) : (
            <div className="flex min-h-[520px] items-center justify-center rounded-3xl border border-dashed border-[#35506D] bg-[#111C2E]/80 p-8 text-center">
              <div>
                <Ticket className="mx-auto h-10 w-10 text-[#38BDF8]" />
                <p className="mt-3 text-sm font-bold text-slate-100">
                  Extraia uma reserva para ver os dados aqui.
                </p>
                <p className="mt-1 text-xs leading-relaxed text-[#93A4B8]">
                  Voos, hoteis e passageiros aparecem separados antes da criacao da
                  reserva local.
                </p>
              </div>
            </div>
          )}
        </section>
      </div>
    </div>
  );
}
