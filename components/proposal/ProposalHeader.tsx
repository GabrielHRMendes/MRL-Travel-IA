"use client";

import Image from "next/image";
import { CalendarDays, MapPin, Users } from "lucide-react";
import { useState } from "react";
import type { VisualProposalData } from "@/types/proposal";

type Props = Pick<
  VisualProposalData,
  "agencyName" | "title" | "destination" | "period" | "passengers"
>;

export default function ProposalHeader({
  agencyName,
  title,
  destination,
  period,
  passengers,
}: Props) {
  const [logoFailed, setLogoFailed] = useState(false);

  return (
    <header className="bg-[#052B63] px-10 py-8 text-white">
      <div className="flex items-start gap-5">
        <div className="flex h-20 w-20 shrink-0 items-center justify-center overflow-hidden rounded-2xl border border-white/20 bg-white shadow-lg shadow-black/10">
          {logoFailed ? (
            <span className="text-2xl font-black tracking-normal text-[#0B3D91]">
              MRL
            </span>
          ) : (
            <Image
              alt="MRL Travel"
              className="h-full w-full object-contain p-3"
              height={96}
              onError={() => setLogoFailed(true)}
              priority
              src="/brand/mrl-logo.svg"
              width={96}
            />
          )}
        </div>

        <div className="min-w-0 flex-1">
          <p className="text-sm font-semibold uppercase tracking-normal text-blue-100">
            {agencyName}
          </p>
          <h2 className="mt-1 text-4xl font-black leading-tight tracking-normal">
            {title}
          </h2>

          <div className="mt-5 rounded-2xl border border-white/15 bg-white/10 px-5 py-4">
            <div className="flex items-center gap-2 text-sm font-semibold uppercase tracking-normal text-blue-100">
              <MapPin className="h-5 w-5" strokeWidth={2.2} />
              <span>Destino</span>
            </div>
            <p className="mt-1 text-3xl font-black leading-tight">
              {destination}
            </p>
          </div>
        </div>
      </div>

      <div className="mt-5 grid grid-cols-2 gap-3">
        <div className="rounded-2xl border border-white/12 bg-white/8 px-5 py-4">
          <div className="flex items-center gap-2 text-sm font-semibold uppercase tracking-normal text-blue-100">
            <CalendarDays className="h-5 w-5" strokeWidth={2.2} />
            <span>Período</span>
          </div>
          <p className="mt-1 text-lg font-bold leading-snug">{period}</p>
        </div>
        <div className="rounded-2xl border border-white/12 bg-white/8 px-5 py-4">
          <div className="flex items-center gap-2 text-sm font-semibold uppercase tracking-normal text-blue-100">
            <Users className="h-5 w-5" strokeWidth={2.2} />
            <span>Passageiros</span>
          </div>
          <p className="mt-1 text-lg font-bold leading-snug">{passengers}</p>
        </div>
      </div>
    </header>
  );
}
