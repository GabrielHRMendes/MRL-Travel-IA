"use client";

import { useRef } from "react";
import { FileText } from "lucide-react";
import type { VisualProposalData } from "@/types/proposal";
import { generateCompactProposalText } from "@/lib/templates/compactProposalText";
import ExportButtons from "./ExportButtons";
import FlightSection from "./FlightSection";
import HotelSummary from "./HotelSummary";
import IncludedItems from "./IncludedItems";
import PriceSection from "./PriceSection";
import ProposalHeader from "./ProposalHeader";

const PROPOSAL_EXPORT_WIDTH = 1080;
const PROPOSAL_EXPORT_HEIGHT = 1350;
const PROPOSAL_PREVIEW_SCALE = 0.46;

type Props = {
  data: VisualProposalData;
  variant?: "compact" | "full";
  exportMode?: boolean;
};

function ProposalCard({ data }: Props) {
  return (
    <div
      className="proposal-card-light overflow-hidden rounded-[32px] bg-white font-[var(--font-manrope)] text-slate-900 shadow-lg shadow-slate-200/70"
      style={{
        width: PROPOSAL_EXPORT_WIDTH,
        height: PROPOSAL_EXPORT_HEIGHT,
      }}
    >
      <ProposalHeader
        agencyName={data.agencyName}
        destination={data.destination}
        passengers={data.passengers}
        period={data.period}
        title={data.title}
      />

      <main className="space-y-6 bg-white px-10 py-8">
        <FlightSection flights={data.flights} />

        <section className="grid grid-cols-[0.96fr_1.04fr] gap-6">
          {data.hotel && <HotelSummary hotel={data.hotel} />}
          <IncludedItems items={data.includedItems} />
        </section>

        <PriceSection price={data.price} />

        {data.notes && data.notes.length > 0 && (
          <section className="rounded-2xl border border-slate-200 bg-[#F8FAFC] px-6 py-4">
            <p className="text-sm font-black uppercase tracking-normal text-slate-500">
              Observações
            </p>
            <div className="mt-2 grid grid-cols-2 gap-3">
              {data.notes.slice(0, 2).map((note) => (
                <p
                  className="flex items-start gap-2 text-sm font-semibold leading-relaxed text-slate-600"
                  key={note}
                >
                  <span className="mt-2 h-1.5 w-1.5 shrink-0 rounded-full bg-[#F97316]" />
                  <span>{note}</span>
                </p>
              ))}
            </div>
          </section>
        )}
      </main>
    </div>
  );
}

export default function VisualProposal({
  data,
  variant = "compact",
  exportMode = false,
}: Props) {
  const proposalRef = useRef<HTMLDivElement>(null);
  const filenameBase = `proposta-mrl-travel-${data.destination}-${data.period}`;
  const compactText = generateCompactProposalText(data);

  if (exportMode) {
    return <ProposalCard data={data} variant={variant} />;
  }

  return (
    <section className="animate-fade-in space-y-4">
      <div className="rounded-3xl border border-[#314158] bg-[#172338] p-3 shadow-[0_18px_45px_rgba(0,0,0,0.28)]">
        <div className="mb-3 space-y-3">
          <div className="flex items-start gap-3">
            <div className="text-[#38BDF8]">
              <FileText className="h-5 w-5" strokeWidth={2.2} />
            </div>
            <div>
              <h3 className="text-base font-extrabold text-slate-100">
                Preview da proposta visual
              </h3>
              <p className="mt-0.5 text-xs font-medium leading-relaxed text-[#93A4B8]">
                Atualiza automaticamente conforme os campos são editados.
              </p>
            </div>
          </div>

          <ExportButtons
            filenameBase={filenameBase}
            targetRef={proposalRef}
            textToCopy={compactText}
          />
        </div>

        <div className="rounded-3xl border border-[#314158] bg-[#0D1728] p-2 shadow-inner shadow-black/40">
          <div
            className="mx-auto overflow-hidden"
            style={{
              width: PROPOSAL_EXPORT_WIDTH * PROPOSAL_PREVIEW_SCALE,
              height: PROPOSAL_EXPORT_HEIGHT * PROPOSAL_PREVIEW_SCALE,
            }}
          >
            <div
              className="origin-top-left"
              style={{ transform: `scale(${PROPOSAL_PREVIEW_SCALE})` }}
            >
              <ProposalCard data={data} variant={variant} />
            </div>
          </div>
        </div>
      </div>

      <div
        aria-hidden="true"
        className="fixed left-[-9999px] top-0 overflow-visible"
      >
        <div
          className="proposal-export-root overflow-visible bg-white"
          ref={proposalRef}
          style={{
            width: PROPOSAL_EXPORT_WIDTH,
            minHeight: PROPOSAL_EXPORT_HEIGHT,
          }}
        >
          <ProposalCard data={data} variant={variant} />
        </div>
      </div>
    </section>
  );
}
