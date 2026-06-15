import { BedDouble, Coffee, Hotel, MapPin, Moon } from "lucide-react";
import type { VisualProposalHotel } from "@/types/proposal";

type Props = {
  hotel: VisualProposalHotel;
};

function display(value?: string, fallback = "A confirmar") {
  return value?.trim() || fallback;
}

export default function HotelSummary({ hotel }: Props) {
  return (
    <section className="rounded-2xl border border-slate-200 bg-white p-4 shadow-sm">
      <div className="mb-3 flex items-center gap-2.5">
        <Hotel className="h-5 w-5 text-[#F97316]" strokeWidth={2.2} />
        <h3 className="text-base font-black tracking-normal text-slate-950">
          HOSPEDAGEM
        </h3>
      </div>

      <div className="grid grid-cols-2 gap-2">
        <div className="col-span-2 rounded-xl bg-[#F8FAFC] px-3 py-3">
          <div className="flex items-center gap-2 text-xs font-black uppercase tracking-normal text-slate-500">
            <Hotel className="h-4 w-4" strokeWidth={2.2} />
            <span>Hotel</span>
          </div>
          <p className="mt-1 line-clamp-2 text-base font-black leading-tight text-[#052B63]">
            {display(hotel.name)}
          </p>
        </div>
        <div className="rounded-xl bg-[#F8FAFC] px-3 py-3">
          <div className="flex items-center gap-2 text-xs font-black uppercase tracking-normal text-slate-500">
            <BedDouble className="h-4 w-4" strokeWidth={2.2} />
            <span>Quarto</span>
          </div>
          <p className="mt-1 line-clamp-2 text-xs font-bold leading-snug text-slate-800">
            {display(hotel.room)}
          </p>
        </div>
        <div className="rounded-xl bg-[#F8FAFC] px-3 py-3">
          <div className="flex items-center gap-2 text-xs font-black uppercase tracking-normal text-slate-500">
            <Coffee className="h-4 w-4" strokeWidth={2.2} />
            <span>Alimentação</span>
          </div>
          <p className="mt-1 line-clamp-2 text-xs font-bold leading-snug text-slate-800">
            {display(hotel.mealPlan)}
          </p>
        </div>
        <div className="rounded-xl bg-[#F8FAFC] px-3 py-3">
          <div className="flex items-center gap-2 text-xs font-black uppercase tracking-normal text-slate-500">
            <Moon className="h-4 w-4" strokeWidth={2.2} />
            <span>Noites</span>
          </div>
          <p className="mt-1 text-xs font-bold leading-snug text-slate-800">
            {display(hotel.nights)}
          </p>
        </div>
        {hotel.eventDistanceLabel && (
          <div className="col-span-2 rounded-xl bg-[#FFF7ED] px-3 py-3">
            <div className="flex items-center gap-2 text-xs font-black uppercase tracking-normal text-[#C2410C]">
              <MapPin className="h-4 w-4" strokeWidth={2.2} />
              <span>Próximo ao evento</span>
            </div>
            <p className="mt-1 text-xs font-bold leading-snug text-slate-800">
              Distância até o evento: {hotel.eventDistanceLabel}
            </p>
          </div>
        )}
      </div>
    </section>
  );
}
