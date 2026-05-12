import {
  BadgeCheck,
  CalendarDays,
  PlaneLanding,
  PlaneTakeoff,
} from "lucide-react";
import Image from "next/image";
import { getAirlineLogo } from "@/lib/proposal/airlineLogo";
import type { VisualProposalFlight } from "@/types/proposal";

type Props = {
  flight: VisualProposalFlight;
};

function display(value?: string, fallback = "A confirmar") {
  return value?.trim() || fallback;
}

export default function FlightCard({ flight }: Props) {
  const isOutbound = flight.type === "IDA";
  const FlightIcon = isOutbound ? PlaneTakeoff : PlaneLanding;
  const logo = getAirlineLogo(flight.airline);
  const airlineLabel = display(flight.airline, "Companhia a confirmar");

  return (
    <article className="rounded-2xl border border-slate-200 bg-white p-3.5 shadow-sm shadow-slate-100">
      <div className="flex items-start justify-between gap-3">
        <div className="flex min-w-0 items-center gap-3">
          <div className="flex h-10 w-10 shrink-0 items-center justify-center text-[#0B3D91]">
            {logo ? (
              <Image
                alt={airlineLabel}
                className="h-7 w-8 object-contain"
                height={28}
                src={logo}
                width={42}
              />
            ) : (
              <FlightIcon className="h-5 w-5" strokeWidth={2.2} />
            )}
          </div>
          <div className="min-w-0">
            <div className="flex items-center gap-2">
              <span className="text-[11px] font-black uppercase tracking-normal text-[#F97316]">
                {flight.type}
              </span>
              <BadgeCheck className="h-4 w-4 text-[#16A34A]" strokeWidth={2.2} />
            </div>
            <h4 className="mt-1 truncate text-sm font-black text-slate-900">
              {airlineLabel}
            </h4>
          </div>
        </div>

        <div className="flex shrink-0 items-center gap-1.5 rounded-full bg-[#F8FAFC] px-3 py-1.5 text-xs font-bold text-[#0B3D91]">
          <CalendarDays className="h-3.5 w-3.5" strokeWidth={2.2} />
          {display(flight.date, "Data a confirmar")}
        </div>
      </div>

      <div className="mt-4 rounded-xl bg-[#F8FAFC] px-3 py-3">
        <div className="grid grid-cols-[1fr_auto_1fr] items-center gap-3">
          <div>
            <p className="text-xl font-black tracking-normal text-slate-950">
              {display(flight.origin)}
            </p>
            <p className="mt-0.5 text-sm font-black text-[#052B63]">
              {display(flight.originTime)}
            </p>
          </div>

          <div className="flex min-w-20 flex-col items-center">
            <div className="flex w-full items-center gap-2">
              <span className="h-1.5 w-1.5 rounded-full bg-[#0B3D91]" />
              <span className="h-px flex-1 bg-slate-300" />
              <FlightIcon className="h-4 w-4 text-[#F97316]" strokeWidth={2.2} />
              <span className="h-px flex-1 bg-slate-300" />
              <span className="h-1.5 w-1.5 rounded-full bg-[#0B3D91]" />
            </div>
            <p className="mt-2 text-[11px] font-bold uppercase tracking-normal text-slate-600">
              {display(flight.stops, "Direto")}
            </p>
          </div>

          <div className="text-right">
            <p className="text-xl font-black tracking-normal text-slate-950">
              {display(flight.destination)}
            </p>
            <p className="mt-0.5 text-sm font-black text-[#052B63]">
              {display(flight.destinationTime)}
            </p>
          </div>
        </div>

        <div className="mt-2 flex justify-between text-[11px] font-semibold text-slate-500">
          <span>{display(flight.originCity, "Origem")}</span>
          <span>{display(flight.destinationCity, "Destino")}</span>
        </div>
      </div>

      {flight.cabin && (
        <div className="mt-3 rounded-xl bg-[#F8FAFC] px-3 py-2 text-xs font-semibold text-slate-600">
          Classe: {flight.cabin}
        </div>
      )}
    </article>
  );
}
