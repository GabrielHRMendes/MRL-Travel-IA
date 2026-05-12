import { Plane } from "lucide-react";
import type { VisualProposalFlight } from "@/types/proposal";
import FlightCard from "./FlightCard";

type Props = {
  flights: VisualProposalFlight[];
};

export default function FlightSection({ flights }: Props) {
  return (
    <section>
      <div className="mb-3 flex items-center gap-2.5">
        <Plane className="h-5 w-5 text-[#0B3D91]" strokeWidth={2.2} />
        <h3 className="text-base font-black tracking-normal text-slate-950">
          VOOS INCLUSOS
        </h3>
      </div>

      <div className="grid grid-cols-2 gap-4">
        {flights.map((flight, index) => (
          <FlightCard flight={flight} key={`${flight.type}-${index}`} />
        ))}
      </div>
    </section>
  );
}
